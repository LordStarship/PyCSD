"""
metrics.py
=====================
Minimal metric extractor for the LRFS smell detector.
Only computes the four metrics the model actually uses:

  Functions:  MLOC, NP, PAR
  Classes:    CLOC

Install:  (no external dependencies — stdlib only)
"""

import sys, ast, re, warnings
from pathlib import Path

# Ignore warnings
warnings.filterwarnings("ignore", category=SyntaxWarning)

from collections import namedtuple

# Groups the three values always returned together by _parse_file
# Passed as one argument to analyze_functions and analyze_classes instead of three separate parameters
ParsedFile = namedtuple("ParsedFile", ["source", "tree", "src_lines"])

# Definition for function types
_FUNC_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)


# =========================
# ===== FILE PARSING ======
# =========================
def test(p1, p2, p3, p4):
	print("Hello World")
# Fix Python2, converts 0755 to 0o755 for octal and parse print "hello" to print("hello")
def _fix_python2(source):
    source = re.sub(r'(?<!\w)0([0-7]{2,})(?!\w)', lambda m: '0o' + m.group(1), source)
    source = re.sub(r'^(\s*)print\s+(?![(])(.*)', lambda m: m.group(1) + 'print(' + m.group(2).rstrip() + ')', source, flags=re.MULTILINE)
    return source

# Parses a source file and returns a ParsedFile(source, tree, src_lines)
# Retries with Python-2 fixes on SyntaxError
def _parse_file(filepath):
    source = Path(filepath).read_text(encoding="utf-8", errors="ignore")
    try:
        tree = ast.parse(source, filename=filepath)
    except SyntaxError:
        source = _fix_python2(source)
        tree   = ast.parse(source, filename=filepath)
    return ParsedFile(source, tree, source.splitlines())

# Derives a dotted module name from the file path by walking up directories that contain an init.py
# I.e. /project/pkg/helpers.py -> pkg.helpers
def _module_name_from_path(filepath):
    p = Path(filepath)
    parts = []
    # Separate it into parts except the last name, loop backwards
    for part in reversed(p.parts[:-1]):
        parts.insert(0, part) # Insert at front to maintain order
        init = Path(*p.parts[:p.parts.index(part) + 1]) / "__init__.py" # Finds position, gets path up, rebuild, and appends init.py
        if not init.exists():
            break # Break if there's no init.py
    parts.append(p.stem) # Append the stem parts, so stem parts of metrics.py -> metrics
    return ".".join(parts) # Join with .


# ==========================
# ===== METRIC HELPERS =====
# ==========================

# Count non-blank lines in a list of source lines
def _nonblank_lines(span):
    return sum(1 for line in span if line.strip())

# Returns (NP, PAR) for a function node
def _param_counts(fn):
    a = fn.args
    np = (len(a.posonlyargs) + len(a.args) + len(a.kwonlyargs) + (1 if a.vararg else 0) + (1 if a.kwarg else 0))

    n_pos_defaults = len(a.defaults)
    mandatory_pos  = len(a.posonlyargs) + len(a.args) - n_pos_defaults
    mandatory_kw   = sum(1 for d in a.kw_defaults if d is None)
    par = max(0, mandatory_pos + mandatory_kw)

    return np, par

# Build module's name -> module.ClassName.method(params)  or  module.func(params)
def _build_qualified_name(fn, cls_name, module_name):
    a = fn.args
    params = (
        [arg.arg for arg in a.posonlyargs]
        + [arg.arg for arg in a.args]
        + (["*" + a.vararg.arg]  if a.vararg else [])
        + [arg.arg for arg in a.kwonlyargs]
        + (["**" + a.kwarg.arg] if a.kwarg else [])
    )
    sig = f"{fn.name}({','.join(params)})"

    if cls_name and module_name:
        return f"{module_name}.{cls_name}.{sig}"
    if cls_name:
        return f"{cls_name}.{sig}"
    if module_name:
        return f"{module_name}.{sig}"
    return sig


# ===============================
# ===== FUNCTION-LEVEL ROWS =====
# ===============================

# Returns one dict per function/method with the fields:
# Kind, Name, File, lineno, MLOC, NP (as 'number of parameter'), PAR
def analyze_functions(filepath, parsed, module_name):
    tree, src_lines = parsed.tree, parsed.src_lines
    method_class = {}
    for cls in ast.walk(tree):
        if isinstance(cls, ast.ClassDef):
            for node in ast.walk(cls):
                if isinstance(node, _FUNC_TYPES):
                    method_class[id(node)] = cls.name

    rows = []
    for fn in ast.walk(tree):
        if not isinstance(fn, _FUNC_TYPES):
            continue

        mloc_lines = set()
        queue = [fn]
        while queue:
            node = queue.pop(0)
            for child in ast.iter_child_nodes(node):
                if not hasattr(child, 'lineno'):
                    continue
                if (isinstance(node, _FUNC_TYPES) and child is node.body[0] and isinstance(child, ast.Expr) and isinstance(getattr(child, 'value', None), ast.Constant) and isinstance(child.value.value, str)):
                    continue 
                mloc_lines.add(child.lineno)
                if not isinstance(child, (*_FUNC_TYPES, ast.ClassDef)):
                    queue.append(child)
        mloc = len(mloc_lines)

        np, par = _param_counts(fn)
        cls_name = method_class.get(id(fn), "")
        name     = _build_qualified_name(fn, cls_name, module_name)

        rows.append({
            "Kind":                 "Function",
            "Name":                 name,
            "File":                 filepath,
            "lineno":               fn.lineno,
            "MLOC":                 mloc,
            "number of parameter":  np,
            "PAR":                  par,
        })

    return rows


# ============================
# ===== CLASS-LEVEL ROWS =====
#=============================

# Returns one dict per ClassDef with the fields:
# Kind, Name, File, lineno, CLOC
def analyze_classes(filepath, parsed, module_name):
    tree, src_lines = parsed.tree, parsed.src_lines
    rows = []
    for cls in ast.walk(tree):
        if not isinstance(cls, ast.ClassDef):
            continue

        lines = set()
        queue = [cls]
        while queue:
            node = queue.pop(0)
            for child in ast.iter_child_nodes(node):
                if not hasattr(child, 'lineno'):
                    continue
                if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and child is node.body[0] and isinstance(child, ast.Expr)):
                    continue
                lines.add(child.lineno)
                if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    queue.append(child)

        cloc = len(lines)
        name = f"{module_name}.{cls.name}" if module_name else cls.name
        rows.append({
            "Kind":   "Class",
            "Name":   name,
            "File":   filepath,
            "lineno": cls.lineno,
            "CLOC":   cloc,
        })

    return rows


# ═=====================
# ===== MAIN CLASS =====
# ======================

# Use if you want to analyze the metrics yourself
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python metrics.py <file.py>")
        sys.exit(1)

    fp = sys.argv[1]
    try:
        parsed = _parse_file(fp)
    except SyntaxError as e:
        print(f"SyntaxError: {e}")
        sys.exit(1)

    mod     = _module_name_from_path(fp)
    parsed  = _parse_file(fp)
    funcs   = analyze_functions(fp, parsed, mod)
    classes = analyze_classes(fp, parsed, mod)

    print(f"\n{'='*60}")
    print(f"  File: {fp}")
    print(f"{'='*60}")

    if classes:
        print(f"\n  Classes ({len(classes)} found):")
        for c in classes:
            print(f"    {c['Name']:<40}  CLOC={c['CLOC']}")

    if funcs:
        print(f"\n  Functions ({len(funcs)} found):")
        for f in funcs:
            print(f"    {f['Name']:<50}"
                  f"  MLOC={f['MLOC']:<4}"
                  f"  NP={f['number of parameter']:<3}"
                  f"  PAR={f['PAR']}")