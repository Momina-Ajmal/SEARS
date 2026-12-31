from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from database import get_connection
from routes.auth import router as auth_router
from routes.admin import router as admin_router
from routes.dispatches import router as dispatches_router
from routes.emergencies import router as emergencies_router
from routes import drivers
from routes import ambulances
from routes.tracking import router as tracking_router
from routes.profile import router as profile_router
from routes.citizen_tracking import router as citizen_tracking_router
from routes.routing import router as routing_router
from routes.analytics import router as analytics_router


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

# Create the SEARS application
app = FastAPI(
    title="SEARS - Smart Emergency Ambulance Response System",
    description="Backend API for the SEARS academic project",
    version="1.0.0"
)

# Allow our frontend (VS Code Live Server) to call this backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers (always after "app = FastAPI(...)")
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(dispatches_router)
app.include_router(emergencies_router)
app.include_router(drivers.router)
app.include_router(ambulances.router)
app.include_router(tracking_router)
app.include_router(profile_router)
app.include_router(citizen_tracking_router)
app.include_router(routing_router)
app.include_router(analytics_router)

# Test route
@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse(url="/login.html")


# Health-check route
@app.get("/health")
def health_check():
    return {
        "status": "OK",
        "project": "SEARS"
    }


# Database test route
@app.get("/db-test")
def db_test():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DB_NAME()")
    db_name = cursor.fetchone()[0]
    conn.close()
    return {"status": "Connected", "database": db_name}

app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")