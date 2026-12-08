# Live tracking for ambulances.
# Drivers send their position; admins and dispatchers read it.

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from services.dependencies import require_role

# Every endpoint in this file starts with /api/tracking
router = APIRouter(prefix="/api/tracking", tags=["Tracking"])