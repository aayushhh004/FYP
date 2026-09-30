# ============================================================
# EMPLOYEE BURNOUT PREDICTION
# Resource Allocation Prediction
# Linear Regression vs Random Forest vs Extra Trees
# ============================================================

import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ============================================================
# 1. LOAD DATA
# ============================================================

df = pd.read_csv("employee_burnout_filled.csv")

print("Dataset shape:", df.shape)
print("\nColumns:")
print(df.columns.tolist())


# ============================================================
# 2. DEFINE FEATURES AND TARGET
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
# 3. SELECT X AND y
# ============================================================

X = df[features]
y = df[target]

# ============================================================
# 4. REMOVE MISSING VALUES
# ============================================================

# Make sure rows with missing values in the selected
# features/target don't cause problems during training.

data = pd.concat([X, y], axis=1).dropna()

X = data[features]
y = data[target]

print("\nData after removing missing values:")
print("X shape:", X.shape)
print("y shape:", y.shape)

# ============================================================
# 5. TRAIN-TEST SPLIT
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

print("\nTraining samples:", X_train.shape[0])
print("Testing samples:", X_test.shape[0])


# ============================================================
# 6. CREATE MODELS
# ============================================================

models = {

    "Linear Regression": LinearRegression(),

    "Random Forest": RandomForestRegressor(
        n_estimators=200,
        random_state=42,
        n_jobs=-1
    ),

    "Extra Trees": ExtraTreesRegressor(
        n_estimators=200,
        random_state=42,
        n_jobs=-1
    )
}


# ============================================================
# 7. TRAIN AND EVALUATE MODELS
# ============================================================

results = []

for name, model in models.items():

    print("\n" + "=" * 60)
    print("Training:", name)
    print("=" * 60)

    # Train
    model.fit(X_train, y_train)

    # Predict
    y_pred = model.predict(X_test)

    # Evaluation metrics
    mae = mean_absolute_error(y_test, y_pred)

    mse = mean_squared_error(y_test, y_pred)

    rmse = np.sqrt(mse)

    r2 = r2_score(y_test, y_pred)

    # Store results
    results.append({
        "Model": name,
        "MAE": mae,
        "MSE": mse,
        "RMSE": rmse,
        "R2 Score": r2
    })

    print("MAE :", round(mae, 4))
    print("MSE :", round(mse, 4))
    print("RMSE:", round(rmse, 4))
    print("R2  :", round(r2, 4))


# ============================================================
# 8. COMPARE MODELS
# ============================================================

results_df = pd.DataFrame(results)

print("\n\n")
print("=" * 70)
print("MODEL COMPARISON")
print("=" * 70)

print(results_df.to_string(index=False))


# ============================================================
# 9. SAVE MODEL COMPARISON
# ============================================================

results_df.to_csv(
    "model_comparison_mental.csv",
    index=False
)


# ============================================================
# 10. SAVE ALL THREE MODELS
# ============================================================

joblib.dump(
    models["Linear Regression"],
    "linear_regression_model_mental.pkl"
)

joblib.dump(
    models["Random Forest"],
    "random_forest_model_mental.pkl"
)

joblib.dump(
    models["Extra Trees"],
    "extra_trees_model_mental.pkl"
)


# ============================================================
# 11. SAVE FEATURE NAMES
# ============================================================

joblib.dump(
    features,
    "model_features_mental.pkl"
)


# ============================================================
# 12. DETERMINE BEST MODEL
# ============================================================

# For regression:
# Higher R2 = better
# Lower RMSE = better

best_model = results_df.loc[
    results_df["R2 Score"].idxmax()
]

print("\n")
print("=" * 70)
print("BEST MODEL")
print("=" * 70)

print("Model :", best_model["Model"])
print("R2    :", round(best_model["R2 Score"], 4))
print("RMSE  :", round(best_model["RMSE"], 4))
print("MAE   :", round(best_model["MAE"], 4))


print("\nAll models have been saved successfully!")
print("\nSaved files:")
print("1. linear_regression_model_mental.pkl")
print("2. random_forest_model_mental.pkl")
print("3. extra_trees_model_mental.pkl")
print("4. model_features_mental.pkl")
print("5. model_comparison_mental.csv")