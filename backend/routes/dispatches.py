from fastapi import APIRouter, Depends, HTTPException, Query

from typing import Literal
from pydantic import BaseModel
from algorithms.priority_queue import EmergencyPriorityQueue
from database import get_connection
from services.dependencies import require_role
from services.distance import get_distance_km, get_route_details, estimate_eta_minutes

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
        "note": "Distance is a straight-line estimate for now",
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


@router.get("/preview")
def preview_dispatch_route(
    emergency_id: int = Query(gt=0),
    ambulance_id: int = Query(gt=0),
    user=Depends(require_role("dispatcher", "admin")),
):
    """Calculate route distance, ETA, and road coordinates for map preview."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT latitude, longitude FROM emergencies WHERE emergency_id = ?",
            emergency_id,
        )
        em = cursor.fetchone()
        if not em:
            raise HTTPException(status_code=404, detail="Emergency not found")

        cursor.execute(
            "SELECT current_lat, current_lng FROM ambulances WHERE ambulance_id = ?",
            ambulance_id,
        )
        amb = cursor.fetchone()
        if not amb:
            raise HTTPException(status_code=404, detail="Ambulance not found")
    finally:
        conn.close()

    if amb.current_lat is None or amb.current_lng is None:
        return {
            "reachable": False,
            "distance_km": None,
            "eta_minutes": None,
            "route_path": [],
        }

    route = get_route_details(
        float(amb.current_lat),
        float(amb.current_lng),
        float(em.latitude),
        float(em.longitude),
    )
    if not route:
        return {
            "reachable": False,
            "distance_km": None,
            "eta_minutes": None,
            "route_path": [],
        }

    eta = estimate_eta_minutes(route["distance_km"])
    return {
        "reachable": True,
        "distance_km": route["distance_km"],
        "eta_minutes": eta,
        "route_path": route["path"],
    }


@router.get("/my-active")
def my_active_dispatch(user=Depends(require_role("driver"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT d.dispatch_id, d.status, d.route_distance_km, d.eta_minutes,
                      e.emergency_id, e.emergency_type, e.severity,
                      e.latitude, e.longitude, e.address,
                      a.plate_number, a.current_lat, a.current_lng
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

    amb_lat = float(r.current_lat) if r.current_lat is not None else None
    amb_lng = float(r.current_lng) if r.current_lng is not None else None
    emerg_lat = float(r.latitude)
    emerg_lng = float(r.longitude)

    route_path = None
    if amb_lat is not None and amb_lng is not None:
        route = get_route_details(amb_lat, amb_lng, emerg_lat, emerg_lng)
        if route:
            route_path = route["path"]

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
            "latitude": emerg_lat,
            "longitude": emerg_lng,
            "address": r.address,
        },
        "plate_number": r.plate_number,
        "ambulance_lat": amb_lat,
        "ambulance_lng": amb_lng,
        "route_path": route_path,
    }


@router.get("/my-history")
def my_dispatch_history(user=Depends(require_role("driver"))):
    """Return past and current dispatches assigned to the signed-in driver."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT d.dispatch_id, d.status, d.route_distance_km, d.eta_minutes,
                      d.assigned_at, d.arrived_at,
                      e.emergency_id, e.emergency_type, e.severity, e.address,
                      a.plate_number
               FROM dispatches d
               JOIN emergencies e ON e.emergency_id = d.emergency_id
               JOIN ambulances a ON a.ambulance_id = d.ambulance_id
               JOIN drivers dr ON dr.driver_id = a.driver_id
               WHERE dr.user_id = ?
               ORDER BY d.assigned_at DESC""",
            user["user_id"],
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
            "arrived_at": str(r.arrived_at) if r.arrived_at is not None else None,
            "emergency_id": r.emergency_id,
            "emergency_type": r.emergency_type,
            "severity": r.severity,
            "address": r.address,
            "plate_number": r.plate_number,
        }
        for r in rows
    ]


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
