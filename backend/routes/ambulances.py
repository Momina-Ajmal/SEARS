from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from services.dependencies import require_role

router = APIRouter(prefix="/api/ambulances", tags=["Ambulances"])

def _to_float(value):
    # DECIMAL columns come back as Decimal objects, JSON needs plain numbers
    return float(value) if value is not None else None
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

@router.get("/")
def list_ambulances(user=Depends(require_role("admin", "dispatcher"))):
    """List all ambulances with their status, driver and last known location."""
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # LEFT JOIN so ambulances without a driver are still listed
        cursor.execute(
            """
            SELECT a.ambulance_id, a.plate_number, a.model, a.status,
                   a.driver_id, u.first_name, u.last_name,
                   a.current_lat, a.current_lng, a.updated_at
            FROM dbo.ambulances a
            LEFT JOIN dbo.drivers d ON d.driver_id = a.driver_id
            LEFT JOIN dbo.users u ON u.user_id = d.user_id
            ORDER BY a.ambulance_id
            """
        )

        ambulances = []
        for row in cursor.fetchall():
            driver_name = None
            if row.driver_id is not None:
                driver_name = f"{row.first_name} {row.last_name}"

            ambulances.append({
                "ambulance_id": row.ambulance_id,
                "plate_number": row.plate_number,
                "model": row.model,
                "status": row.status,
                "driver_id": row.driver_id,
                "driver_name": driver_name,
                "current_lat": _to_float(row.current_lat),
                "current_lng": _to_float(row.current_lng),
                "updated_at": row.updated_at,
            })

        return ambulances
    finally:
        conn.close()

class AssignDriver(BaseModel):
    driver_id: int = Field(gt=0)


@router.patch("/{ambulance_id}/assign-driver")
def assign_driver(
    ambulance_id: int,
    data: AssignDriver,
    user=Depends(require_role("admin")),
):
    """Admin links a driver profile to an ambulance."""
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT ambulance_id FROM dbo.ambulances WHERE ambulance_id = ?",
            ambulance_id,
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Ambulance not found")

        cursor.execute(
            "SELECT driver_id FROM dbo.drivers WHERE driver_id = ?",
            data.driver_id,
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Driver not found")

        # One driver can only be linked to one ambulance at a time
        cursor.execute(
            "SELECT ambulance_id FROM dbo.ambulances "
            "WHERE driver_id = ? AND ambulance_id <> ?",
            data.driver_id,
            ambulance_id,
        )
        if cursor.fetchone():
            raise HTTPException(
                status_code=409,
                detail="This driver is already assigned to another ambulance",
            )

        cursor.execute(
            "UPDATE dbo.ambulances SET driver_id = ? WHERE ambulance_id = ?",
            data.driver_id,
            ambulance_id,
        )
        conn.commit()

        return {
            "message": "Driver assigned",
            "ambulance_id": ambulance_id,
            "driver_id": data.driver_id,
        }
    finally:
        conn.close()

class StatusUpdate(BaseModel):
    status: Literal["available", "busy", "offline"]


@router.patch("/{ambulance_id}/status")
def update_status(
    ambulance_id: int,
    data: StatusUpdate,
    user=Depends(require_role("admin", "driver")),
):
    """Change an ambulance's status. Drivers can only change their own ambulance."""
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT driver_id FROM dbo.ambulances WHERE ambulance_id = ?",
            ambulance_id,
        )
        ambulance = cursor.fetchone()
        if not ambulance:
            raise HTTPException(status_code=404, detail="Ambulance not found")

        if user["role"] == "driver":
            # Use the id from the token, never anything sent by the browser
            cursor.execute(
                "SELECT driver_id FROM dbo.drivers WHERE user_id = ?",
                user["user_id"],
            )
            driver = cursor.fetchone()
            if not driver or driver.driver_id != ambulance.driver_id:
                raise HTTPException(
                    status_code=403,
                    detail="You can only change the status of your own ambulance",
                )

        cursor.execute(
            "UPDATE dbo.ambulances SET status = ? WHERE ambulance_id = ?",
            data.status,
            ambulance_id,
        )
        conn.commit()

        return {
            "message": "Status updated",
            "ambulance_id": ambulance_id,
            "status": data.status,
        }
    finally:
        conn.close()

