import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from database import get_connection
from services.security import decode_access_token

bearer = HTTPBearer()


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, role, is_active, approval_status FROM users WHERE user_id = ?",
            user_id,
        )
        row = cursor.fetchone()
    finally:
        conn.close()

    if not row or not row.is_active or row.approval_status != "approved":
        raise HTTPException(status_code=401, detail="Account is not allowed")

    return {"user_id": row.user_id, "role": row.role}


def require_role(*allowed_roles: str):
    def checker(user=Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(status_code=403, detail="You do not have permission")
        return user
    return checker