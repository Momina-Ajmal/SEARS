from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from services.dependencies import require_role

router = APIRouter(prefix="/api/ambulances", tags=["Ambulances"])


class AmbulanceCreate(BaseModel):
    plate_number: str = Field(min_length=3, max_length=20)
    model: Optional[str] = Field(default=None, max_length=50)


@router.post("/", status_code=201)
def create_ambulance(data: AmbulanceCreate, user=Depends(require_role("admin"))):
    """Admin adds a new ambulance to the fleet."""
    # Store plates in one format so "lea-123" and "LEA-123" are the same plate
    plate = data.plate_number.strip().upper()
    if len(plate) < 3:
        raise HTTPException(status_code=400, detail="Plate number must have at least 3 characters")

    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT ambulance_id FROM dbo.ambulances WHERE plate_number = ?",
            plate,
        )
        if cursor.fetchone():
            raise HTTPException(
                status_code=409,
                detail="An ambulance with this plate number already exists",
            )

        # OUTPUT INSERTED gives us the new id without a second query
        cursor.execute(
            "INSERT INTO dbo.ambulances (plate_number, model) "
            "OUTPUT INSERTED.ambulance_id VALUES (?, ?)",
            plate,
            data.model,
        )
        new_id = cursor.fetchone()[0]
        conn.commit()

        return {"message": "Ambulance added", "ambulance_id": new_id}
    finally:
        conn.close()