from fastapi import APIRouter, Depends, HTTPException

from database import get_connection
from services.dependencies import require_role

router = APIRouter(prefix="/api/emergencies", tags=["Emergencies"])


def _num(value):
    return float(value) if value is not None else None


@router.get("/{emergency_id}/tracking")
def track_emergency(emergency_id: int, user=Depends(require_role("citizen"))):
    """
    Status of ONE emergency plus its ambulance and live position.
    A citizen can only see their own emergencies (citizen_id comes from the token).
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT TOP 1
                      e.emergency_id, e.emergency_type, e.severity, e.status,
                      e.latitude, e.longitude, e.address, e.created_at,
                      d.dispatch_id, d.status AS dispatch_status,
                      d.route_distance_km, d.eta_minutes, d.assigned_at,
                      a.plate_number, a.current_lat, a.current_lng,
                      u.first_name AS driver_name
               FROM emergencies e
               LEFT JOIN dispatches d ON d.emergency_id = e.emergency_id
                                     AND d.status <> 'cancelled'
               LEFT JOIN ambulances a ON a.ambulance_id = d.ambulance_id
               LEFT JOIN drivers dr ON dr.driver_id = a.driver_id
               LEFT JOIN users u ON u.user_id = dr.user_id
               WHERE e.emergency_id = ? AND e.citizen_id = ?
               ORDER BY d.assigned_at DESC""",
            emergency_id, user["user_id"],
        )
        r = cursor.fetchone()
    finally:
        conn.close()

    if not r:
        raise HTTPException(status_code=404, detail="Emergency not found")

    dispatch = None
    if r.dispatch_id is not None:
        dispatch = {
            "dispatch_id": r.dispatch_id,
            "status": r.dispatch_status,
            "distance_km": _num(r.route_distance_km),
            "eta_minutes": r.eta_minutes,
            "assigned_at": str(r.assigned_at),
            "plate_number": r.plate_number,
            "driver_name": r.driver_name,
            "ambulance_lat": _num(r.current_lat),
            "ambulance_lng": _num(r.current_lng),
        }

    return {
        "emergency_id": r.emergency_id,
        "emergency_type": r.emergency_type,
        "severity": r.severity,
        "status": r.status,
        "latitude": float(r.latitude),
        "longitude": float(r.longitude),
        "address": r.address,
        "created_at": str(r.created_at),
        "dispatch": dispatch,
    }