from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from database import get_connection
from services.dependencies import get_current_user
from services.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    email: EmailStr
    phone_number: str = Field(min_length=7, max_length=20)
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=72)
    role: Literal["citizen", "driver", "dispatcher"]


class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["citizen", "driver", "dispatcher", "admin"]


@router.post("/register", status_code=201)
def register(data: RegisterRequest):
    if len(data.password.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="Password is too long")

    status = "approved" if data.role == "citizen" else "pending"

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM users WHERE username = ? OR email = ?",
            data.username, data.email,
        )
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail="Username or email already exists")

        cursor.execute(
            """INSERT INTO users
               (first_name, last_name, email, phone_number, username,
                password_hash, role, approval_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            data.first_name, data.last_name, data.email, data.phone_number,
            data.username, hash_password(data.password), data.role, status,
        )
        conn.commit()
    finally:
        conn.close()

    if status == "pending":
        return {"message": "Account created. Waiting for admin approval before you can log in."}
    return {"message": "Account created successfully"}


@router.post("/login")
def login(data: LoginRequest):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT user_id, first_name, password_hash, role, is_active, approval_status
               FROM users WHERE username = ?""",
            data.username,
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    # Same message for wrong username, password or role
    if (not row
            or not verify_password(data.password, row.password_hash)
            or row.role != data.role):
        raise HTTPException(status_code=401, detail="Invalid username, password or role")

    if not row.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    if row.approval_status == "pending":
        raise HTTPException(status_code=403, detail="Account is waiting for admin approval")
    if row.approval_status == "rejected":
        raise HTTPException(status_code=403, detail="Account registration was rejected")

    return {
        "access_token": create_access_token(row.user_id, row.role),
        "token_type": "bearer",
        "user_id": row.user_id,
        "first_name": row.first_name,
        "role": row.role,
    }


@router.get("/me")
def get_my_profile(current_user=Depends(get_current_user)):
    """Return full profile details for the signed-in user."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT u.user_id, u.first_name, u.last_name, u.email,
                      u.phone_number, u.username, u.role, u.created_at,
                      d.license_number
               FROM dbo.users u
               LEFT JOIN dbo.drivers d ON d.user_id = u.user_id
               WHERE u.user_id = ?""",
            current_user["user_id"],
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user_id": row.user_id,
        "first_name": row.first_name,
        "last_name": row.last_name,
        "email": row.email,
        "phone_number": row.phone_number,
        "username": row.username,
        "role": row.role,
        "license_number": row.license_number,
        "created_at": str(row.created_at),
    }