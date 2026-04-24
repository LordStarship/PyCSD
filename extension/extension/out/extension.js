"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = __importStar(require("vscode"));
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const child_process = __importStar(require("child_process"));
// ================================
// ===== REFACTORING EXAMPLES =====
// ================================
const REFACTORING = {
    LongMethod: `
# ================================================
# ===== Long Method — Refactoring Techniques =====
# ================================================
# A method or function that has too many responsibilities, parameters, and temporary data, making it overly complex.
# Choose one refactoring technique to resolve this code smell.
# ================================================


# ===== EXTRACT METHOD =====
#
# Move a block of code with a single, clear purpose into its own method whose name explains what it does. 
# This is the first and most effective step for Long Method.

# BEFORE
# def printOwing(self):
#	self.printBanner()

#	# print details
#	print("name:", self.name)
#	print("amount:", self.getOutstanding())

# AFTER
# def printOwing(self):
#	self.printBanner()
#	self.printDetails(self.getOutstanding())

# def printDetails(self, outstanding):
#	print("name:", self.name)
#	print("amount:", outstanding)


# ===== REPLACE TEMP WTIH QUERY =====
#
# If a local temp variable is blocking Extract Method, replace it with a method call. 
# This allows the surrounding code to be extracted cleanly.

# BEFORE
# def calculateTotal():
#	basePrice = quantity * itemPrice
#	if basePrice > 1000:
#		return basePrice * 0.95
#	else:
#		return basePrice * 0.98

# AFTER
# def calculateTotal():
#	if basePrice() > 1000:
#		return basePrice() * 0.95
#	else:
#		return basePrice() * 0.98
#		
# def basePrice():
#	return quantity * itemPrice


# ===== INTRODUCE PARAMETER OBJECT =====
#
# If there are several parameters that are frequently used together, create an object that contains all of them.
				
# BEFORE
# print(length, width, height)
# calculateTotals(length, width, height)

# AFTER
# print(rectangle)
# calculateTotals(rectangle)


# ===== PRESERVE WHOLE OBJECT =====
#
# If there are many parameters from different sources, create an object that contains all of them.

# BEFORE
# low = daysTempRange.getLow()
# high = daysTempRange.getHigh()
# withinPlan = plan.withinRange(low, high)

# AFTER
# withinPlan = plan.withinRange(daysTempRange)


# ===== REPLACE METHOD WITH METHOD OBJECT =====
#
# If the method is still too complex after attempting Extract Method — usually because too many local variables depend on each other — turn the entire method into its own class.

# BEFORE
# class Order:
#	def price(self):
#		primaryBasePrice = 0
#		secondaryBasePrice = 0
#		tertiaryBasePrice = 0
#		# ...

# AFTER
# class Order:
#	def price(self):
#		return PriceCalculator(self).compute()
					
					
# class PriceCalculator:
#	def __init__(self, order):
#		self._primaryBasePrice = 0
#		self._secondaryBasePrice = 0
#		self._tertiaryBasePrice = 0
#
#	def compute(self):
#		# ...


# ===== DECOMPOSE CONDITOINAL =====
#
# If the length comes from complex if/elif/else logic, extract the condition and each branch into separate methods whose names explain the intent.

# BEFORE
# if date.before(SUMMER_START) or date.after(SUMMER_END):
#	charge = quantity * winterRate + winterServiceCharge
# else:
#	charge = quantity * summerRate'

# AFTER
# if isSummer(date):
#	charge = summerCharge(quantity)
# else:
#	charge = winterCharge(quantity)
`,
    LongParameterList: `
# ========================================================
# ===== Long Parameter List — Refactoring Techniques =====
# ========================================================
# A method or function that has too many arguments or parameters.
# Choose one refactoring technique to resolve this code smell.
# ========================================================


# ===== REPLACE PARAMETER WITH METHOD CALL =====
#
# If a parameter is just the result of another method call that is already accessible, 
# remove the parameter and call that method directly inside the function.
			   

# BEFORE
# basePrice = quantity * itemPrice
# seasonalDiscount = self.getSeasonalDiscount()
# fees = self.getFees()
# finalPrice = discountedPrice(basePrice, seasonalDiscount, fees)

# AFTER
# basePrice = quantity * itemPrice
# finalPrice = discountedPrice(basePrice)


# ===== PRESERVE WHOLE OBJECT =====
#
# If several parameters all come from the same object, 
# pass the whole object instead of extracting its values one by one.
				

# BEFORE
# low = daysTempRange.getLow()
# high = daysTempRange.getHigh()
# withinPlan = plan.withinRange(low, high)

# AFTER
# withinPlan = plan.withinRange(daysTempRange)


# ===== INTRODUCE PARAMETER OBJECT =====
#
# If parameters come from multiple sources but always appear together, 
# group them into a dedicated data class.
				

# BEFORE
# print(length, width, height)
# calculateTotals(length, width, height)

# AFTER
# print(rectangle)
# calculateTotals(rectangle)
`,
    LargeClass: `
# ================================================
# ===== Large Class — Refactoring Techniques =====
# ================================================
# A Class with too many responsibilities, methods, variables, and lines of code, making it a large class.
# Choose one refactoring technique to resolve this code smell.


# ===== EXTRACT CLASS =====
#
# If part of the class can stand alone as a cohesive component, move it into a new class.
# Transfer the relevant fields and methods, then hold a reference to the new class from the original.

# BEFORE
# class User:
#	def __init__(self, name, email, street, city, zip_code):
#		self.name = name
#		self.email = email
#		self.street = street
#		self.city = city
#		self.zip_code = zip_code
#
#	def get_full_address(self):
#		return f"{self.street}, {self.city}, {self.zip_code}"
#
#	def send_email(self, message):
#		print(f"Sending email to {self.email}: {message}")

# AFTER
# class Address:
# 	def __init__(self, street, city, zip_code):
# 		self.street = street
# 		self.city = city
# 		self.zip_code = zip_code
# 
# 	def full_address(self):
# 		return f"{self.street}, {self.city}, {self.zip_code}"
# 
# class User:
# 	def __init__(self, name, email, address: Address):
# 		self.name = name
# 		self.email = email
# 		self.address = address
# 
# 	def send_email(self, message):
# 		print(f"Sending email to {self.email}: {message}")


# ===== EXTRACT SUBCLASS =====
#
# If some features are only used in certain scenarios or rarely used at all, 
# move them into a new subclass that inherits from the original.
				

# BEFORE
# class Employee:
# 	def __init__(self, name, role):
# 		self.name = name
# 		self.role = role  # "manager" or "developer"
# 
# 	def calculate_salary(self):
# 		if self.role == "manager":
# 			return 10_000
# 		elif self.role == "developer":
# 			return 7_000
# 		else:
# 			return 5_000

# AFTER
# class Employee:
# 	def __init__(self, name):
# 		self.name = name
# 
# 	def calculate_salary(self):
# 		raise NotImplementedError
# 
# class Manager(Employee):
# 	def calculate_salary(self):
# 		return 10_000
# 
# class Developer(Employee):
# 	def calculate_salary(self):
# 		return 7_000


# ===== EXTRACT INTERFACE =====
#
# If a group of methods is used by external callers, separate that contract into an abstract class 
# (Python's equivalent of an interface).
				
# BEFORE
# class EmailService:
# 	def send(self, message: str):
# 		print(f"Email sent: {message}")
#									
# class NotificationManager:
# 	def __init__(self):
# 		self.service = EmailService()
#					
# def notify(self, message: str):
#	self.service.send(message)

# AFTER
# from abc import ABC, abstractmethod
# 					
# class NotificationService(ABC):
# 	@abstractmethod
# 	def send(self, message: str) -> None:
# 		Pass
# 					
# class EmailService(NotificationService):
# 	def send(self, message: str) -> None:
# 		print(f"Email sent: {message}")
# 					
# class SMSService(NotificationService):
# 	def send(self, message: str) -> None:
# 		print(f"SMS sent: {message}")
# 					
# class NotificationManager:
# 	def __init__(self, service: NotificationService):
# 		self.service = service
# 					
# 	def notify(self, message: str):
# 		self.service.send(message)


# ===== DUPLICATED OBSERVED DATA =====
#
# If a class mixes business logic with GUI display data, 
# separate the domain data into its own class and synchronise it with the view layer.
				

# BEFORE
# class Sensor:
# 	def __init__(self):
# 		self.temperature = 25
# 
# 	def read_temperature(self):
# 		return self.temperature
# 
# class Display:
# 	def __init__(self, sensor: Sensor):
# 		self.sensor = sensor
# 		self.temperature = sensor.read_temperature()
# 
# 	def show(self):
# 		print(f"Temperature: {self.temperature}")

# AFTER
# class Display:
# 	def update(self, temperature):
# 		print(f"Temperature: {temperature}")
# 
# class Sensor:
# 	def __init__(self):
# 		self._temperature = 25
# 		self._observers = []
# 
# 	def attach(self, observer):
# 		self._observers.append(observer)
# 
# 	def set_temperature(self, value):
# 		self._temperature = value
# 		for o in self._observers:
# 			o.update(value)
# 
# 	def read_temperature(self):
# 		return self._temperature
# 
# sensor = Sensor()
# display = Display()
# sensor.attach(display)
# sensor.set_temperature(30)
`,
};
// ==============================
// ===== MODULE-LEVEL STATE =====
// ==============================
// Diagnostic for red marker under code
let diagnostics;
// Last known smell results per document URI
const smellMap = new Map();
// Debounce timers - one per document URI
// When a document changes we reset the timer so analysis only fires once the user stops typing for DEBOUNCE_MS milliseconds
// Allows for smooth real-time experience
const timers = new Map();
// How long to wait after the last keystroke before running analysis
const DEBOUNCE_MS = 1500;
// =========================
// ===== CONFIG HELPER =====
// =========================
function conf(key) {
    return vscode.workspace.getConfiguration("codeSmellDetector").get(key);
}
// =============================
// ===== PYTHON CONNECTION =====
// =============================
function runBridge(extPath, filePath) {
    return new Promise((resolve) => {
        let proc;
        const exe = path.join(extPath, "python/dist", "run_detector.exe");
        let stdout = "";
        let stderr = "";
        if (fs.existsSync(exe)) {
            // Use bundled executable (production)
            proc = child_process.spawn(exe, ["--file", filePath, "--ext", extPath]);
        }
        else {
            // Fallback to Python (dev mode)
            const python = conf("pythonPath") || "python";
            const script = path.join(extPath, "python/dist", "run_detector.py");
            proc = child_process.spawn(python, [
                script,
                "--file", filePath,
                "--ext", extPath,
            ]);
        }
        proc.stdout?.on("data", (d) => (stdout += d.toString()));
        proc.stderr?.on("data", (d) => (stderr += d.toString()));
        proc.on("close", (code) => {
            if (!stdout.trim()) {
                resolve({
                    results: [], error: `Python exited ${code}. ${stderr.slice(0, 400)}`,
                });
                return;
            }
            try {
                resolve(JSON.parse(stdout.trim()));
            }
            catch {
                resolve({
                    results: [], error: `Bad JSON from Python. stderr: ${stderr.slice(0, 300)}`,
                });
            }
        });
        proc.on("error", (e) => resolve({ results: [], error: `Cannot start Python: ${e.message}` }));
    });
}
// ==================================================
// ===== ANALYSIS — called after debounce fires =====
// ==================================================
async function analyzeDoc(doc, extPath, status) {
    if (doc.languageId !== "python") {
        return;
    }
    // The Python detector reads the file from disk
    // Analysing everything after save or after DEBOUNCE_MS which is usually auto-saved if the feature is on
    // Manual save is handled by onDidSaveTextDocument
    status.text = "$(sync~spin) Detecting smells…";
    status.show();
    const out = await runBridge(extPath, doc.fileName);
    status.hide();
    if (out.error) {
        console.error(`[PyCSD] ${out.error}`); // Output error if error
        return;
    }
    const threshold = conf("confidenceThreshold") ?? 0.5;
    const results = out.results.filter((r) => r.confidence >= threshold);
    smellMap.set(doc.uri.toString(), results);
    // Build diagnostics - one error marker per detected smell
    const diags = results.map((r) => {
        const lineIdx = Math.max(0, r.lineno - 1);
        const lineText = doc.lineAt(Math.min(lineIdx, doc.lineCount - 1)).text;
        const col = lineText.indexOf(r.name);
        // Underline only the identifier name when found; fall back to whole line
        const range = col >= 0 ? new vscode.Range(lineIdx, col, lineIdx, col + r.name.length) : doc.lineAt(lineIdx).range;
        const diag = new vscode.Diagnostic(range, buildDiagnosticMessage(r), vscode.DiagnosticSeverity.Error);
        // Source shows as "PyCSD" in the Problems panel
        diag.source = "PyCSD";
        // Clickable link in Problems panel
        diag.code = {
            value: r.smell,
            target: vscode.Uri.parse(`command:codeSmellDetector.showRefactoring?${encodeURIComponent(JSON.stringify(r))}`),
        };
        return diag;
    });
    diagnostics.set(doc.uri, diags);
}
function buildDiagnosticMessage(r) {
    const c = pct(r.confidence);
    if (r.smell === "LongMethod") {
        return `[Code Smell] Long Method — MLOC=${r.mloc ?? "?"} (${c} confidence). Click the smell name below for refactoring tips.`;
    }
    if (r.smell === "LongParameterList") {
        return `[Code Smell] Long Parameter List — NP=${r.np ?? "?"}, PAR=${r.par ?? "?"} (${c} confidence). Click the smell name below for refactoring tips.`;
    }
    return `[Code Smell] Large Class — CLOC=${r.cloc ?? "?"} (${c} confidence). Click the smell name below for refactoring tips.`;
}
function pct(v) {
    return `${(v * 100).toFixed(0)}%`;
}
// ==============================
// ===== DEBOUNCE SCHEDULER =====
// ==============================
function schedule(doc, extPath, status, delayMs = DEBOUNCE_MS) {
    if (doc.languageId !== "python") {
        return;
    }
    const key = doc.uri.toString();
    const existing = timers.get(key);
    if (existing) {
        clearTimeout(existing);
    }
    const t = setTimeout(() => {
        timers.delete(key);
        analyzeDoc(doc, extPath, status);
    }, delayMs);
    timers.set(key, t);
}
// ===========================
// =====  HOVER PROVIDER =====
// ===========================
// function buildHover(r: SmellResult): vscode.Hover {
//   	const md = new vscode.MarkdownString(undefined, true);
//   	md.isTrusted = true; // required for command: links to work
//   	if (r.smell === "LongMethod") {
// 		md.appendMarkdown(`### 🔴 Long Method\n`);
// 		md.appendMarkdown(
// 		  	`**MLOC** = \`${r.mloc ?? "?"}\` &nbsp;·&nbsp; ` +
// 			`confidence \`${pct(r.confidence)}\`\n\n`,
// 		);
// 		md.appendMarkdown(
// 		  	`A method or function that has too many responsibilities, parameters, and temporary data, making it overly complex.\n\n`,
// 		);
//   	} else if (r.smell === "LongParameterList") {
// 		md.appendMarkdown(`### 🔴 Long Parameter List\n`);
// 		md.appendMarkdown(
// 		  	`**NP** = \`${r.np ?? "?"}\` &nbsp;·&nbsp; ` +
// 			`**PAR** = \`${r.par ?? "?"}\` &nbsp;·&nbsp; ` +
// 			`confidence \`${pct(r.confidence)}\`\n\n`,
// 		);
// 		md.appendMarkdown(
// 			`A method or function that has too many arguments or parameters.\n\n`,
// 		);
//   	} else {
// 		md.appendMarkdown(`### 🔴 Large Class\n`);
// 		md.appendMarkdown(
// 		  	`**CLOC** = \`${r.cloc ?? "?"}\` &nbsp;·&nbsp; ` +
// 			`confidence \`${pct(r.confidence)}\`\n\n`,
// 		);
// 		md.appendMarkdown(
// 		  	`A Class with too many responsibilities, methods, variables, and lines of code, making it a large class.\n\n`,
// 		);
//   	}
//   	// Clickable link that opens the refactoring example file beside the editor
//   	const arg = encodeURIComponent(JSON.stringify(r));
//   	md.appendMarkdown(
// 		`[💡 Show Refactoring Example](command:codeSmellDetector.showRefactoring?${arg})`,
//   	);
//   	return new vscode.Hover(md);
// }
// ====================================
// ===== SHOW REFACTORING COMMAND =====
// ====================================
async function showRefactoring(r) {
    const body = REFACTORING[r.smell];
    if (!body) {
        return;
    }
    // Build a header personalised to the detected identifier
    let header = `# Refactoring example for:  ${r.name}\n`;
    header += `# Smell:  ${r.smell}\n`;
    if (r.mloc != null) {
        header += `# MLOC (Method Lines of Code):  ${r.mloc}\n`;
    }
    if (r.np != null) {
        header += `# NP (Total Parameters):       ${r.np}\n`;
    }
    if (r.par != null) {
        header += `# PAR (Mandatory Parameters):   ${r.par}\n`;
    }
    if (r.cloc != null) {
        header += `# CLOC (Class Lines of Code):    ${r.cloc}\n`;
    }
    header += `# Confidence:  ${pct(r.confidence)}\n`;
    header += `# ${"─".repeat(64)}\n\n`;
    const doc = await vscode.workspace.openTextDocument({
        language: "python",
        content: header + body,
    });
    await vscode.window.showTextDocument(doc, {
        viewColumn: vscode.ViewColumn.Beside,
        preserveFocus: true,
        preview: true,
    });
}
// =============================
// ==== ACTIVATE EXTENSION =====
// =============================
function activate(context) {
    const extPath = context.extensionPath;
    // Create the diagnostic collection that owns all red markers
    diagnostics = vscode.languages.createDiagnosticCollection("codeSmells");
    context.subscriptions.push(diagnostics);
    // Status bar item shown while Python is running
    const status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
    context.subscriptions.push(status);
    // Shows the red-outlined explanation when user hovers a flagged name
    // context.subscriptions.push(
    // 	vscode.languages.registerHoverProvider(
    // 	  	{ language: "python" },
    // 	  	{
    // 			provideHover(doc: vscode.TextDocument, pos: vscode.Position): vscode.Hover | undefined {
    // 			  	const results = smellMap.get(doc.uri.toString()) ?? [];
    // 			  	const hit = results.find((r) => {
    // 					const lineIdx = Math.max(0, r.lineno - 1);
    // 					const lineText = doc.lineAt(Math.min(lineIdx, doc.lineCount - 1)).text;
    // 					const col = lineText.indexOf(r.name);
    // 					if (col < 0) {
    // 					  	return false;
    // 					}
    // 					return new vscode.Range(lineIdx, col, lineIdx, col + r.name.length).contains(pos);
    // 			  	});
    // 			  	return hit ? buildHover(hit) : undefined;
    // 			}
    // 	  	}
    // 	)
    // );
    // Offers "Show Refactoring Example" in the lightbulb menu on flagged lines
    context.subscriptions.push(vscode.languages.registerCodeActionsProvider({ language: "python" }, {
        provideCodeActions(doc, range) {
            const results = smellMap.get(doc.uri.toString()) ?? [];
            const hit = results.find((r) => Math.max(0, r.lineno - 1) === range.start.line);
            if (!hit) {
                return [];
            }
            const action = new vscode.CodeAction(`💡 Show Refactoring Example for ${hit.smell}`, vscode.CodeActionKind.QuickFix);
            action.command = {
                command: "codeSmellDetector.showRefactoring",
                title: "Show Refactoring Example",
                arguments: [hit],
            };
            return [action];
        },
    }, { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] }));
    // ===== COMMANDS =====
    context.subscriptions.push(vscode.commands.registerCommand("codeSmellDetector.analyzeFile", () => {
        const doc = vscode.window.activeTextEditor?.document;
        if (doc) {
            schedule(doc, extPath, status, 0); // Immediate on manual trigger
        }
        else {
            vscode.window.showInformationMessage("PyCSD: no active Python file.");
        }
    }), vscode.commands.registerCommand("codeSmellDetector.showRefactoring", (r) => showRefactoring(r)));
    // onDidChangeTextDocument fires on EVERY edit so we debounce it to make it feel real-time
    // No need to run many subprocesses that end up bloating the system
    context.subscriptions.push(vscode.workspace.onDidChangeTextDocument((e) => {
        // Only react if there were actual content changes (not metadata)
        if (e.contentChanges.length > 0) {
            schedule(e.document, extPath, status, DEBOUNCE_MS);
        }
    }));
    // Analyse on saving
    context.subscriptions.push(vscode.workspace.onDidSaveTextDocument((doc) => {
        schedule(doc, extPath, status, 0);
    }));
    // Analyse on opening - use DEBOUNCE_MS for delay
    context.subscriptions.push(vscode.workspace.onDidOpenTextDocument((doc) => {
        if (doc.languageId === "python") {
            schedule(doc, extPath, status, DEBOUNCE_MS);
        }
    }));
    // Analyse every Python file when Extension loads
    vscode.workspace.textDocuments.forEach((doc) => {
        if (doc.languageId === "python") {
            schedule(doc, extPath, status, DEBOUNCE_MS);
        }
    });
    // Clean up when the document is closed
    context.subscriptions.push(vscode.workspace.onDidCloseTextDocument((doc) => {
        diagnostics.delete(doc.uri);
        smellMap.delete(doc.uri.toString());
        const t = timers.get(doc.uri.toString());
        if (t) {
            clearTimeout(t);
            timers.delete(doc.uri.toString());
        }
    }));
}
// ===================
// ===== CLEANUP =====
// ===================
function deactivate() {
    diagnostics?.dispose();
    timers.forEach(clearTimeout);
    timers.clear();
}
//# sourceMappingURL=extension.js.map