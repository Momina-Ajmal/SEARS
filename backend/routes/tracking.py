# Live tracking for ambulances.
# Drivers send their position; admins and dispatchers read it.

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from services.dependencies import require_role

class LocationUpdate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

# Every endpoint in this file starts with /api/tracking
router = APIRouter(prefix="/api/tracking", tags=["Tracking"])

def find_ambulance_of_driver(cursor, user_id):
    """Return the ambulance linked to this driver account, or None if there is no link."""
    cursor.execute(
        """
        SELECT TOP (1) a.ambulance_id, a.status
        FROM dbo.ambulances AS a
        INNER JOIN dbo.drivers AS d ON d.driver_id = a.driver_id
        WHERE d.user_id = ?
        ORDER BY a.ambulance_id
        """,
        (user_id,),
    )
    return cursor.fetchone()

@router.post("/location")
def update_location(data: LocationUpdate, current_user=Depends(require_role("driver"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # The ambulance comes from the logged-in driver, never from the request body
        ambulance = find_ambulance_of_driver(cursor, current_user["user_id"])
        if ambulance is None:
            raise HTTPException(
                status_code=404,
                detail="No ambulance is assigned to your account",
            )

        # An offline ambulance should not appear on the dispatcher's map
        if ambulance.status == "offline":
            raise HTTPException(
                status_code=409,
                detail="Your ambulance is offline. Set it to available first",
            )

        # The columns are DECIMAL(9,6), so keep six decimal places
        latitude = round(data.latitude, 6)
        longitude = round(data.longitude, 6)

        # 1) Save the latest position on the ambulance itself
        cursor.execute(
            "UPDATE dbo.ambulances "
            "SET current_lat = ?, current_lng = ?, updated_at = SYSDATETIME() "
            "WHERE ambulance_id = ?",
            (latitude, longitude, ambulance.ambulance_id),
        )

        # 2) Keep a copy in the history table
        cursor.execute(
            "INSERT INTO dbo.location_history (ambulance_id, latitude, longitude) "
            "VALUES (?, ?, ?)",
            (ambulance.ambulance_id, latitude, longitude),
        )

        # One commit for both statements: either both are saved or neither
        conn.commit()

        return {
            "message": "Location saved",
            "ambulance_id": ambulance.ambulance_id,
            "latitude": latitude,
            "longitude": longitude,
        }
    finally:
        conn.close()

@router.get("/active")
def list_active_ambulances(current_user=Depends(require_role("admin", "dispatcher"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # Active = available or busy, and we already know where it is.
        # LEFT JOIN keeps ambulances that have no driver linked yet.
        cursor.execute(
            """
            SELECT a.ambulance_id, a.plate_number, a.model, a.status,
                   a.current_lat, a.current_lng, a.updated_at,
                   u.first_name, u.last_name
            FROM dbo.ambulances AS a
            LEFT JOIN dbo.drivers AS d ON d.driver_id = a.driver_id
            LEFT JOIN dbo.users AS u ON u.user_id = d.user_id
            WHERE a.status IN ('available', 'busy')
              AND a.current_lat IS NOT NULL
              AND a.current_lng IS NOT NULL
            ORDER BY a.ambulance_id
            """
        )

        active_list = []
        for row in cursor.fetchall():
            if row.first_name is None:
                driver_name = None
            else:
                driver_name = f"{row.first_name} {row.last_name}"

            active_list.append({
                "ambulance_id": row.ambulance_id,
                "plate_number": row.plate_number,
                "model": row.model,
                "status": row.status,
                "driver_name": driver_name,
                "latitude": float(row.current_lat),
                "longitude": float(row.current_lng),
                "last_update": row.updated_at.isoformat(),
            })

        return active_list
    finally:
        conn.close()