import pandas as pd
import joblib


# ============================================================
# 1. LOAD DATA
# ============================================================

df = pd.read_csv("employee_burn_clean.csv")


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
    "Designation"
]

target = "Resource Allocation"


# ============================================================
# 3. LOAD TRAINED EXTRA TREES MODEL
# ============================================================

model = joblib.load("extra_trees_model.pkl")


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

df[target] = df[target].round(0)


# ============================================================
# 8. CHECK RESULTS
# ============================================================

print("Missing Resource Allocation after filling:",
      df[target].isna().sum())


# ============================================================
# 9. SAVE COMPLETED DATASET
# ============================================================

df.to_csv(
    "employee_burnout_filled.csv",
    index=False
)

print("\nSuccessfully filled missing Resource Allocation values.")

print("Saved as:")
print("employee_burnout_filled.csv")