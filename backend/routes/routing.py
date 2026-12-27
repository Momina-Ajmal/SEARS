from fastapi import APIRouter, Depends, HTTPException, Query

from services.dependencies import get_current_user
from services.ors import get_routes, ors_enabled
from services.traffic import traffic_factor

router = APIRouter(prefix="/api/routing", tags=["Routing"])


@router.get("/route")
def route(
    from_lat: float = Query(..., ge=-90, le=90),
    from_lng: float = Query(..., ge=-180, le=180),
    to_lat: float = Query(..., ge=-90, le=90),
    to_lng: float = Query(..., ge=-180, le=180),
    alternatives: bool = False,
    user=Depends(get_current_user),
):
    """Road route(s) between two points. Set alternatives=true for up to 3 options."""
    if not ors_enabled():
        raise HTTPException(status_code=503, detail="OpenRouteService key is not configured")

    routes = get_routes(from_lat, from_lng, to_lat, to_lng, alternatives)
    if not routes:
        raise HTTPException(status_code=502, detail="The route service did not return a route")

    factor = traffic_factor()
    for r in routes:
        r["eta_min_with_traffic"] = max(1, round(r["duration_min"] * factor))

    return {"traffic_factor": round(factor, 2), "traffic_is_simulated": True, "routes": routes}