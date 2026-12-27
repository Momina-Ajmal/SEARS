"""OpenRouteService client: real road routes (distance, time and the path to draw).

The API key stays on the backend (backend/.env), never in browser code.
Uses only the Python standard library, so nothing new needs installing.
If the key is missing or the service fails, get_routes() returns [] and the
callers fall back to the Dijkstra figures, so dispatching never breaks.
"""
import json
import os
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()

ORS_API_KEY = os.getenv("ORS_API_KEY", "").strip()
# api.openrouteservice.org is deprecated; the current gateway is api.heigit.org
ORS_BASE_URL = os.getenv("ORS_BASE_URL", "https://api.heigit.org/openrouteservice").rstrip("/")
PROFILE = "driving-car"
TIMEOUT_SECONDS = 6
CACHE_SECONDS = 60          # the free plan has a daily quota, so repeat requests are cached

_cache = {}


def ors_enabled():
    return bool(ORS_API_KEY)


def get_routes(lat1, lng1, lat2, lng2, alternatives=False):
    """
    Road routes from point 1 to point 2.
    Returns a list of {"distance_km", "duration_min", "path": [[lat, lng], ...]},
    best route first, or [] when OpenRouteService is not available.
    """
    if not ORS_API_KEY:
        return []

    key = (round(lat1, 4), round(lng1, 4), round(lat2, 4), round(lng2, 4), alternatives)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]

    # ORS expects [longitude, latitude]
    body = {"coordinates": [[lng1, lat1], [lng2, lat2]]}
    if alternatives:
        body["alternative_routes"] = {"target_count": 3, "weight_factor": 1.6, "share_factor": 0.6}

    request = urllib.request.Request(
        f"{ORS_BASE_URL}/v2/directions/{PROFILE}/geojson",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": ORS_API_KEY,          # the key on its own, not "Bearer ..."
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/geo+json, application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError) as exc:           # network error, HTTP error, bad JSON
        print(f"[ORS] request failed: {exc}")
        if alternatives:                           # alternatives can fail on long routes
            return get_routes(lat1, lng1, lat2, lng2, alternatives=False)
        return []

    routes = []
    for feature in data.get("features", []):
        summary = feature.get("properties", {}).get("summary", {})
        coords = feature.get("geometry", {}).get("coordinates", [])
        routes.append({
            "distance_km": round(summary.get("distance", 0) / 1000, 2),
            "duration_min": max(1, round(summary.get("duration", 0) / 60)),
            "path": [[c[1], c[0]] for c in coords],   # back to [lat, lng] for Leaflet
        })

    if len(_cache) > 200:
        _cache.clear()
    _cache[key] = (time.time(), routes)
    return routes