# ============================================================
# EMPLOYEE BURNOUT PREDICTION
# MODEL COMPARISON
#
# Target: Burn Rate
#
# Models:
#   1. Linear Regression
#   2. Ridge Regression
#   3. Random Forest
#   4. Extra Trees
#   5. Gradient Boosting
#   6. Artificial Neural Network (PyTorch)
#
# Evaluation:
#   - 5-Fold Cross Validation
#   - MAE
#   - MSE
#   - RMSE
#   - R2
#
# Output:
#   - Trained models
#   - Scaler
#   - Model comparison CSV
#   - Training log
#   - ANN training history
#   - Model architecture information
# ============================================================


# ============================================================
# 1. IMPORT LIBRARIES
# ============================================================

import os
import json
import random
import logging

import numpy as np
import pandas as pd
import joblib

import torch
import torch.nn as nn

from torch.utils.data import TensorDataset, DataLoader

from sklearn.model_selection import train_test_split, KFold
from sklearn.preprocessing import StandardScaler

from sklearn.linear_model import LinearRegression, Ridge

from sklearn.ensemble import (
    RandomForestRegressor,
    ExtraTreesRegressor,
    GradientBoostingRegressor
)

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ============================================================
# 2. CONFIGURATION
# ============================================================

DATASET_PATH = "employee_burnout_final.csv"

TARGET = "Burn Rate"

TEST_SIZE = 0.20
RANDOM_STATE = 42

N_SPLITS = 5

# ANN settings
BATCH_SIZE = 64
ANN_EPOCHS = 100
ANN_LEARNING_RATE = 0.001
ANN_PATIENCE = 15

MODEL_DIR = "saved_models"

LOG_FILE = "training_log.txt"
RESULTS_FILE = "model_comparison.csv"
ARCHITECTURE_FILE = "model_architectures.txt"
ANN_HISTORY_FILE = "ann_training_history.csv"


# ============================================================
# 3. CREATE DIRECTORIES
# ============================================================

os.makedirs(MODEL_DIR, exist_ok=True)


# ============================================================
# 4. LOGGING SETUP
# ============================================================

logger = logging.getLogger()

logger.setLevel(logging.INFO)

formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s - %(message)s"
)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

# File handler
file_handler = logging.FileHandler(
    LOG_FILE,
    mode="w",
    encoding="utf-8"
)
file_handler.setFormatter(formatter)

logger.addHandler(console_handler)
logger.addHandler(file_handler)


# ============================================================
# 5. RANDOM SEED
# ============================================================

def set_seed(seed=42):

    random.seed(seed)

    np.random.seed(seed)

    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


set_seed(RANDOM_STATE)


# ============================================================
# 6. DEVICE
# ============================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

logging.info("=" * 80)
logging.info("EMPLOYEE BURNOUT PREDICTION - MODEL TRAINING")
logging.info("=" * 80)

logging.info(f"Using device: {device}")


# ============================================================
# 7. LOAD DATASET
# ============================================================

logging.info("\nLoading dataset...")

df = pd.read_csv(DATASET_PATH)

logging.info(f"Dataset shape: {df.shape}")

logging.info("\nDataset columns:")

for column in df.columns:
    logging.info(f"  - {column}")


# ============================================================
# 8. CHECK MISSING VALUES
# ============================================================

logging.info("\nChecking missing values...")

missing_values = df.isnull().sum()

if missing_values.sum() == 0:

    logging.info("No missing values found.")

else:

    logging.warning("Missing values detected:")

    logging.warning(
        missing_values[missing_values > 0]
    )


# ============================================================
# 9. DEFINE FEATURES AND TARGET
# ============================================================

if TARGET not in df.columns:

    raise ValueError(
        f"Target column '{TARGET}' was not found."
    )


X = df.drop(columns=[TARGET])

y = df[TARGET]


# ============================================================
# 10. ENSURE NUMERIC FEATURES
# ============================================================

logging.info("\nFeature data types:")

logging.info(str(X.dtypes))


# Convert any unexpected categorical columns
# into one-hot encoded columns.

categorical_columns = X.select_dtypes(
    include=["object", "category"]
).columns.tolist()


if len(categorical_columns) > 0:

    logging.info(
        f"\nCategorical columns found: {categorical_columns}"
    )

    X = pd.get_dummies(
        X,
        columns=categorical_columns,
        drop_first=False
    )

else:

    logging.info("\nNo additional categorical columns found.")


# Ensure all values are numeric
X = X.astype(float)

y = pd.to_numeric(y, errors="coerce")


# ============================================================
# 11. REMOVE INVALID TARGET ROWS
# ============================================================

valid_target_mask = y.notna()

X = X.loc[valid_target_mask].copy()
y = y.loc[valid_target_mask].copy()


logging.info(
    f"\nFinal feature matrix shape: {X.shape}"
)

logging.info(
    f"Final target shape: {y.shape}"
)

logging.info("\nFeatures used for prediction:")

for i, column in enumerate(X.columns, start=1):

    logging.info(
        f"{i:02d}. {column}"
    )


# ============================================================
# 12. TRAIN / TEST SPLIT
# ============================================================

logging.info("\n" + "=" * 80)
logging.info("TRAIN / TEST SPLIT")
logging.info("=" * 80)

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE
)


logging.info(
    f"Training samples: {len(X_train)}"
)

logging.info(
    f"Testing samples : {len(X_test)}"
)

logging.info(
    f"Number of features: {X_train.shape[1]}"
)


# ============================================================
# 13. EVALUATION FUNCTION
# ============================================================

def calculate_metrics(y_true, y_pred):

    mae = mean_absolute_error(
        y_true,
        y_pred
    )

    mse = mean_squared_error(
        y_true,
        y_pred
    )

    rmse = np.sqrt(mse)

    r2 = r2_score(
        y_true,
        y_pred
    )

    return {
        "MAE": mae,
        "MSE": mse,
        "RMSE": rmse,
        "R2": r2
    }


# ============================================================
# 14. CROSS VALIDATION FUNCTION
# ============================================================

def cross_validate_model(
    model,
    X_data,
    y_data,
    model_name,
    scale=False
):

    logging.info("\n")
    logging.info("-" * 80)
    logging.info(f"CROSS VALIDATION: {model_name}")
    logging.info("-" * 80)

    kfold = KFold(
        n_splits=N_SPLITS,
        shuffle=True,
        random_state=RANDOM_STATE
    )

    fold_results = []

    X_array = X_data.values
    y_array = y_data.values

    for fold, (train_idx, val_idx) in enumerate(
        kfold.split(X_array),
        start=1
    ):

        X_fold_train = X_array[train_idx]
        X_fold_val = X_array[val_idx]

        y_fold_train = y_array[train_idx]
        y_fold_val = y_array[val_idx]

        # ----------------------------------------------------
        # Scaling
        # ----------------------------------------------------

        if scale:

            scaler = StandardScaler()

            X_fold_train = scaler.fit_transform(
                X_fold_train
            )

            X_fold_val = scaler.transform(
                X_fold_val
            )

        # ----------------------------------------------------
        # Train
        # ----------------------------------------------------

        model.fit(
            X_fold_train,
            y_fold_train
        )

        # ----------------------------------------------------
        # Predict
        # ----------------------------------------------------

        predictions = model.predict(
            X_fold_val
        )

        # ----------------------------------------------------
        # Metrics
        # ----------------------------------------------------

        metrics = calculate_metrics(
            y_fold_val,
            predictions
        )

        fold_results.append(metrics)

        logging.info(
            f"Fold {fold}: "
            f"MAE={metrics['MAE']:.4f}, "
            f"RMSE={metrics['RMSE']:.4f}, "
            f"R2={metrics['R2']:.4f}"
        )

    # --------------------------------------------------------
    # CV statistics
    # --------------------------------------------------------

    cv_df = pd.DataFrame(fold_results)

    mean_metrics = cv_df.mean()

    std_metrics = cv_df.std()

    logging.info("\nCross-validation results:")

    logging.info(
        f"MAE : {mean_metrics['MAE']:.4f} "
        f"+/- {std_metrics['MAE']:.4f}"
    )

    logging.info(
        f"MSE : {mean_metrics['MSE']:.4f} "
        f"+/- {std_metrics['MSE']:.4f}"
    )

    logging.info(
        f"RMSE: {mean_metrics['RMSE']:.4f} "
        f"+/- {std_metrics['RMSE']:.4f}"
    )

    logging.info(
        f"R2  : {mean_metrics['R2']:.4f} "
        f"+/- {std_metrics['R2']:.4f}"
    )

    return mean_metrics, std_metrics


# ============================================================
# 15. MODEL DEFINITIONS
# ============================================================

models = {

    "Linear Regression": {
        "model": LinearRegression(),
        "scale": True
    },

    "Ridge Regression": {
        "model": Ridge(
            alpha=1.0
        ),
        "scale": True
    },

    "Random Forest": {
        "model": RandomForestRegressor(
            n_estimators=300,
            max_depth=None,
            min_samples_split=2,
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),
        "scale": False
    },

    "Extra Trees": {
        "model": ExtraTreesRegressor(
            n_estimators=300,
            max_depth=None,
            min_samples_split=2,
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),
        "scale": False
    },

    "Gradient Boosting": {
        "model": GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=3,
            random_state=RANDOM_STATE
        ),
        "scale": False
    }
}


# ============================================================
# 16. STORE RESULTS
# ============================================================

all_results = []

architecture_lines = []

architecture_lines.append(
    "=" * 80
)

architecture_lines.append(
    "MODEL ARCHITECTURES"
)

architecture_lines.append(
    "=" * 80
)


# ============================================================
# 17. TRAIN SKLEARN MODELS
# ============================================================

for model_name, config in models.items():

    model = config["model"]
    use_scaling = config["scale"]

    # --------------------------------------------------------
    # Architecture information
    # --------------------------------------------------------

    architecture_lines.append(
        f"\n{model_name}"
    )

    architecture_lines.append(
        "-" * 50
    )

    architecture_lines.append(
        str(model)
    )

    # --------------------------------------------------------
    # Cross validation
    # --------------------------------------------------------

    cv_mean, cv_std = cross_validate_model(
        model,
        X_train,
        y_train,
        model_name,
        scale=use_scaling
    )

    # --------------------------------------------------------
    # Final scaling
    # --------------------------------------------------------

    final_scaler = None

    X_train_final = X_train.values
    X_test_final = X_test.values

    if use_scaling:

        final_scaler = StandardScaler()

        X_train_final = final_scaler.fit_transform(
            X_train_final
        )

        X_test_final = final_scaler.transform(
            X_test_final
        )

        scaler_path = os.path.join(
            MODEL_DIR,
            model_name.lower().replace(" ", "_")
            + "_scaler.pkl"
        )

        joblib.dump(
            final_scaler,
            scaler_path
        )

        logging.info(
            f"Scaler saved: {scaler_path}"
        )

    # --------------------------------------------------------
    # Train final model
    # --------------------------------------------------------

    logging.info(
        f"\nTraining final {model_name} model..."
    )

    model.fit(
        X_train_final,
        y_train.values
    )

    # --------------------------------------------------------
    # Test prediction
    # --------------------------------------------------------

    test_predictions = model.predict(
        X_test_final
    )

    test_metrics = calculate_metrics(
        y_test,
        test_predictions
    )

    # --------------------------------------------------------
    # Save model
    # --------------------------------------------------------

    model_filename = (
        model_name.lower()
        .replace(" ", "_")
        + ".pkl"
    )

    model_path = os.path.join(
        MODEL_DIR,
        model_filename
    )

    joblib.dump(
        model,
        model_path
    )

    logging.info(
        f"Model saved: {model_path}"
    )

    # --------------------------------------------------------
    # Test results
    # --------------------------------------------------------

    logging.info(
        f"\n{model_name} TEST RESULTS"
    )

    logging.info(
        f"MAE : {test_metrics['MAE']:.4f}"
    )

    logging.info(
        f"MSE : {test_metrics['MSE']:.4f}"
    )

    logging.info(
        f"RMSE: {test_metrics['RMSE']:.4f}"
    )

    logging.info(
        f"R2  : {test_metrics['R2']:.4f}"
    )

    # --------------------------------------------------------
    # Store results
    # --------------------------------------------------------

    all_results.append({

        "Model": model_name,

        "CV_MAE_Mean": cv_mean["MAE"],
        "CV_MAE_STD": cv_std["MAE"],

        "CV_MSE_Mean": cv_mean["MSE"],
        "CV_MSE_STD": cv_std["MSE"],

        "CV_RMSE_Mean": cv_mean["RMSE"],
        "CV_RMSE_STD": cv_std["RMSE"],

        "CV_R2_Mean": cv_mean["R2"],
        "CV_R2_STD": cv_std["R2"],

        "Test_MAE": test_metrics["MAE"],
        "Test_MSE": test_metrics["MSE"],
        "Test_RMSE": test_metrics["RMSE"],
        "Test_R2": test_metrics["R2"]
    })


# ============================================================
# 18. PYTORCH ANN
# ============================================================

logging.info("\n")
logging.info("=" * 80)
logging.info("ARTIFICIAL NEURAL NETWORK - PYTORCH")
logging.info("=" * 80)


# ============================================================
# 19. ANN ARCHITECTURE
# ============================================================

input_size = X_train.shape[1]


class BurnoutANN(nn.Module):

    def __init__(self, input_features):

        super().__init__()

        self.network = nn.Sequential(

            # Input layer
            nn.Linear(
                input_features,
                64
            ),

            nn.ReLU(),

            nn.Dropout(0.20),

            # Hidden layer
            nn.Linear(
                64,
                32
            ),

            nn.ReLU(),

            nn.Dropout(0.20),

            # Hidden layer
            nn.Linear(
                32,
                16
            ),

            nn.ReLU(),

            # Output layer
            nn.Linear(
                16,
                1
            )
        )

    def forward(self, x):

        return self.network(x)


# ============================================================
# 20. PRINT / SAVE ANN ARCHITECTURE
# ============================================================

ann_temp = BurnoutANN(
    input_size
)

logging.info("\nANN Architecture:")

logging.info(
    str(ann_temp)
)

architecture_lines.append(
    "\nArtificial Neural Network (PyTorch)"
)

architecture_lines.append(
    "-" * 50
)

architecture_lines.append(
    str(ann_temp)
)

architecture_lines.append(
    "\nInput features: "
    + str(input_size)
)

architecture_lines.append(
    "Hidden Layer 1: 64 neurons + ReLU + Dropout(0.20)"
)

architecture_lines.append(
    "Hidden Layer 2: 32 neurons + ReLU + Dropout(0.20)"
)

architecture_lines.append(
    "Hidden Layer 3: 16 neurons + ReLU"
)

architecture_lines.append(
    "Output Layer: 1 neuron"
)


# ============================================================
# 21. ANN TRAINING FUNCTION
# ============================================================

def train_ann(
    X_train_data,
    y_train_data,
    X_val_data,
    y_val_data,
    epochs=ANN_EPOCHS,
    batch_size=BATCH_SIZE,
    learning_rate=ANN_LEARNING_RATE,
    patience=ANN_PATIENCE
):

    # --------------------------------------------------------
    # Scale data
    # --------------------------------------------------------

    scaler = StandardScaler()

    X_train_scaled = scaler.fit_transform(
        X_train_data
    )

    X_val_scaled = scaler.transform(
        X_val_data
    )

    # --------------------------------------------------------
    # Convert to PyTorch tensors
    # --------------------------------------------------------

    X_train_tensor = torch.tensor(
        X_train_scaled,
        dtype=torch.float32
    )

    y_train_tensor = torch.tensor(
        y_train_data.reshape(-1, 1),
        dtype=torch.float32
    )

    X_val_tensor = torch.tensor(
        X_val_scaled,
        dtype=torch.float32
    )

    y_val_tensor = torch.tensor(
        y_val_data.reshape(-1, 1),
        dtype=torch.float32
    )

    # --------------------------------------------------------
    # DataLoader = mini-batch training
    # --------------------------------------------------------

    train_dataset = TensorDataset(
        X_train_tensor,
        y_train_tensor
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True
    )

    # --------------------------------------------------------
    # Model
    # --------------------------------------------------------

    model = BurnoutANN(
        X_train_data.shape[1]
    ).to(device)

    # --------------------------------------------------------
    # Loss and optimizer
    # --------------------------------------------------------

    criterion = nn.MSELoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=learning_rate
    )

    # --------------------------------------------------------
    # Early stopping
    # --------------------------------------------------------

    best_val_loss = float("inf")

    best_state = None

    patience_counter = 0

    history = []

    # ========================================================
    # TRAINING LOOP
    # ========================================================

    for epoch in range(epochs):

        model.train()

        training_loss = 0.0

        for batch_X, batch_y in train_loader:

            batch_X = batch_X.to(device)
            batch_y = batch_y.to(device)

            # Clear gradients
            optimizer.zero_grad()

            # Forward pass
            predictions = model(
                batch_X
            )

            # Calculate loss
            loss = criterion(
                predictions,
                batch_y
            )

            # Backpropagation
            loss.backward()

            # Update weights
            optimizer.step()

            training_loss += (
                loss.item()
                * len(batch_X)
            )

        training_loss /= len(
            train_dataset
        )

        # ----------------------------------------------------
        # Validation
        # ----------------------------------------------------

        model.eval()

        with torch.no_grad():

            val_predictions = model(
                X_val_tensor.to(device)
            )

            val_loss = criterion(
                val_predictions,
                y_val_tensor.to(device)
            ).item()

        history.append({

            "epoch": epoch + 1,

            "train_loss": training_loss,

            "validation_loss": val_loss
        })

        # ----------------------------------------------------
        # Logging
        # ----------------------------------------------------

        if (
            epoch == 0
            or (epoch + 1) % 10 == 0
        ):

            logging.info(
                f"Epoch {epoch + 1:03d}/{epochs} | "
                f"Train Loss: {training_loss:.6f} | "
                f"Validation Loss: {val_loss:.6f}"
            )

        # ----------------------------------------------------
        # Best model
        # ----------------------------------------------------

        if val_loss < best_val_loss:

            best_val_loss = val_loss

            best_state = {
                key: value.detach().cpu().clone()
                for key, value
                in model.state_dict().items()
            }

            patience_counter = 0

        else:

            patience_counter += 1

        # ----------------------------------------------------
        # Early stopping
        # ----------------------------------------------------

        if patience_counter >= patience:

            logging.info(
                f"Early stopping at epoch "
                f"{epoch + 1}"
            )

            break

    # Restore best model
    model.load_state_dict(
        best_state
    )

    return model, scaler, history


# ============================================================
# 22. ANN CROSS VALIDATION
# ============================================================

logging.info("\n")
logging.info("-" * 80)
logging.info("ANN 5-FOLD CROSS VALIDATION")
logging.info("-" * 80)


kf = KFold(
    n_splits=N_SPLITS,
    shuffle=True,
    random_state=RANDOM_STATE
)

ann_cv_results = []

X_train_array = X_train.values
y_train_array = y_train.values


for fold, (train_idx, val_idx) in enumerate(
    kf.split(X_train_array),
    start=1
):

    logging.info("\n" + "-" * 60)

    logging.info(
        f"ANN Fold {fold}/{N_SPLITS}"
    )

    logging.info("-" * 60)

    fold_X_train = X_train_array[
        train_idx
    ]

    fold_X_val = X_train_array[
        val_idx
    ]

    fold_y_train = y_train_array[
        train_idx
    ]

    fold_y_val = y_train_array[
        val_idx
    ]

    # Train ANN
    fold_model, fold_scaler, fold_history = train_ann(

        fold_X_train,

        fold_y_train,

        fold_X_val,

        fold_y_val
    )

    # --------------------------------------------------------
    # Validation prediction
    # --------------------------------------------------------

    fold_X_val_scaled = (
        fold_scaler.transform(
            fold_X_val
        )
    )

    fold_X_val_tensor = torch.tensor(
        fold_X_val_scaled,
        dtype=torch.float32
    ).to(device)

    fold_model.eval()

    with torch.no_grad():

        fold_predictions = (
            fold_model(
                fold_X_val_tensor
            )
            .cpu()
            .numpy()
            .flatten()
        )

    # --------------------------------------------------------
    # Metrics
    # --------------------------------------------------------

    fold_metrics = calculate_metrics(
        fold_y_val,
        fold_predictions
    )

    ann_cv_results.append(
        fold_metrics
    )

    logging.info(
        f"Fold {fold} Results:"
    )

    logging.info(
        f"MAE : {fold_metrics['MAE']:.4f}"
    )

    logging.info(
        f"MSE : {fold_metrics['MSE']:.4f}"
    )

    logging.info(
        f"RMSE: {fold_metrics['RMSE']:.4f}"
    )

    logging.info(
        f"R2  : {fold_metrics['R2']:.4f}"
    )


# ============================================================
# 23. ANN CV STATISTICS
# ============================================================

ann_cv_df = pd.DataFrame(
    ann_cv_results
)

ann_cv_mean = ann_cv_df.mean()

ann_cv_std = ann_cv_df.std()


logging.info("\nANN Cross Validation Summary:")

logging.info(
    f"MAE : {ann_cv_mean['MAE']:.4f} "
    f"+/- {ann_cv_std['MAE']:.4f}"
)

logging.info(
    f"MSE : {ann_cv_mean['MSE']:.4f} "
    f"+/- {ann_cv_std['MSE']:.4f}"
)

logging.info(
    f"RMSE: {ann_cv_mean['RMSE']:.4f} "
    f"+/- {ann_cv_std['RMSE']:.4f}"
)

logging.info(
    f"R2  : {ann_cv_mean['R2']:.4f} "
    f"+/- {ann_cv_std['R2']:.4f}"
)


# ============================================================
# 24. TRAIN FINAL ANN
# ============================================================

logging.info("\n")
logging.info("=" * 80)
logging.info("TRAINING FINAL ANN")
logging.info("=" * 80)


final_ann, ann_scaler, ann_history = train_ann(

    X_train.values,

    y_train.values,

    X_test.values,

    y_test.values
)


# ============================================================
# 25. SAVE ANN SCALER
# ============================================================

ann_scaler_path = os.path.join(
    MODEL_DIR,
    "ann_scaler.pkl"
)

joblib.dump(
    ann_scaler,
    ann_scaler_path
)

logging.info(
    f"ANN scaler saved: {ann_scaler_path}"
)


# ============================================================
# 26. SAVE ANN MODEL
# ============================================================

ann_model_path = os.path.join(
    MODEL_DIR,
    "ann_model.pth"
)

torch.save(
    {
        "model_state_dict":
            final_ann.state_dict(),

        "input_size":
            input_size,

        "architecture":
            str(final_ann),

        "batch_size":
            BATCH_SIZE,

        "learning_rate":
            ANN_LEARNING_RATE,

        "epochs":
            ANN_EPOCHS
    },
    ann_model_path
)


logging.info(
    f"ANN model saved: {ann_model_path}"
)


# ============================================================
# 27. SAVE ANN TRAINING HISTORY
# ============================================================

ann_history_df = pd.DataFrame(
    ann_history
)

ann_history_df.to_csv(
    ANN_HISTORY_FILE,
    index=False
)

logging.info(
    f"ANN training history saved: "
    f"{ANN_HISTORY_FILE}"
)


# ============================================================
# 28. ANN TEST EVALUATION
# ============================================================

X_test_scaled = ann_scaler.transform(
    X_test.values
)

X_test_tensor = torch.tensor(
    X_test_scaled,
    dtype=torch.float32
).to(device)


final_ann.eval()

with torch.no_grad():

    ann_test_predictions = (
        final_ann(
            X_test_tensor
        )
        .cpu()
        .numpy()
        .flatten()
    )


ann_test_metrics = calculate_metrics(
    y_test.values,
    ann_test_predictions
)


logging.info("\n")
logging.info("=" * 80)
logging.info("ANN TEST RESULTS")
logging.info("=" * 80)

logging.info(
    f"MAE : {ann_test_metrics['MAE']:.4f}"
)

logging.info(
    f"MSE : {ann_test_metrics['MSE']:.4f}"
)

logging.info(
    f"RMSE: {ann_test_metrics['RMSE']:.4f}"
)

logging.info(
    f"R2  : {ann_test_metrics['R2']:.4f}"
)


# ============================================================
# 29. ADD ANN TO RESULTS
# ============================================================

all_results.append({

    "Model": "PyTorch ANN",

    "CV_MAE_Mean": ann_cv_mean["MAE"],
    "CV_MAE_STD": ann_cv_std["MAE"],

    "CV_MSE_Mean": ann_cv_mean["MSE"],
    "CV_MSE_STD": ann_cv_std["MSE"],

    "CV_RMSE_Mean": ann_cv_mean["RMSE"],
    "CV_RMSE_STD": ann_cv_std["RMSE"],

    "CV_R2_Mean": ann_cv_mean["R2"],
    "CV_R2_STD": ann_cv_std["R2"],

    "Test_MAE": ann_test_metrics["MAE"],
    "Test_MSE": ann_test_metrics["MSE"],
    "Test_RMSE": ann_test_metrics["RMSE"],
    "Test_R2": ann_test_metrics["R2"]
})


# ============================================================
# 30. CREATE MODEL COMPARISON TABLE
# ============================================================

results_df = pd.DataFrame(
    all_results
)


# Sort according to Test R2
results_df = results_df.sort_values(
    by="Test_R2",
    ascending=False
).reset_index(drop=True)


# ============================================================
# 31. SAVE RESULTS
# ============================================================

results_df.to_csv(
    RESULTS_FILE,
    index=False
)


# ============================================================
# 32. PRINT FINAL COMPARISON
# ============================================================

logging.info("\n")
logging.info("=" * 100)
logging.info("FINAL MODEL COMPARISON")
logging.info("=" * 100)

logging.info("\n")

logging.info(
    results_df[
        [
            "Model",
            "CV_RMSE_Mean",
            "CV_RMSE_STD",
            "CV_R2_Mean",
            "CV_R2_STD",
            "Test_RMSE",
            "Test_R2",
            "Test_MAE"
        ]
    ].to_string(index=False)
)


# ============================================================
# 33. BEST MODEL
# ============================================================

best_model = results_df.iloc[0]


logging.info("\n")
logging.info("=" * 80)
logging.info("BEST MODEL")
logging.info("=" * 80)

logging.info(
    f"Model: {best_model['Model']}"
)

logging.info(
    f"Test R2: {best_model['Test_R2']:.4f}"
)

logging.info(
    f"Test RMSE: {best_model['Test_RMSE']:.4f}"
)

logging.info(
    f"Test MAE: {best_model['Test_MAE']:.4f}"
)


# ============================================================
# 34. SAVE MODEL ARCHITECTURES
# ============================================================

with open(
    ARCHITECTURE_FILE,
    "w",
    encoding="utf-8"
) as file:

    file.write(
        "\n".join(
            architecture_lines
        )
    )


logging.info(
    f"\nModel architectures saved: "
    f"{ARCHITECTURE_FILE}"
)


# ============================================================
# 35. SAVE FEATURE INFORMATION
# ============================================================

feature_information = {

    "target": TARGET,

    "features": X.columns.tolist(),

    "number_of_features":
        len(X.columns),

    "train_samples":
        len(X_train),

    "test_samples":
        len(X_test),

    "random_state":
        RANDOM_STATE,

    "test_size":
        TEST_SIZE,

    "cross_validation_folds":
        N_SPLITS
}


with open(
    os.path.join(
        MODEL_DIR,
        "model_metadata.json"
    ),
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        feature_information,
        file,
        indent=4
    )


# ============================================================
# 36. FINISHED
# ============================================================

logging.info("\n")
logging.info("=" * 80)
logging.info("TRAINING COMPLETED SUCCESSFULLY")
logging.info("=" * 80)

logging.info(
    f"Dataset: {DATASET_PATH}"
)

logging.info(
    f"Target: {TARGET}"
)

logging.info(
    f"Models saved in: {MODEL_DIR}/"
)

logging.info(
    f"Comparison saved to: {RESULTS_FILE}"
)

logging.info(
    f"Training log saved to: {LOG_FILE}"
)

logging.info(
    f"Architectures saved to: {ARCHITECTURE_FILE}"
)

logging.info(
    f"ANN history saved to: {ANN_HISTORY_FILE}"
)