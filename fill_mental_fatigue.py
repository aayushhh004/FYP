import pandas as pd
import joblib


# ============================================================
# 1. LOAD DATA
# ============================================================

df = pd.read_csv("employee_burnout_filled.csv")


# ============================================================
# 2. FEATURES USED BY EXTRA TREES
# ============================================================

features = [
    "Gender_Female",
    "Gender_Male",
    "Company Type_Product",
    "Company Type_Service",
    "WFH Setup Available_No",
    "WFH Setup Available_Yes",
    "Designation",
    "Resource Allocation"
]

target = "Mental Fatigue Score"


# ============================================================
# 3. LOAD TRAINED EXTRA TREES MODEL
# ============================================================

model = joblib.load("random_forest_model_mental.pkl")


# ============================================================
# 4. FIND MISSING RESOURCE ALLOCATION ROWS
# ============================================================

missing_mask = df[target].isna()

print("Missing Resource Allocation before filling:",
      missing_mask.sum())


# ============================================================
# 5. PREDICT ONLY MISSING VALUES
# ============================================================

X_missing = df.loc[missing_mask, features]

predictions = model.predict(X_missing)


# ============================================================
# 6. FILL MISSING VALUES
# ============================================================

df.loc[missing_mask, target] = predictions


# ============================================================
# 7. OPTIONAL: ROUND RESOURCE ALLOCATION
# ============================================================

# If Resource Allocation is supposed to be a whole-number
# score such as 1, 2, 3, ..., 10:

df[target] = df[target].round(1)


# ============================================================
# 8. CHECK RESULTS
# ============================================================

print("Missing Mental Fatigue Score after filling:",
      df[target].isna().sum())


# ============================================================
# 9. SAVE COMPLETED DATASET
# ============================================================

df.to_csv(
    "employee_burnout_final.csv",
    index=False
)

print("\nSuccessfully filled missing Mental Fatigue Score values.")

print("Saved as:")
print("employee_burnout_final.csv")