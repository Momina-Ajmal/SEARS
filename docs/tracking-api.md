# Tracking API

Base URL: `http://127.0.0.1:8000`. Every request needs the header
`Authorization: Bearer <token>`.

## POST /api/tracking/location

Role: driver.

Saves the current position of the ambulance linked to the logged-in driver.
The ambulance is found from the token, so the body only has coordinates.

```json
{ "latitude": 31.5497, "longitude": 74.3436 }
```

| Code | Meaning |
|---|---|
| 200 | Location saved |
| 404 | No ambulance is assigned to this driver |
| 409 | The ambulance is offline |
| 422 | Invalid or missing coordinates |

## GET /api/tracking/active

Roles: admin, dispatcher.

Returns every ambulance that is `available` or `busy` and has a known location.

```json
[
  {
    "ambulance_id": 1,
    "plate_number": "LHR-123",
    "model": "Toyota HiAce",
    "status": "available",
    "driver_name": "Ali Khan",
    "latitude": 31.5497,
    "longitude": 74.3436,
    "last_update": "2026-12-08T10:00:00"
  }
]
```
