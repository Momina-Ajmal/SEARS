
# This file handles driver profiles:
#   POST /api/drivers  -> admin creates a driver profile for an approved driver user
#   GET  /api/drivers  -> admin or dispatcher sees the list of drivers

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from database import get_connection
from services.dependencies import require_role

# Every route in this file starts with /api/drivers
router = APIRouter(prefix="/api/drivers", tags=["Drivers"])


# ---------- What the admin must send when creating a driver ----------
class DriverCreate(BaseModel):
    # Remove spaces at the start and end of text before checking it
    model_config = ConfigDict(str_strip_whitespace=True)

    # The id of the user (from the users table) who will become a driver
    user_id: int = Field(ge=1)

    # The driving licence number, 3 to 50 characters
    license_number: str = Field(min_length=3, max_length=50)


# ---------- POST /api/drivers : create a driver profile (admin only) ----------
@router.post("/", status_code=201)
def create_driver(data: DriverCreate, current_user=Depends(require_role("admin"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # Step 1: find the user the admin is talking about
        cursor.execute(
            "SELECT role, approval_status, is_active FROM dbo.users WHERE user_id = ?",
            (data.user_id,),
        )
        user_row = cursor.fetchone()

        # Step 2: check that this user is allowed to become a driver
        if user_row is None:
            raise HTTPException(status_code=404, detail="User not found")

        if user_row.role != "driver":
            raise HTTPException(
                status_code=400,
                detail="This user is not registered with the driver role",
            )

        if user_row.approval_status != "approved":
            raise HTTPException(
                status_code=400,
                detail="This driver account is not approved yet",
            )

        if not user_row.is_active:
            raise HTTPException(status_code=400, detail="This account is disabled")

        # Step 3: this user must not already have a driver profile
        cursor.execute(
            "SELECT driver_id FROM dbo.drivers WHERE user_id = ?",
            (data.user_id,),
        )
        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="This user already has a driver profile",
            )

        # Step 4: the licence number must not belong to another driver
        cursor.execute(
            "SELECT driver_id FROM dbo.drivers WHERE license_number = ?",
            (data.license_number,),
        )
        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="This license number is already used",
            )

        # Step 5: save the new driver profile
        # OUTPUT INSERTED.driver_id gives us back the id that SQL Server just created
        cursor.execute(
            "INSERT INTO dbo.drivers (user_id, license_number) "
            "OUTPUT INSERTED.driver_id "
            "VALUES (?, ?)",
            (data.user_id, data.license_number),
        )
        new_row = cursor.fetchone()
        new_driver_id = int(new_row[0])

        # Without commit, the insert would be thrown away
        conn.commit()

        return {
            "message": "Driver profile created",
            "driver_id": new_driver_id,
            "user_id": data.user_id,
            "license_number": data.license_number,
        }
    finally:
        # Always close the connection, even if an error happened above
        conn.close()
# ---------- GET /api/drivers : list all drivers (admin and dispatcher) ----------
@router.get("/")
def list_drivers(current_user=Depends(require_role("admin", "dispatcher"))):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # JOIN: take driver details from drivers, and the name and phone from users
        cursor.execute(
            """
            SELECT d.driver_id, d.user_id, d.license_number, d.created_at,
                   u.first_name, u.last_name, u.phone_number
            FROM dbo.drivers AS d
            INNER JOIN dbo.users AS u ON u.user_id = d.user_id
            ORDER BY d.driver_id
            """
        )
        rows = cursor.fetchall()

        # Turn each database row into a simple dictionary
        driver_list = []
        for row in rows:
            one_driver = {
                "driver_id": row.driver_id,
                "user_id": row.user_id,
                "first_name": row.first_name,
                "last_name": row.last_name,
                "phone_number": row.phone_number,
                "license_number": row.license_number,
                "created_at": row.created_at.isoformat(),
            }
            driver_list.append(one_driver)

        return driver_list
    finally:
        conn.close()