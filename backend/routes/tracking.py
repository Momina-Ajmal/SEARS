# Live tracking for ambulances.
# Drivers send their position; admins and dispatchers read it.

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from services.dependencies import require_role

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

