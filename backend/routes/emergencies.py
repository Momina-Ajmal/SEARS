from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from algorithms.priority_queue import EmergencyPriorityQueue
from database import get_connection
from services.dependencies import require_role
from services.distance import get_route_details

router = APIRouter(prefix="/api/emergencies", tags=["Emergencies"])


class EmergencyCreate(BaseModel):
    emergency_type: str = Field(min_length=2, max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)
    severity: int = Field(ge=1, le=5)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    address: Optional[str] = Field(default=None, max_length=255)


@router.post("/", status_code=201)
def report_emergency(
    data: EmergencyCreate,
    user=Depends(require_role("citizen")),
):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO emergencies
               (citizen_id, emergency_type, description, severity,
                latitude, longitude, address)
               OUTPUT INSERTED.emergency_id
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            user["user_id"], data.emergency_type, data.description,
            data.severity, data.latitude, data.longitude, data.address,
        )
        new_id = cursor.fetchone()[0]
        conn.commit()
    finally:
        conn.close()

    return {"message": "Emergency reported successfully", "emergency_id": new_id}


@router.get("/my")
def my_emergencies(user=Depends(require_role("citizen"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT emergency_id, emergency_type, description, severity,
                      latitude, longitude, address, status, created_at
               FROM emergencies
               WHERE citizen_id = ?
               ORDER BY created_at DESC""",
            user["user_id"],
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    return [
        {
            "emergency_id": r.emergency_id,
            "emergency_type": r.emergency_type,
            "description": r.description,
            "severity": r.severity,
            "latitude": float(r.latitude),
            "longitude": float(r.longitude),
            "address": r.address,
            "status": r.status,
            "created_at": str(r.created_at),
        }
        for r in rows
    ]


@router.get("/queue")
def get_priority_queue(user=Depends(require_role("dispatcher", "admin"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT e.emergency_id, e.emergency_type, e.description, e.severity,
                      e.latitude, e.longitude, e.address, e.created_at,
                      u.first_name, u.last_name, u.phone_number
               FROM emergencies e
               JOIN users u ON u.user_id = e.citizen_id
               WHERE e.status = 'pending'"""
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    # Load every pending emergency into our own priority queue
    queue = EmergencyPriorityQueue()
    for r in rows:
        queue.push({
            "emergency_id": r.emergency_id,
            "emergency_type": r.emergency_type,
            "description": r.description,
            "severity": r.severity,
            "latitude": float(r.latitude),
            "longitude": float(r.longitude),
            "address": r.address,
            "created_at": r.created_at,
            "citizen_name": f"{r.first_name} {r.last_name}",
            "citizen_phone": r.phone_number,
        })

    # Take them out one by one: most urgent first
    ordered = []
    rank = 1
    while not queue.is_empty():
        item = queue.pop()
        item["rank"] = rank
        item["created_at"] = str(item["created_at"])
        ordered.append(item)
        rank += 1

    return {"count": len(ordered), "queue": ordered}


@router.get("/{emergency_id}/tracking")
def track_my_emergency(
    emergency_id: int,
    user=Depends(require_role("citizen")),
):
    """Return an emergency's live status, assigned ambulance coordinates, and route."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT emergency_id, emergency_type, description, severity,
                      latitude, longitude, address, status, created_at
               FROM emergencies
               WHERE emergency_id = ? AND citizen_id = ?""",
            emergency_id, user["user_id"],
        )
        em = cursor.fetchone()
        if not em:
            raise HTTPException(status_code=404, detail="Emergency not found")

        cursor.execute(
            """SELECT TOP (1) d.dispatch_id, d.status, d.route_distance_km,
                      d.eta_minutes, d.assigned_at,
                      a.plate_number, a.model, a.current_lat, a.current_lng,
                      u.first_name, u.last_name
               FROM dispatches d
               JOIN ambulances a ON a.ambulance_id = d.ambulance_id
               LEFT JOIN drivers dr ON dr.driver_id = a.driver_id
               LEFT JOIN users u ON u.user_id = dr.user_id
               WHERE d.emergency_id = ? AND d.status <> 'cancelled'
               ORDER BY d.assigned_at DESC""",
            emergency_id,
        )
        disp = cursor.fetchone()
    finally:
        conn.close()

    em_lat = float(em.latitude)
    em_lng = float(em.longitude)

    dispatch_info = None
    if disp:
        amb_lat = float(disp.current_lat) if disp.current_lat is not None else None
        amb_lng = float(disp.current_lng) if disp.current_lng is not None else None
        driver_name = f"{disp.first_name} {disp.last_name}" if disp.first_name else None

        route_path = None
        if amb_lat is not None and amb_lng is not None:
            route = get_route_details(amb_lat, amb_lng, em_lat, em_lng)
            if route:
                route_path = route["path"]

        dispatch_info = {
            "dispatch_id": disp.dispatch_id,
            "status": disp.status,
            "distance_km": float(disp.route_distance_km) if disp.route_distance_km is not None else None,
            "eta_minutes": disp.eta_minutes,
            "assigned_at": str(disp.assigned_at),
            "plate_number": disp.plate_number,
            "model": disp.model,
            "driver_name": driver_name,
            "ambulance_lat": amb_lat,
            "ambulance_lng": amb_lng,
            "route_path": route_path,
        }

    return {
        "emergency_id": em.emergency_id,
        "emergency_type": em.emergency_type,
        "description": em.description,
        "severity": em.severity,
        "latitude": em_lat,
        "longitude": em_lng,
        "address": em.address,
        "status": em.status,
        "created_at": str(em.created_at),
        "dispatch": dispatch_info,
    }


@router.patch("/{emergency_id}/cancel")
def cancel_emergency(
    emergency_id: int,
    user=Depends(require_role("citizen")),
):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE emergencies SET status = 'cancelled'
               WHERE emergency_id = ? AND citizen_id = ? AND status = 'pending'""",
            emergency_id, user["user_id"],
        )
        changed = cursor.rowcount
        conn.commit()
    finally:
        conn.close()

    if changed == 0:
        raise HTTPException(
            status_code=404,
            detail="No pending emergency of yours with that id",
        )
    return {"message": "Emergency cancelled"}