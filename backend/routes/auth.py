from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from database import get_connection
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