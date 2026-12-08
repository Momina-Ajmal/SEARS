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