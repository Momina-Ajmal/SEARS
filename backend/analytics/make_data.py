"""Step 1: create a SYNTHETIC emergency dataset using NumPy and pandas.

SEARS has no real history yet, so we generate one. Say this in the report.
Run from backend/:  python -m analytics.make_data
"""
import numpy as np
import pandas as pd

from analytics.config import DATA_DIR
from services.traffic import traffic_factor

ROWS = 2000

TYPES = ["Heart attack", "Breathing problem", "Road accident", "Serious injury",
         "Stroke", "Burns", "Other medical emergency"]

# How busy each hour is, from hour 0 to hour 23
HOUR_WEIGHTS = [2, 1, 1, 1, 1, 2, 3, 5, 8, 7, 6, 6,
                7, 7, 5, 5, 6, 9, 10, 9, 7, 5, 4, 3]


def make_data():
    rng = np.random.default_rng(42)   # 42 = same "random" data on every run

    # Random date and time for each emergency
    hour_chance = np.array(HOUR_WEIGHTS) / np.sum(HOUR_WEIGHTS)
    days = rng.integers(0, 180, ROWS)
    hours = rng.choice(24, ROWS, p=hour_chance)
    minutes = rng.integers(0, 60, ROWS)
    created_at = (pd.Timestamp("2026-06-01")
                  + pd.to_timedelta(days, unit="D")
                  + pd.to_timedelta(hours, unit="h")
                  + pd.to_timedelta(minutes, unit="m"))

    distance_km = rng.uniform(0.5, 12, ROWS).round(2)

    # response time = driving time (with traffic) + crew delay
    factor = np.array([traffic_factor(t) for t in created_at])
    driving = distance_km / 40 * 60 * factor
    delay = rng.normal(3, 1.5, ROWS)
    response_minutes = np.clip(driving + delay, 1, None).round(1)

    df = pd.DataFrame({
        "emergency_type": rng.choice(TYPES, ROWS),
        "severity": rng.integers(1, 6, ROWS),
        "created_at": created_at,
        "distance_km": distance_km,
        "response_minutes": response_minutes,
    })

    # Add mistakes on purpose, so the cleaning step has real work to do
    df.loc[rng.choice(ROWS, 60, replace=False), "distance_km"] = np.nan
    df.loc[rng.choice(ROWS, 15, replace=False), "response_minutes"] = -5
    df.loc[rng.choice(ROWS, 40, replace=False), "emergency_type"] = "  road ACCIDENT "
    df = pd.concat([df, df.head(25)], ignore_index=True)   # copied rows

    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(DATA_DIR / "raw.csv", index=False)
    print("Saved raw.csv with shape", df.shape)


if __name__ == "__main__":
    make_data()
