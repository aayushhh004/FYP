"""Shared raw feature names and leakage-safe preprocessing."""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FIELD_COLUMNS = {
    "gender": "Gender", "company_type": "Company Type",
    "wfh_setup": "WFH Setup Available", "designation": "Designation",
    "resource_allocation": "Resource Allocation", "mental_fatigue": "Mental Fatigue Score",
}
CATEGORICAL = ["Gender", "Company Type", "WFH Setup Available"]
NUMERIC = ["Designation", "Resource Allocation", "Mental Fatigue Score"]
FEATURES = list(FIELD_COLUMNS.values())


def make_pipeline(model):
    # Each fit learns its own medians/categories/scales from that training fold only.
    preprocess = ColumnTransformer([
        ("categories", Pipeline([
            ("fill", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), CATEGORICAL),
        ("numbers", Pipeline([
            ("fill", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
        ]), NUMERIC),
    ])
    return Pipeline([("preprocess", preprocess), ("model", model)])
