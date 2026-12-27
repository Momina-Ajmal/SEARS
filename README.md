# SEARS - Smart Emergency Ambulance Response System
Academic prototype. Not connected to real emergency services.

## Run
1. Start SQL Server and create the SEARS_DB database
2. Run database/schema.sql, then database/demo_data.sql in SSMS
3. cd backend, create a venv, then: pip install -r requirements.txt
4. Copy .env.example to .env and fill in DB_SERVER and JWT_SECRET
5. uvicorn main:app --reload
6. Open http://127.0.0.1:8000

## Demo logins (password Sears@2026)
Citizen ayesha_noor | Dispatcher sara_khan | Driver adnan_butt

## Algorithms
Hand-written priority queue (max-heap), graph, Dijkstra and A*.
