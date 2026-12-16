from pathlib import Path
import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score

import joblib


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "Data" / "student_habits_performance.csv"
MODEL_PATH = PROJECT_ROOT / "best_model.pkl"

FEATURES = [
    "attendance_percentage",
    "study_hours_per_day",
    "sleep_hours",
    "part_time_job",
]
TARGET = "exam_score"
PART_TIME_JOB_MAP = {"No": 0, "Yes": 1}


def load_and_prepare_data(csv_path=DATA_PATH):
    """Load dataset, handle missing feature/target values, and encode inputs."""
    df = pd.read_csv(csv_path)

    required_columns = FEATURES + [TARGET]
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in dataset: {missing_cols}")

    clean_df = df[required_columns].dropna(subset=required_columns).copy()
    clean_df = clean_df[
        clean_df["part_time_job"].isin(PART_TIME_JOB_MAP.keys())
    ].copy()
    clean_df["part_time_job"] = clean_df["part_time_job"].map(PART_TIME_JOB_MAP)

    for col in ["attendance_percentage", "study_hours_per_day", "sleep_hours", TARGET]:
        clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce")

    clean_df = clean_df.dropna(subset=required_columns).copy()

    X = clean_df[FEATURES]
    y = clean_df[TARGET]
    return X, y


def train_and_evaluate(csv_path=DATA_PATH, save_model=False, model_path=MODEL_PATH):
    """Train candidate 4-feature models, evaluate on test split, and optionally save."""
    X, y = load_and_prepare_data(csv_path=csv_path)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
    )

    models = {
        "LinearRegression": {
            "model": LinearRegression(),
            "params": {},
        },
        "DecisionTree": {
            "model": DecisionTreeRegressor(random_state=42),
            "params": {
                "max_depth": [3, 5, 10],
                "min_samples_split": [2, 5],
            },
        },
        "RandomForest": {
            "model": RandomForestRegressor(random_state=42),
            "params": {
                "n_estimators": [100, 200],
                "max_depth": [5, 10],
            },
        },
    }

    best_model = None
    best_rmse = float("inf")
    metrics = {}

    for name, config in models.items():
        grid = GridSearchCV(
            config["model"],
            config["params"],
            cv=5,
            scoring="neg_mean_squared_error",
        )
        grid.fit(X_train, y_train)
        y_pred = grid.predict(X_test)

        rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
        r2 = float(r2_score(y_test, y_pred))
        metrics[name] = {"rmse": rmse, "r2": r2}
        print(f"{name} → RMSE: {rmse:.4f}, R²: {r2:.4f}")

        if rmse < best_rmse:
            best_rmse = rmse
            best_model = grid.best_estimator_

    if save_model and best_model is not None:
        joblib.dump(best_model, model_path)
        print(f"\nBest model saved successfully to {model_path}!")
        print("Model features:", FEATURES)

    return best_model, metrics


if __name__ == "__main__":
    train_and_evaluate(save_model=False)