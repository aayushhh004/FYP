"""Validation and active-pipeline tests; no training is run."""
import unittest
import pandas as pd
from pathlib import Path
from unittest.mock import patch

from model_pipeline import FIELD_COLUMNS, FEATURES
import predict


class PredictionTests(unittest.TestCase):
    def setUp(self):
        self.inputs = dict(gender="Female", company_type="Service", wfh_setup="Yes",
                           designation=2, resource_allocation=5, mental_fatigue=6.5)

    def test_matches_saved_pipeline(self):
        frame = pd.DataFrame([{column:self.inputs[field] for field,column in FIELD_COLUMNS.items()}], columns=FEATURES)
        bundle = predict.load_model()
        expected = bundle["pipeline"].predict(frame)[0]
        self.assertAlmostEqual(predict.predict_burn_rate(**self.inputs), expected, places=12)
        self.assertEqual(predict.predict_details(**self.inputs)["model_version"], bundle["metadata"]["version"])

    def test_invalid_values(self):
        for name,value in [("gender","unknown"),("designation",2.5),("resource_allocation",0),
                           ("mental_fatigue",float("nan")),("mental_fatigue",11)]:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    predict.predict_burn_rate(**{**self.inputs,name:value})

    def test_categories_are_normalized(self):
        self.assertEqual(predict.predict_burn_rate(**self.inputs),
                         predict.predict_burn_rate(**{**self.inputs,"gender":" FEMALE "}))

    def test_missing_active_model_does_not_fall_back(self):
        with patch.object(Path,"is_file",return_value=False):
            with self.assertRaises(FileNotFoundError):
                predict.predict_burn_rate(**self.inputs)

    def test_training_report_and_splits_are_consistent(self):
        from sklearn.model_selection import GroupKFold
        metadata = predict.load_model()["metadata"]
        self.assertEqual(metadata["model_name"], min(metadata["candidates"], key=lambda row:row["cv_rmse"])["model"])
        raw = pd.read_csv(predict.PROJECT_DIR / "employee_burnout.csv").dropna(subset=["Burn Rate"])
        membership = pd.read_csv(predict.PROJECT_DIR / "saved_models" / "releases" / metadata["version"] / "split_membership.csv")
        self.assertEqual(len(membership), len(raw))
        groups = pd.util.hash_pandas_object(raw[FEATURES], index=False).to_numpy()
        train = membership["split"].to_numpy() == "train"
        self.assertFalse(set(groups[train]) & set(groups[~train]))
        train_groups = groups[train]
        for fit, val in GroupKFold(n_splits=5,shuffle=True,random_state=42).split(raw[train],groups=train_groups):
            self.assertFalse(set(train_groups[fit]) & set(train_groups[val]))
        pipeline = predict.load_model()["pipeline"]
        fill = pipeline.named_steps["preprocess"].named_transformers_["numbers"].named_steps["fill"]
        self.assertEqual(fill.statistics_.tolist(), raw.loc[train, ["Designation","Resource Allocation","Mental Fatigue Score"]].median().tolist())


if __name__ == "__main__":
    unittest.main()
