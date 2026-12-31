"""Step 2: clean the data and add new columns (pandas + NumPy).

Run from backend/:  python -m analytics.clean
"""
import numpy as np
import pandas as pd

from analytics.config import DATA_DIR, LATE_MINUTES, RUSH_HOURS


def clean_data():
    df = pd.read_csv(DATA_DIR / "raw.csv")

    # Look at the data first
    print(df.head())
    df.info()
    print("Missing values:")
    print(df.isna().sum())
    print("Duplicate rows:", df.duplicated().sum())

    # Fix the problems
    df = df.drop_duplicates()
    df["emergency_type"] = df["emergency_type"].str.strip().str.capitalize()
    df["distance_km"] = df["distance_km"].fillna(df["distance_km"].median())
    df = df[df["response_minutes"] > 0].copy()     # negative time is impossible
    df["created_at"] = pd.to_datetime(df["created_at"])

    # New columns (feature engineering)
    df["hour"] = df["created_at"].dt.hour
    df["is_sunday"] = np.where(df["created_at"].dt.dayofweek == 6, 1, 0)
    df["is_rush"] = np.where(df["hour"].isin(RUSH_HOURS), 1, 0)
    df["is_late"] = np.where(df["response_minutes"] > LATE_MINUTES, 1, 0)

    df.to_csv(DATA_DIR / "clean.csv", index=False)
    print(df.describe())
    print("Saved clean.csv with shape", df.shape)


if __name__ == "__main__":
    clean_data()
