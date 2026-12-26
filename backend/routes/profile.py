from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from services.dependencies import get_current_user
from services.security import hash_password, verify_password

router = APIRouter(prefix="/api/profile", tags=["Profile"])


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


@router.get("/me")
def my_profile(user=Depends(get_current_user)):
    """Details of the logged-in user (any role). The id comes from the token."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT user_id, first_name, last_name, email, phone_number,
                      username, role, approval_status, is_active, created_at
               FROM users WHERE user_id = ?""",
            user["user_id"],
        )
        r = cursor.fetchone()
    finally:
        conn.close()

    if not r:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user_id": r.user_id,
        "first_name": r.first_name,
        "last_name": r.last_name,
        "email": r.email,
        "phone_number": r.phone_number,
        "username": r.username,
        "role": r.role,
        "approval_status": r.approval_status,
        "is_active": bool(r.is_active),
        "created_at": str(r.created_at),
    }


@router.post("/change-password")
def change_password(data: PasswordChange, user=Depends(get_current_user)):
    if len(data.new_password.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="New password is too long")

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT password_hash FROM users WHERE user_id = ?", user["user_id"]
        )
        row = cursor.fetchone()

        # 400 (not 401) so the browser does not log the user out by mistake
        if not row or not verify_password(data.current_password, row.password_hash):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        if data.current_password == data.new_password:
            raise HTTPException(
                status_code=400, detail="New password must be different from the current one"
            )

        cursor.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ?",
            hash_password(data.new_password), user["user_id"],
        )
        conn.commit()
    finally:
        conn.close()

    return {"message": "Password updated"}