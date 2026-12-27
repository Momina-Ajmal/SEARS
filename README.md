# SEARS - Smart Emergency Ambulance Response System
Academic prototype. Not connected to real emergency services.

## What it does
- Citizens report emergencies on a map and track the ambulance live
- A hand-written priority queue (max-heap) ranks emergencies by severity, oldest first
- Dispatch picks the nearest ambulance with Dijkstra on a road graph, then
  OpenRouteService supplies the real road distance, ETA and route
  (without a key it falls back to the Dijkstra figures)
- Drivers confirm "on my way" and "arrived"; dispatchers close the job
- Admin approves driver and dispatcher accounts and manages drivers and ambulances
- Roles are enforced by the backend (JWT tokens, bcrypt password hashes)

## Tech
Python 3.11, FastAPI, SQL Server (pyodbc), HTML/CSS/JavaScript, Leaflet and
OpenStreetMap, OpenRouteService, C# Windows Forms with WebView2 (desktop shell)

## Algorithms written from scratch
Priority queue (max-heap), graph (adjacency list), Dijkstra, and A* (implemented
and tested in algorithms/dijkstra.py; dispatch uses Dijkstra)

## Run
1. Start SQL Server, create the SEARS_DB database
2. In SSMS run database/schema.sql, then database/demo_data.sql
3. cd backend, python -m venv venv, .\venv\Scripts\Activate.ps1, pip install -r requirements.txt
4. Copy .env.example to .env and set DB_SERVER, a random JWT_SECRET and,
   optionally, ORS_API_KEY (free key from account.heigit.org)
5. uvicorn main:app --reload
6. Open http://127.0.0.1:8000
Optional: open desktop/SEARSAdmin in Visual Studio and press F5 for the desktop window.

## Demo logins (password Sears@2026)
citizen ayesha_noor | dispatcher sara_khan | driver adnan_butt | admin: given separately

## Not included
Trip history, reports and analytics, live traffic (ETAs use a simulated rush-hour
factor), a screen for alternative routes (the API exists), native Windows Forms
admin screens.