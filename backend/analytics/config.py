"""Settings shared by all the analytics files."""
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"        # CSV files
CHART_DIR = BASE_DIR / "charts"     # PNG pictures
MODEL_DIR = BASE_DIR / "models"     # trained models

RUSH_HOURS = [8, 9, 10, 17, 18, 19, 20]
LATE_MINUTES = 15   # our own project rule: slower than this counts as "late"

# The columns the models learn from
FEATURES = ["distance_km", "severity", "hour", "is_rush", "is_sunday"]
