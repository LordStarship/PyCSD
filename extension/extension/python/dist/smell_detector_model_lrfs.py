import os, sys, warnings, importlib.util
import joblib, pandas as pd, numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV, KFold
from sklearn.preprocessing import LabelEncoder
from sklearn import metrics
from sklearn.metrics import f1_score

warnings.filterwarnings("ignore") # Ignore warnings

# For searching the best hyperparameter
GRID_RF = {
    'n_estimators': [5, 20, 50, 100],
    'max_features': ['sqrt'],
    'max_depth':    [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, None],
}

# Models for all code smells
# 'lrfs_cols' stores the exact column that contains relevant LRFS parameters in the .csv
# 'dataset' and 'saved' are exact matches within the same directory of this file
MODELS = {
    "LongMethod": {
        "dataset":     "LongMethod_YesNo.csv",
        "saved":       "longmethod_lrfs_rf_model.joblib",
        "drop_cols":   ["Kind", "understandname", "file"],
        "label_col":   "smell",
        "kind_filter": "Function",
        "fold_path":   "LM_data/data/",
        "lrfs_cols":   [19],
        "features":    ["MLOC"],
    },
    "LongParameterList": {
        "dataset":     "LongParameterList_YesNo.csv",
        "saved":       "longparameterlist_lrfs_rf_model.joblib",
        "drop_cols":   ["Kind", "understandname", "file"],
        "label_col":   "smell",
        "kind_filter": "Function",
        "fold_path":   "LPL_data/data/",
        "lrfs_cols":   [17, 19],
        "features":    ["number of parameter", "PAR"],
    },
    "LargeClass": {
        "dataset":     "LargeClass_cohesion_YesNo.csv",
        "saved":       "largeclass_lrfs_rf_model.joblib",
        "drop_cols":   ["Kind", "understandname", "file"],
        "label_col":   "smell",
        "kind_filter": "Class",
        "fold_path":   "LC_data/data/",
        "lrfs_cols":   [38],
        "features":    ["CLOC"],
    },
}

# ======================================
# ===== HELPER FUNCTIONS FOR MODEL =====
# ======================================

# Load the dataset, drop irrelevant columns for training
# Label the 'smell' columns with (1, 0) and change the relevant feature to numpy
def _load_dataset(cfg):
    df = pd.read_csv(cfg["dataset"])
    df = df.drop(columns=cfg["drop_cols"], errors="ignore")
    le = LabelEncoder()
    y  = le.fit_transform(df[cfg["label_col"]])
    X  = df[cfg["features"]].to_numpy()
    return X, y, le

# The Random Forest model (random_state=42 so no shuffling), with 10-fold (cv=10) and use all cores (n_jobs=-1)
def _make_search():
    return GridSearchCV(RandomForestClassifier(random_state=42), GRID_RF, cv=10, n_jobs=-1, scoring='accuracy',)

# Log the fold
# fold:2d for aligning single digit with double digit fold nicely when printed
# Sum all 1s in y_test and count it for the total smell
# F1 score by comparing actual smells (y_test) and predicted labels (pred) in 3 floating decimal
def _log_fold(fold, y_test, pred):
    print(f"    Fold {fold:2d}: {int(y_test.sum())} smelly  "
          f"F1={f1_score(y_test, pred, zero_division=0):.3f}  ") # zero_division = 0 for handling division by 0 to result 0

# Accumulate the predictions to one big dataset in the form of tuple
# Use GridSearch's best estimator to predict the relevant feature
# Return all predictions and all true labels and returns GridSearch's best parameter
def _accumulate(search, X_test, y_test, accum):
    """accum = (pred_all, true_all) — always updated together."""
    pred = search.best_estimator_.predict(X_test)
    pred_all, true_all = accum
    return np.append(pred_all, pred), np.append(true_all, y_test), search.best_params_

# Report evaluation after final fold
def _eval_report(true_all, pred_all):
    # Classification report of all true labels and predictions, with output becoming dictionary instead
    report = metrics.classification_report(true_all, pred_all, output_dict=True, zero_division=0)
    # Gets positive class, whether it's 1 or 1.0
    row = report.get('1', report.get('1.0', {}))
    print(f"\n    Confusion matrix:\n    {metrics.confusion_matrix(true_all, pred_all)}")
    print(f"\n    Classification report:")
    print(metrics.classification_report(true_all, pred_all,
              target_names=['Clean', 'Smelly'], zero_division=0))
    return {
        # If any key missing, returns 0, while rounds everything to 4 decimal poitns
        "Precision": round(row.get('precision', 0), 4),
        "Recall":    round(row.get('recall',    0), 4),
        "F1":        round(row.get('f1-score',  0), 4),
    }

# Check if pre-split dataset exists
# If there's a path to the fold and all train_fold(1-10) and test_fold(1-10) exists...
def _fold_csvs_exist(fold_path):
    return fold_path is not None and all(
        os.path.exists(fold_path + f"train_fold_{i}.csv") and
        os.path.exists(fold_path + f"test_fold_{i}.csv")
        for i in range(1, 11)
    )

# Trains using pre-fold CSV
def _run_on_fold_csvs(fold_path, lrfs_cols):
    accum      = (np.array([]), np.array([]))
    best_params = None
    print(f"    Using fold CSVs: {fold_path}  cols={lrfs_cols}")
    for fold in range(1, 11):
        train_df = pd.read_csv(fold_path + f"train_fold_{fold}.csv")
        test_df  = pd.read_csv(fold_path + f"test_fold_{fold}.csv")
        X_train  = train_df.iloc[:, :-1].to_numpy()[:, lrfs_cols] # Train only the 'lrfs_cols' column after converted to numpy 
        y_train  = train_df.iloc[:,  -1].to_numpy() # Train only the last column, see if it's smelly or not
        X_test   = test_df.iloc[:,  :-1].to_numpy()[:, lrfs_cols]
        y_test   = test_df.iloc[:,   -1].to_numpy()
        search   = _make_search() # GridSearch
        search.fit(X_train, y_train) # Train model
        pred_all, true_all, best_params = _accumulate(search, X_test, y_test, accum) # Accumulate into tuple
        accum = (pred_all, true_all) # Enter data into tuple
        _log_fold(fold, y_test, search.best_estimator_.predict(X_test)) # Log the folds
    return accum[0], accum[1], best_params # All predictions, all true labels, and best params

# If CSV folds do not exist, makes own folds instead
def _run_on_kfold(X, y):
    accum       = (np.array([]), np.array([]))
    best_params = None
    print("    Fold CSVs not found — using KFold(shuffle=False)")
    # 10-fold, fixed dataset, split generators to train_idx and test_idx, then enumerate +1 every fold
    # tr = train, te = test
    for fold, (tr, te) in enumerate(KFold(n_splits=10, shuffle=False).split(X), 1): 
        search = _make_search() # GridSearch
        search.fit(X[tr], y[tr]) # Train model 
        pred_all, true_all, best_params = _accumulate(search, X[te], y[te], accum) # Accumulate the data
        accum = (pred_all, true_all) # Enters data into tuple
        _log_fold(fold, y[te], search.best_estimator_.predict(X[te])) # Log the folds
    return accum[0], accum[1], best_params # All predictions, all true labels, and best params

# Main helper for train and evaluate the model
def _train_and_evaluate(X, y, fold_cfg=None):
    """
    fold_cfg — dict with keys 'fold_path' and 'lrfs_cols', or None.
               Groups the two fold-related parameters that always come
               from the same model config entry.
    """
    fold_path  = fold_cfg.get("fold_path")  if fold_cfg else None # Any fold path, otherwise None
    lrfs_cols  = fold_cfg.get("lrfs_cols") if fold_cfg else None # Any LRFS path, otherwise None

    if _fold_csvs_exist(fold_path):
        pred_all, true_all, best_params = _run_on_fold_csvs(fold_path, lrfs_cols) # If folds exist
    else:
        pred_all, true_all, best_params = _run_on_kfold(X, y) # If folds don't exists, make folds

    eval_m = _eval_report(true_all, pred_all) # Report evaluation
    final  = RandomForestClassifier(**best_params, random_state=42) ## **best_params for arguments, random_state=42 for no shuffle
    final.fit(X, y) # Train again for all datas after 10-fold cross-validation
    return final, eval_m # Return final model and report evaluation

# If there's any previously saved .joblib model, load those instead
def _load_saved(cfg, X, y, le):
    saved = joblib.load(cfg["saved"])
    model, le = saved["model"], saved["label_encoder"] # Use the label_encoder for the actual encoders
    if "eval_metrics" in saved:     
        eval_m = saved["eval_metrics"] # Saved evaluation metrics to save time
    else:
        print("  No eval_metrics in saved file — re-evaluating...")
        # If no saved evaluation metrics, quickly train and evaluate the model with no model argument
        _, eval_m = _train_and_evaluate(X, y, fold_cfg={"fold_path": cfg.get("fold_path"), "lrfs_cols": cfg.get("lrfs_cols")})
        joblib.dump({"model": model, "label_encoder": le, "eval_metrics": eval_m}, cfg["saved"]) # Save model this time around
    # Prints with 4 decimal points
    print(f"  Precision={eval_m['Precision']:.4f}  Recall={eval_m['Recall']:.4f}  F1={eval_m['F1']:.4f}") 
    return model, le, eval_m # Models, label encoder, and evaluation metrics

# Train and save the model to .joblib
def _train_and_save(cfg, X, y, le):
    print(f"  Training (KFold=10, GridSearchCV scoring=accuracy)...")
    # Train and evaluate the model
    model, eval_m = _train_and_evaluate(X, y, fold_cfg={"fold_path": cfg.get("fold_path"), "lrfs_cols": cfg.get("lrfs_cols")})
    # Save the model
    joblib.dump({"model": model, "label_encoder": le, "eval_metrics": eval_m}, cfg["saved"])
    print(f"\n  Saved → {cfg['saved']}") # Print saved model
    # Prints with 4 decimal points
    print(f"  Precision={eval_m['Precision']:.4f}  Recall={eval_m['Recall']:.4f}  F1={eval_m['F1']:.4f}")
    return model, le, eval_m # Models, label encoder, and evaluation metrics

# ==========================
# ===== MODEL FUNCTION =====
# ==========================

# Main function to train or load model
def train_or_load_all(force_retrain=False):
    results_rows, trained = [], {} # results_rows for CSV, trained for model

    # Looping through every model with every smell
    for smell_name, cfg in MODELS.items():
        print(f"\n{'='*65}\n  {smell_name}\n{'='*65}") # Print lines to make it readable

        # Check if the dataset is missing and move to the next model
        if not os.path.exists(cfg["dataset"]):
            print(f"  SKIP — dataset not found: {cfg['dataset']}")
            continue

        X, y, le = _load_dataset(cfg) # Load the features, labels, and encoder
        # Counts positive if there's 1 in labels, negative if there's 0 in labels
        pos, neg = int((y == 1).sum()), int((y == 0).sum()) 

        # If not force_retrain and model does exist
        if not force_retrain and os.path.exists(cfg["saved"]): 
            print(f"  Loading: {cfg['saved']}")
            model, le, eval_m = _load_saved(cfg, X, y, le) # Load saved model
        else:
            print(f"  Dataset: {len(y)} samples  ({pos} smelly, {neg} clean)") # Print dataset
            model, le, eval_m = _train_and_save(cfg, X, y, le) # Train and save new model

        trained[smell_name] = (model, le, eval_m) # Dictionary so easy to refer later
        results_rows.append({
            "Smell": smell_name, "Level": cfg["kind_filter"],
            "N_total": len(y), "N_smelly": pos, "N_clean": neg,
            "Imbalance_ratio": f"1:{neg // pos if pos else '?'}", # Integer division, if no positive smell then output '?'
            "Precision": eval_m["Precision"],
            "Recall":    eval_m["Recall"],
            "F1":        eval_m["F1"],
        })

    # If there's any data
    if results_rows: 
        df_res = pd.DataFrame(results_rows) # Convert the list to table
        df_res.to_csv("smell_lrfs_results.csv", index=False) # Convert to CSV, index=False to avoid extra columns
        print(f"\n{'='*65}\n  Summary saved → smell_lrfs_results.csv\n{'='*65}")
        print(df_res[["Smell", "Level", "N_total", "N_smelly","Precision", "Recall", "F1"]].to_string(index=False))

    return trained # Final output will be { "LongMethod": (model, encoder, metrics) }

# =====================================================
# ===== HELPER FUNCTIONS FOR DETECTING CODE SMELL =====
# =====================================================

# Load metrics Python file for analyzing the external file's metrics
def _load_um():
    # Current script path -> gets directory of script -> path join with /
    um_path = Path(__file__).resolve().parent / "metrics.py"
    if not um_path.exists():
        raise FileNotFoundError(f"metrics.py not found in {um_path.parent}")
    spec   = importlib.util.spec_from_file_location("metrics", um_path) # Creates import blueprint
    module = importlib.util.module_from_spec(spec) # Creates empty module object
    spec.loader.exec_module(module) # Executes the file
    return module # Now able to load via um.function()

# Converts Python file to structured metrics
def _extract(filepath, um):
    filepath = str(Path(filepath).resolve()) # Normalize Path with resolve()
    try:
        parsed = um._parse_file(filepath) # Parse into AST, see understand_metrics.py
    except Exception as e:
        print(f"  [skip] {filepath}: {e}") # Skip if can't be parsed
        return [], []
    module_name = um._module_name_from_path(filepath) # Extract module name, see understand_metrics.py
    return (
        um.analyze_functions(filepath, parsed, module_name), # Analyse the metrics on functions, see understand_metrics.py
        um.analyze_classes(filepath, parsed, module_name), # Analyze the metrics on classes, see understand_metrics.py
    )

# Convert metrics to ML prediction
def _predict_rows(rows, model, feature_cols, smell_name):
    # Making sure the rows have every required feature in feature_cols
    # I.e. is MLOC in rows? is CLOC in rows?
    valid = [r for r in rows if all(c in r for c in feature_cols)]
    if not valid:
        return [] # Skip if there isn't any

    # Transforms [{ MLOC:10 }, { MLOC:20 }] to [[10], [20]], making sure it's float
    X     = np.array([[float(r[c]) for c in feature_cols] for r in valid]) 
    probs = model.predict_proba(X)[:, 1] # Probability of smelly, confusion matrix
    preds = model.predict(X) # Return [1, 0, 1]

    out = []
    
    # Combines the row, prediction, and probability in zip
    for r, pred, prob in zip(valid, preds, probs):
        entry = {
            "Smell":      smell_name,
            "File":       r.get("File", ""),
            "Name":       r.get("Name", ""),
            "lineno":     int(float(r.get("lineno", 0))), # Get line number, if null outputs 0
            "Prediction": smell_name if pred == 1 else "Clean", # The name of the smell if the class is 1 otherwise outputs "Clean"
            "Confidence": round(float(prob), 4),
        }
        if smell_name == "LongMethod":
            entry["MLOC"] = r.get("MLOC")
        elif smell_name == "LongParameterList":
            entry.update({"NP": r.get("number of parameter"), "PAR": r.get("PAR")}) # Add Eextra fields with entry.update()
        elif smell_name == "LargeClass":
            entry["CLOC"] = r.get("CLOC")
        out.append(entry)   
    return out 
    # Final output will be [{ "Smell": "LongMethod", "Prediction": "LongMethod", "Confidence": 0.82 }]

# ====== MAIN FUNCTION FOR DETECTING CODE SMELL ======

# Detecting the code smell with CSV output
def predict_path(target, trained_models, um, output_csv=None):
    target = Path(target) 
    # is_dir() checks if it's a folder, if it is then sorts all files with .py extension, otherwise it's just target, wrap in list
    files  = sorted(target.rglob("*.py")) if target.is_dir() else [target] 

    # Found how many Python files in a folder
    if target.is_dir():
        print(f"Found {len(files)} .py files in {target}")

    all_rows = []
    # Check how many files
    for i, f in enumerate(files, 1):
        if target.is_dir():
            pct = int(40 * i / len(files)) # If folder, show progress bar
            # \r to update the same line, end="" prevents new line, flush=True for immediate print
            print(f"\r  [{i}/{len(files)}] [{'#'*pct}{'.'*(40-pct)}]", end="", flush=True) 

        # Extract metrics by parsing them and analyzing them
        func_rows, class_rows = _extract(f, um)
        # We only need model from { "LongMethod": (model, encoder, metrics) }
        for smell_name, (model, _, _) in trained_models.items():
            cfg  = MODELS[smell_name] # Get the smell name
            rows = func_rows if cfg["kind_filter"] == "Function" else class_rows # Filter function or class code smell
            all_rows.extend(_predict_rows(rows, model, cfg["features"], smell_name)) # Merges with other smell

    # End progress bar if it's a folder
    if target.is_dir(): 
        print()

    # If there's no smell
    if not all_rows:
        print("No results.")
        return None

    combined = pd.DataFrame(all_rows) # Combines to a dataframe
    print(f"\n{'='*65}")
    for smell in MODELS:
        sub      = combined[combined["Smell"] == smell] # Filter rows by smell type
        detected = (sub["Prediction"] != "Clean").sum() # Sum of the detected smell
        if len(sub): 
            print(f"  {smell:<22} {len(sub):>4} analysed  {detected:>3} detected ({detected/len(sub):.1%})") # Formatting for print
        else:
            print(f"  {smell:<22} no rows")
    print(f"{'='*65}")

    # Save if there's any output_csv requested by user
    if output_csv:
        combined.to_csv(output_csv, index=False)
        print(f"\nResults saved → {output_csv}")

    return combined # Return the dataframe

# ===== MAIN CLASS =====

if __name__ == "__main__":
    # Argument of python is less than 2
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python smell_detector_lrfs.py  myfile.py")
        print("  python smell_detector_lrfs.py  path/to/folder/")
        print("  python smell_detector_lrfs.py  myfile.py  --output results.csv") # Outputs smell in files
        print("  python smell_detector_lrfs.py  myfile.py  --retrain") # Retrain and analyze after
        print("  python smell_detector_lrfs.py  --train-only") # Train the model
        sys.exit(1) # Error

    force_retrain = "--retrain"    in sys.argv
    train_only    = "--train-only" in sys.argv
    # If there's any output in argument, the next argument is the file name
    output        = sys.argv[sys.argv.index("--output") + 1] if "--output" in sys.argv else None
    # If it's train-only then no target
    target        = None if train_only else sys.argv[1]

    print(f"Working directory : {os.path.abspath('.')}")
    if target:
        print(f"Target            : {os.path.abspath(target)}")
    print(f"Methodology       : LRFS — KFold(10), GridSearchCV(cv=10, scoring=accuracy)")
    print(f"                    Vatanapakorn et al. (2022)\n")

    # Train or load all models, see if it's any force_retrain
    trained = train_or_load_all(force_retrain=force_retrain)
    if not trained:
        print("No models available. Place the dataset CSVs in the working directory.")
        sys.exit(1) # Error

    if train_only:
        sys.exit(0) # Success

    um = _load_um() # Load understand_metrics.py
    predict_path(target, trained, um, output_csv=output) # Run prediction