from fastapi import APIRouter, Depends, HTTPException

from database import get_connection
from services.dependencies import require_role

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
    dependencies=[Depends(require_role("admin"))],
)


@router.get("/pending-users")
def list_pending_users():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT user_id, first_name, last_name, email, phone_number,
                      username, role, created_at
               FROM users WHERE approval_status = 'pending'
               ORDER BY created_at"""
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    return [
        {
            "user_id": r.user_id,
            "first_name": r.first_name,
            "last_name": r.last_name,
            "email": r.email,
            "phone_number": r.phone_number,
            "username": r.username,
            "role": r.role,
            "created_at": str(r.created_at),
        }
        for r in rows
    ]


def _set_status(user_id: int, new_status: str):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE users SET approval_status = ?
               WHERE user_id = ? AND approval_status = 'pending'""",
            new_status, user_id,
        )
        changed = cursor.rowcount
        conn.commit()
    finally:
        conn.close()

    if changed == 0:
        raise HTTPException(status_code=404, detail="No pending user with that id")
    return {"message": f"User {user_id} {new_status}"}


@router.post("/users/{user_id}/approve")
def approve_user(user_id: int):
    return _set_status(user_id, "approved")


@router.post("/users/{user_id}/reject")
def reject_user(user_id: int):
    return _set_status(user_id, "rejected")