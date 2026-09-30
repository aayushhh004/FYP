import argparse
import json
import math
from pathlib import Path

import joblib
from functools import lru_cache
from threading import Lock
from threadpoolctl import threadpool_limits

PROJECT_DIR = Path(__file__).resolve().parent
PREDICTION_LOCK = Lock()


def _category(value, choices, label):
    value = str(value).strip().lower()
    if value not in choices:
        raise ValueError(f"{label} must be one of: {', '.join(choices)}.")
    return value


def _number(value, low, high, label, integer=False):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(number) or not low <= number <= high:
        raise ValueError(f"{label} must be between {low} and {high}.")
    if integer and not number.is_integer():
        raise ValueError(f"{label} must be a whole number.")
    return number


def encode_employee(gender, company_type, wfh_setup, designation,
                    resource_allocation, mental_fatigue):
    """Validate raw fields and reproduce the existing training encoding."""
    gender = _category(gender, ("female", "male"), "Gender")
    company_type = _category(company_type, ("product", "service"), "Company type")
    wfh_setup = _category(wfh_setup, ("yes", "no"), "WFH setup")
    return {
        "Gender_Female": float(gender == "female"),
        "Gender_Male": float(gender == "male"),
        "Company Type_Product": float(company_type == "product"),
        "Company Type_Service": float(company_type == "service"),
        "WFH Setup Available_No": float(wfh_setup == "no"),
        "WFH Setup Available_Yes": float(wfh_setup == "yes"),
        "Designation": _number(designation, 0, 5, "Designation", integer=True),
        "Resource Allocation": _number(
            resource_allocation, 1, 10, "Resource allocation", integer=True),
        "Mental Fatigue Score": _number(mental_fatigue, 0, 10, "Mental fatigue"),
    }


def load_model(model_dir=None):
    """Load the active versioned bundle; never silently substitute an old model."""
    directory = Path(model_dir) if model_dir else PROJECT_DIR / "saved_models"
    manifest_path = directory / "active_model.json"
    if not manifest_path.is_file():
        raise FileNotFoundError("Required prediction file not found. Run train.py first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version = manifest["version"]
    if not version.isalnum():
        raise ValueError("Invalid model version.")
    return _cached_bundle(str(directory / "releases" / version / "model.joblib"))


@lru_cache(maxsize=2)
def _cached_bundle(path):
    return joblib.load(path)


def model_information(model_dir=None):
    metadata = load_model(model_dir)["metadata"]
    return {key: metadata[key] for key in
            ("version", "model_name", "selection_metric", "held_out_test", "limitations")}


def predict_details(gender, company_type, wfh_setup, designation,
                    resource_allocation, mental_fatigue, model_dir=None):
    import pandas as pd
    from model_pipeline import FIELD_COLUMNS, FEATURES
    encode_employee(gender, company_type, wfh_setup, designation,
                    resource_allocation, mental_fatigue)
    values = dict(gender=str(gender).strip().title(),
                  company_type=str(company_type).strip().title(),
                  wfh_setup=str(wfh_setup).strip().title(),
                  designation=float(designation), resource_allocation=float(resource_allocation),
                  mental_fatigue=float(mental_fatigue))
    row = pd.DataFrame([{column: values[field] for field, column in FIELD_COLUMNS.items()}], columns=FEATURES)
    # A single-row request does not benefit from starting many native threads.
    # The lock also keeps the temporary thread setting consistent across requests.
    with PREDICTION_LOCK:
        bundle = load_model(model_dir)
        with threadpool_limits(limits=1):
            score = float(bundle["pipeline"].predict(row)[0])
    if not math.isfinite(score):
        raise ValueError("The model returned a non-finite prediction.")
    return {"burn_rate": score, "model_name": bundle["metadata"]["model_name"],
            "model_version": bundle["metadata"]["version"]}


def predict_burn_rate(gender, company_type, wfh_setup, designation,
                      resource_allocation, mental_fatigue, model_dir=None):
    return predict_details(gender, company_type, wfh_setup, designation,
                           resource_allocation, mental_fatigue, model_dir)["burn_rate"]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Predict Burn Rate using the validation-selected model.")
    parser.add_argument("--gender", required=True, help="Female or Male")
    parser.add_argument("--company-type", required=True, help="Product or Service")
    parser.add_argument("--wfh-setup", required=True, help="Yes or No")
    parser.add_argument("--designation", required=True, help="Whole number from 0 to 5")
    parser.add_argument("--resource-allocation", required=True,
                        help="Whole number from 1 to 10")
    parser.add_argument("--mental-fatigue", required=True, help="Number from 0 to 10")
    args = parser.parse_args(argv)
    try:
        score = predict_burn_rate(**vars(args))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Predicted Burn Rate: {score:.4f}")
    print("Model:", model_information()["model_name"], "| Training target scale: 0 to 1")
    if not 0 <= score <= 1:
        print("Note: this estimate falls outside the training target range.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
