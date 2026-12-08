from fastapi import FastAPI
from database import get_connection
from routes.auth import router as auth_router
from routes.admin import router as admin_router
<<<<<<< HEAD
from routes.dispatches import router as dispatches_router
=======
from routes.emergencies import router as emergencies_router
>>>>>>> feature/emergencies

# Create the SEARS application
app = FastAPI(
    title="SEARS - Smart Emergency Ambulance Response System",
    description="Backend API for the SEARS academic project",
    version="1.0.0"
)

app.include_router(auth_router)

app.include_router(admin_router)
<<<<<<< HEAD
app.include_router(dispatches_router)
=======
app.include_router(emergencies_router)
>>>>>>> feature/emergencies
# Test route
@app.get("/")
def home():
    return {
        "message": "Welcome to SEARS!",
        "status": "Backend is running successfully"
    }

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