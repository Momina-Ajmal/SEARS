"""Data science endpoints: live summary, charts and prediction."""
from typing import Literal

import joblib
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from analytics.config import CHART_DIR, FEATURES, MODEL_DIR, RUSH_HOURS
from database import get_connection
from services.dependencies import require_role

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

staff_only = require_role("dispatcher", "admin")

ChartName = Literal["by_type", "by_hour", "distance_vs_time",
                    "response_time", "correlation", "confusion_matrix"]


class PredictRequest(BaseModel):
    distance_km: float = Field(gt=0, le=100)
    severity: int = Field(ge=1, le=5)
    hour: int = Field(ge=0, le=23)
    is_sunday: bool = False


def read_table(sql):
    """Run a SELECT and give the result back as a pandas DataFrame."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [column[0] for column in cursor.description]
        rows = [list(row) for row in cursor.fetchall()]
    finally:
        conn.close()
    return pd.DataFrame(rows, columns=columns)


@router.get("/summary")
def summary(user=Depends(staff_only)):
    """Statistics from the REAL database."""
    emergencies = read_table(
        "SELECT emergency_type, severity, created_at FROM emergencies")
    dispatches = read_table(
        "SELECT assigned_at, arrived_at FROM dispatches WHERE arrived_at IS NOT NULL")

    result = {
        "total_emergencies": len(emergencies),
        "by_type": {},
        "by_severity": {},
        "peak_hour": None,
        "average_response_minutes": None,
    }

    if len(emergencies) > 0:
        created = pd.to_datetime(emergencies["created_at"])
        result["by_type"] = emergencies["emergency_type"].value_counts().to_dict()
        result["by_severity"] = emergencies["severity"].value_counts().sort_index().to_dict()
        result["peak_hour"] = int(created.dt.hour.mode()[0])

    if len(dispatches) > 0:
        assigned = pd.to_datetime(dispatches["assigned_at"])
        arrived = pd.to_datetime(dispatches["arrived_at"])
        seconds = (arrived - assigned).dt.total_seconds()
        result["average_response_minutes"] = round(float(seconds.mean() / 60), 1)

    return result


@router.get("/charts/{name}")
def chart(name: ChartName, user=Depends(staff_only)):
    path = CHART_DIR / f"{name}.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Run eda.py and train_model.py first")
    return FileResponse(path, media_type="image/png")


@router.post("/predict")
def predict(data: PredictRequest, user=Depends(staff_only)):
    time_file = MODEL_DIR / "time_model.joblib"
    late_file = MODEL_DIR / "late_model.joblib"
    if not time_file.exists() or not late_file.exists():
        raise HTTPException(status_code=409, detail="Run train_model.py first")

    row = pd.DataFrame([{
        "distance_km": data.distance_km,
        "severity": data.severity,
        "hour": data.hour,
        "is_rush": int(data.hour in RUSH_HOURS),
        "is_sunday": int(data.is_sunday),
    }])[FEATURES]

    minutes = joblib.load(time_file).predict(row)[0]
    late_chance = joblib.load(late_file).predict_proba(row)[0][1]

    return {
        "predicted_minutes": round(float(max(minutes, 1)), 1),
        "chance_of_being_late": round(float(late_chance), 2),
        "note": "Model trained on synthetic data",
    }
