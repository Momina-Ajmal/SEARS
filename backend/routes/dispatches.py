from fastapi import APIRouter, Depends, HTTPException

from typing import Literal
from pydantic import BaseModel
from algorithms.priority_queue import EmergencyPriorityQueue
from database import get_connection
from services.dependencies import require_role
from services.distance import get_distance_km, estimate_eta_minutes
from services.ors import get_routes
from services.traffic import traffic_factor

router = APIRouter(prefix="/api/dispatches", tags=["Dispatches"])


@router.post("/auto", status_code=201)
def auto_dispatch(user=Depends(require_role("dispatcher", "admin"))):
    """
    Take the most urgent pending emergency (Priority Queue),
    find the nearest available ambulance, and create a dispatch.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # 1. Load all pending emergencies into our priority queue
        cursor.execute(
            """SELECT emergency_id, emergency_type, severity,
                      latitude, longitude, address, created_at
               FROM emergencies WHERE status = 'pending'"""
        )
        rows = cursor.fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail="No pending emergencies")

        queue = EmergencyPriorityQueue()
        for r in rows:
            queue.push({
                "emergency_id": r.emergency_id,
                "emergency_type": r.emergency_type,
                "severity": r.severity,
                "latitude": float(r.latitude),
                "longitude": float(r.longitude),
                "address": r.address,
                "created_at": r.created_at,
            })
        emergency = queue.pop()   # the most urgent one

        # 2. Available ambulances that have a known location
        cursor.execute(
            """SELECT ambulance_id, plate_number, current_lat, current_lng
               FROM ambulances
               WHERE status = 'available'
                 AND current_lat IS NOT NULL AND current_lng IS NOT NULL"""
        )
        ambulances = cursor.fetchall()
        if not ambulances:
            raise HTTPException(
                status_code=409,
                detail="No available ambulance with a known location",
            )

        # 3. Pick the nearest one
        best = None
        best_distance = None
        for a in ambulances:
            d = get_distance_km(
                float(a.current_lat), float(a.current_lng),
                emergency["latitude"], emergency["longitude"],
            )
            if d is None:
                continue
            if best_distance is None or d < best_distance:
                best = a
                best_distance = d

        if best is None:
            raise HTTPException(status_code=409, detail="No reachable ambulance found")

        distance_km = round(best_distance, 2)
        eta = estimate_eta_minutes(distance_km)
        route_source = "dijkstra"
        routes = get_routes(float(best.current_lat), float(best.current_lng),
                            emergency["latitude"], emergency["longitude"])
        if routes:
            distance_km = routes[0]["distance_km"]
            eta = max(1, round(routes[0]["duration_min"] * traffic_factor()))
            route_source = "openrouteservice"
        

        # 4. Do all three changes together (one transaction)
        cursor.execute(
            """UPDATE ambulances SET status = 'busy', updated_at = SYSDATETIME()
               WHERE ambulance_id = ? AND status = 'available'""",
            best.ambulance_id,
        )
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=409,
                detail="Ambulance was just taken by another dispatch. Try again.",
            )

        cursor.execute(
            """UPDATE emergencies SET status = 'assigned'
               WHERE emergency_id = ? AND status = 'pending'""",
            emergency["emergency_id"],
        )
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=409,
                detail="Emergency was just handled by another dispatch. Try again.",
            )

        cursor.execute(
            """INSERT INTO dispatches
               (emergency_id, ambulance_id, dispatcher_id, route_distance_km, eta_minutes)
               OUTPUT INSERTED.dispatch_id
               VALUES (?, ?, ?, ?, ?)""",
            emergency["emergency_id"], best.ambulance_id,
            user["user_id"], distance_km, eta,
        )
        dispatch_id = cursor.fetchone()[0]
        conn.commit()

    except Exception:
        conn.rollback()   # undo everything if anything failed
        raise
    finally:
        conn.close()

    return {
        "message": "Ambulance dispatched",
        "dispatch_id": dispatch_id,
        "emergency": {
            "emergency_id": emergency["emergency_id"],
            "emergency_type": emergency["emergency_type"],
            "severity": emergency["severity"],
            "address": emergency["address"],
        },
        "ambulance": {
            "ambulance_id": best.ambulance_id,
            "plate_number": best.plate_number,
        },
        "distance_km": distance_km,
        "eta_minutes": eta,
        "route_source": route_source,
    }


@router.get("/")
def list_dispatches(user=Depends(require_role("dispatcher", "admin"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT d.dispatch_id, d.status, d.route_distance_km, d.eta_minutes,
                      d.assigned_at, e.emergency_id, e.emergency_type, e.severity,
                      a.ambulance_id, a.plate_number
               FROM dispatches d
               JOIN emergencies e ON e.emergency_id = d.emergency_id
               JOIN ambulances a ON a.ambulance_id = d.ambulance_id
               ORDER BY d.assigned_at DESC"""
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    return [
        {
            "dispatch_id": r.dispatch_id,
            "status": r.status,
            "distance_km": float(r.route_distance_km) if r.route_distance_km is not None else None,
            "eta_minutes": r.eta_minutes,
            "assigned_at": str(r.assigned_at),
            "emergency_id": r.emergency_id,
            "emergency_type": r.emergency_type,
            "severity": r.severity,
            "ambulance_id": r.ambulance_id,
            "plate_number": r.plate_number,
        }
        for r in rows
    ]


@router.patch("/{dispatch_id}/complete")
def complete_dispatch(
    dispatch_id: int,
    user=Depends(require_role("dispatcher", "admin")),
):
    """Mark a dispatch finished and free the ambulance."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT emergency_id, ambulance_id, status FROM dispatches WHERE dispatch_id = ?",
            dispatch_id,
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Dispatch not found")
        if row.status in ("completed", "cancelled"):
            raise HTTPException(status_code=409, detail="Dispatch is already closed")

        cursor.execute(
            "UPDATE dispatches SET status = 'completed', arrived_at = SYSDATETIME() WHERE dispatch_id = ?",
            dispatch_id,
        )
        cursor.execute(
            "UPDATE ambulances SET status = 'available', updated_at = SYSDATETIME() WHERE ambulance_id = ?",
            row.ambulance_id,
        )
        cursor.execute(
            "UPDATE emergencies SET status = 'completed' WHERE emergency_id = ?",
            row.emergency_id,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {"message": "Dispatch completed. Ambulance is available again."}

class DriverStatusUpdate(BaseModel):
    status: Literal["en_route", "arrived"]


@router.get("/my-active")
def my_active_dispatch(user=Depends(require_role("driver"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT d.dispatch_id, d.status, d.route_distance_km, d.eta_minutes,
                      e.emergency_id, e.emergency_type, e.severity,
                      e.latitude, e.longitude, e.address, a.plate_number
               FROM dispatches d
               JOIN emergencies e ON e.emergency_id = d.emergency_id
               JOIN ambulances a ON a.ambulance_id = d.ambulance_id
               JOIN drivers dr ON dr.driver_id = a.driver_id
               WHERE dr.user_id = ?
                 AND d.status IN ('assigned','en_route','arrived')""",
            user["user_id"],
        )
        r = cursor.fetchone()
    finally:
        conn.close()

    if not r:
        return {"active": False}

    return {
        "active": True,
        "dispatch_id": r.dispatch_id,
        "status": r.status,
        "distance_km": float(r.route_distance_km) if r.route_distance_km is not None else None,
        "eta_minutes": r.eta_minutes,
        "emergency": {
            "emergency_id": r.emergency_id,
            "emergency_type": r.emergency_type,
            "severity": r.severity,
            "latitude": float(r.latitude),
            "longitude": float(r.longitude),
            "address": r.address,
        },
        "plate_number": r.plate_number,
    }


@router.patch("/{dispatch_id}/driver-status")
def driver_update_status(
    dispatch_id: int,
    data: DriverStatusUpdate,
    user=Depends(require_role("driver")),
):
    required_previous = {"en_route": "assigned", "arrived": "en_route"}

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT d.status, d.emergency_id
               FROM dispatches d
               JOIN ambulances a ON a.ambulance_id = d.ambulance_id
               JOIN drivers dr ON dr.driver_id = a.driver_id
               WHERE d.dispatch_id = ? AND dr.user_id = ?""",
            dispatch_id, user["user_id"],
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Dispatch not found for this driver")
        if row.status != required_previous[data.status]:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot move from '{row.status}' to '{data.status}'",
            )

        if data.status == "arrived":
            cursor.execute(
                "UPDATE dispatches SET status = 'arrived', arrived_at = SYSDATETIME() WHERE dispatch_id = ?",
                dispatch_id,
            )
        else:
            cursor.execute(
                "UPDATE dispatches SET status = 'en_route' WHERE dispatch_id = ?",
                dispatch_id,
            )
        cursor.execute(
            "UPDATE emergencies SET status = ? WHERE emergency_id = ?",
            data.status, row.emergency_id,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {"message": f"Dispatch is now {data.status}"}
