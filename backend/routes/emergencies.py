from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from algorithms.priority_queue import EmergencyPriorityQueue
from database import get_connection
from services.dependencies import require_role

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