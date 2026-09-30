"""Train from raw data, select by grouped cross-validation, then test once.

Run: .venv/Scripts/python.exe -B train.py
Old training code is preserved in legacy/train_original.py.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import (ExtraTreesRegressor, RandomForestRegressor,
                              GradientBoostingRegressor, HistGradientBoostingRegressor)
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit, GroupKFold

from model_pipeline import FEATURES, make_pipeline

ROOT = Path(__file__).resolve().parent
SEED = 42


def metrics(y, prediction):
    return {"mae": float(mean_absolute_error(y, prediction)),
            "rmse": float(np.sqrt(mean_squared_error(y, prediction))),
            "r2": float(r2_score(y, prediction))}


def main():
    dataset = ROOT / "employee_burnout.csv"
    raw = pd.read_csv(dataset)
    data = raw.dropna(subset=["Burn Rate"]).copy()
    X, y = data[FEATURES], data["Burn Rate"]
    # Identical predictor rows stay together, even when labels differ.
    # No target values are used to define groups or choose the split.
    groups = pd.util.hash_pandas_object(X, index=False).to_numpy()
    train_idx, test_idx = next(GroupShuffleSplit(
        n_splits=1, test_size=0.2, random_state=SEED).split(X, y, groups))
    X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
    train_groups = groups[train_idx]
    assert not set(train_groups).intersection(groups[test_idx])
    folds = list(GroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(
        X_train, y_train, train_groups))
    for fit, validate in folds:
        assert not set(train_groups[fit]).intersection(train_groups[validate])

    candidates = {
        "Mean baseline": DummyRegressor(strategy="mean"),
        "Ridge Regression": Ridge(alpha=1.0),
        "Random Forest": RandomForestRegressor(
            n_estimators=160, min_samples_leaf=3, n_jobs=2, random_state=SEED),
        "Extra Trees": ExtraTreesRegressor(
            n_estimators=160, min_samples_leaf=3, n_jobs=2, random_state=SEED),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=250, learning_rate=0.05, max_depth=3, random_state=SEED),
        "Histogram Gradient Boosting": HistGradientBoostingRegressor(
            max_iter=220, learning_rate=0.06, max_leaf_nodes=15,
            l2_regularization=2.0, early_stopping=False, random_state=SEED),
    }
    print(f"Raw labeled rows: {len(data)}; train: {len(train_idx)}; test: {len(test_idx)}", flush=True)
    print("Five-fold grouped CV; raw preprocessing fitted independently in each fold.", flush=True)
    results = []
    for name, estimator in candidates.items():
        fold_scores = []
        for fold, (fit, validate) in enumerate(folds, 1):
            pipeline = make_pipeline(clone(estimator))
            pipeline.fit(X_train.iloc[fit], y_train.iloc[fit])
            score = metrics(y_train.iloc[validate], pipeline.predict(X_train.iloc[validate]))
            fold_scores.append(score)
            print(f"{name}: fold {fold}/5 RMSE={score['rmse']:.5f}", flush=True)
        results.append({
            "model": name,
            **{f"cv_{key}": float(np.mean([score[key] for score in fold_scores]))
               for key in ("mae", "rmse", "r2")},
            "cv_rmse_std": float(np.std([score["rmse"] for score in fold_scores], ddof=1)),
            "folds": fold_scores,
        })

    results.sort(key=lambda row: row["cv_rmse"])
    winner = results[0]["model"]
    final_model = make_pipeline(clone(candidates[winner]))
    final_model.fit(X_train, y_train)
    # First and only use of held-out targets for evaluating the chosen model.
    test_predictions = final_model.predict(X.iloc[test_idx])
    test_metrics = metrics(y.iloc[test_idx], test_predictions)
    version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    directory = ROOT / "saved_models" / "releases" / version
    directory.mkdir(parents=True)
    report = {
        "version": version, "model_name": winner, "selection_metric": "lowest mean CV RMSE",
        "features": FEATURES, "target": "Burn Rate", "seed": SEED, "cv_folds": 5,
        "raw_rows": len(raw), "labeled_rows": len(data),
        "unlabeled_rows_excluded": int(raw["Burn Rate"].isna().sum()),
        "train_rows": len(train_idx), "test_rows": len(test_idx),
        "split": "80/20 GroupShuffleSplit by identical raw predictors; GroupKFold on training only",
        "train_test_group_overlap": 0, "cv_group_overlap": 0,
        "preprocessing": "training-fold median imputation, one-hot encoding and scaling",
        "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        "sklearn_version": sklearn.__version__, "candidates": results,
        "held_out_test": test_metrics,
        "test_complete_inputs": metrics(y.iloc[test_idx][X.iloc[test_idx].notna().all(axis=1)],
             test_predictions[X.iloc[test_idx].notna().all(axis=1)]),
        "limitations": [
            "Internal held-out evaluation, not validation on a new organization.",
            "Missing target rows are excluded, which may introduce selection bias.",
            "Predictions estimate the dataset score, not a probability or diagnosis.",
            "The winner is best among these six candidates under this validation protocol.",
        ],
    }
    # Save preprocessing with the model so inference cannot drift.
    joblib.dump({"pipeline": final_model, "metadata": report}, directory / "model.joblib")
    (directory / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    pd.DataFrame([{key: value for key, value in row.items() if key != "folds"}
                  for row in results]).to_csv(directory / "comparison.csv", index=False)
    membership = pd.DataFrame({"employee_id": data["Employee ID"], "split": "train"})
    membership.iloc[test_idx, membership.columns.get_loc("split")] = "test"
    membership.to_csv(directory / "split_membership.csv", index=False)
    manifest = ROOT / "saved_models" / "active_model.json"
    temporary = manifest.with_suffix(".tmp")
    temporary.write_text(json.dumps({"version": version, "model_name": winner}, indent=2))
    temporary.replace(manifest)
    # Convenient copies for reviewing the current run in the project root.
    (ROOT / "model_comparison.csv").write_bytes((directory / "comparison.csv").read_bytes())
    (ROOT / "training_report.json").write_bytes((directory / "report.json").read_bytes())
    print(f"SELECTED: {winner}\nHELD-OUT TEST: {test_metrics}\nVERSION: {version}", flush=True)
    print(f"Report: {directory / 'report.json'}", flush=True)


if __name__ == "__main__":
    main()
