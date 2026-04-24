import os, sys, json, argparse, pathlib

_stdout = sys.stdout
sys.stdout = sys.stderr   # silence all print() from detector modules

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True, help="Python file to analyse")
    p.add_argument("--ext",  required=True, help="Extension install directory")
    args = p.parse_args()

    ext_path = pathlib.Path(args.ext)
    python_dir = ext_path / "python" / "dist"
    
    os.chdir(str(python_dir))
    sys.path.insert(0, str(python_dir))

    # Load all the files and modules
    try:
        import smell_detector_model_lrfs as det
    except ImportError as e:
        _emit(_stdout, {"error": str(e), "results": []})
        return

    trained = det.train_or_load_all(force_retrain=False)
    if not trained:
        _emit(_stdout, {"error": "No models loaded. Looked in: {python_dir}\n" f"Files present: {os.listdir(str(python_dir))}", "results": []})
        return

    try:
        um = det._load_um()
    except Exception as e:
        _emit(_stdout, {"error": str(e), "results": []})
        return

    # Starts analysing here
    df = det.predict_path(args.file, trained, um)
    if df is None or df.empty:
        _emit(_stdout, {"results": []})
        return

    smelly = df[df["Prediction"] != "Clean"]
    rows = []
    for _, r in smelly.iterrows():
        smell = r["Smell"]
        name  = str(r.get("Name", ""))
        # Strip module prefix and params to get bare identifier
        simple = name.split("(")[0].split(".")[-1]
        entry = {
            "smell":        smell,
            "name":         simple,
            "lineno":       int(r.get("lineno", 0)),
            "confidence":   round(float(r.get("Confidence", 0)), 4),
        }
        if smell == "LongMethod"        and r.get("MLOC")   is not None: entry["mloc"] = int(r["MLOC"])
        if smell == "LongParameterList" and r.get("NP")     is not None: entry["np"]   = int(r["NP"])
        if smell == "LongParameterList" and r.get("PAR")    is not None: entry["par"]  = int(r["PAR"])
        if smell == "LargeClass"        and r.get("CLOC")   is not None: entry["cloc"] = int(r["CLOC"])
        rows.append(entry)

    _emit(_stdout, {"results": rows})


def _emit(stream, obj):
    stream.write(json.dumps(obj) + "\n")
    stream.flush()


if __name__ == "__main__":
    main()