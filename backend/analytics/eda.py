"""Step 3: exploratory data analysis with matplotlib and seaborn.

Run from backend/:  python -m analytics.eda
"""
import matplotlib
matplotlib.use("Agg")   # save pictures to files, do not open windows

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from analytics.config import CHART_DIR, DATA_DIR


def save(name):
    plt.tight_layout()
    plt.savefig(CHART_DIR / f"{name}.png", dpi=120)
    plt.close()


def make_charts():
    df = pd.read_csv(DATA_DIR / "clean.csv")
    CHART_DIR.mkdir(exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. Bar chart (pattern): which emergency is most common?
    counts = df["emergency_type"].value_counts()
    plt.figure(figsize=(9, 5))
    sns.barplot(x=counts.values, y=counts.index)
    plt.title("Emergencies by type (synthetic data)")
    plt.xlabel("Number of emergencies")
    plt.ylabel("")
    save("by_type")
    print("Most common type:", counts.idxmax(), "-", counts.max())

    # 2. Line chart (trend): which hour is busiest?
    per_hour = df.groupby("hour").size()
    plt.figure(figsize=(9, 4))
    plt.plot(per_hour.index, per_hour.values, marker="o")
    plt.title("Emergencies by hour (synthetic data)")
    plt.xlabel("Hour of day")
    plt.ylabel("Number of emergencies")
    save("by_hour")
    print("Busiest hour:", per_hour.idxmax())

    # 3. Scatter plot (correlation): does distance change response time?
    plt.figure(figsize=(8, 5))
    sns.scatterplot(data=df, x="distance_km", y="response_minutes",
                    hue="is_rush", alpha=0.5)
    plt.title("Distance vs response time")
    save("distance_vs_time")
    r = df["distance_km"].corr(df["response_minutes"])
    print("Correlation of distance and time:", round(r, 2))

    # 4. Histogram (distribution): how long do responses usually take?
    plt.figure(figsize=(8, 4))
    sns.histplot(df["response_minutes"], bins=30, kde=True)
    plt.title("Response time distribution")
    save("response_time")
    print("Mean:", round(df["response_minutes"].mean(), 1),
          "Median:", round(df["response_minutes"].median(), 1))

    # 5. Heatmap: correlation between all number columns
    numbers = df[["severity", "distance_km", "hour", "is_rush", "response_minutes"]]
    plt.figure(figsize=(7, 5))
    sns.heatmap(numbers.corr(), annot=True, fmt=".2f", cmap="coolwarm",
                vmin=-1, vmax=1)
    plt.title("Correlation heatmap")
    save("correlation")


if __name__ == "__main__":
    make_charts()
