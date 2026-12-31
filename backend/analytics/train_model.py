"""Step 4: machine learning with scikit-learn.

Model 1 (regression): how many minutes will the response take?
Model 2 (classification): will the response be late (yes or no)?
Run from backend/:  python -m analytics.train_model
"""
import matplotlib
matplotlib.use("Agg")

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, mean_absolute_error,
                             precision_score, r2_score, recall_score)
from sklearn.model_selection import train_test_split

from analytics.config import CHART_DIR, DATA_DIR, FEATURES, MODEL_DIR


def train():
    df = pd.read_csv(DATA_DIR / "clean.csv")
    X = df[FEATURES]

    # 80% of rows to learn from, 20% to test on
    X_train, X_test, time_train, time_test, late_train, late_test = train_test_split(
        X, df["response_minutes"], df["is_late"], test_size=0.2, random_state=42)

    # ----- Model 1: Linear Regression -----
    time_model = LinearRegression()
    time_model.fit(X_train, time_train)
    predicted = time_model.predict(X_test)
    average_guess = np.full(len(time_test), time_train.mean())

    print("Regression")
    print("  Error of our model (MAE):", round(mean_absolute_error(time_test, predicted), 2))
    print("  Error if we always guess the average:",
          round(mean_absolute_error(time_test, average_guess), 2))
    print("  R2 score:", round(r2_score(time_test, predicted), 2))

    # ----- Model 2: Logistic Regression -----
    late_model = LogisticRegression(max_iter=1000)
    late_model.fit(X_train, late_train)
    guess = late_model.predict(X_test)

    print("Classification")
    print("  Accuracy:", round(accuracy_score(late_test, guess), 2))
    print("  Accuracy if we always guess the common answer:",
          round(max(late_test.mean(), 1 - late_test.mean()), 2))
    print("  Precision:", round(precision_score(late_test, guess), 2))
    print("  Recall:", round(recall_score(late_test, guess), 2))

    # Confusion matrix picture
    matrix = confusion_matrix(late_test, guess)
    CHART_DIR.mkdir(exist_ok=True)
    plt.figure(figsize=(5, 4))
    sns.heatmap(matrix, annot=True, fmt="d", cmap="Blues",
                xticklabels=["On time", "Late"], yticklabels=["On time", "Late"])
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.title("Confusion matrix")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "confusion_matrix.png", dpi=120)
    plt.close()

    # Save the models so the API can use them
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(time_model, MODEL_DIR / "time_model.joblib")
    joblib.dump(late_model, MODEL_DIR / "late_model.joblib")
    print("Models saved")


if __name__ == "__main__":
    train()
