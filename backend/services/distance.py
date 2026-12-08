import math

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1, lng1, lat2, lng2):
    """Straight-line distance between two GPS points, in kilometres."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (math.sin(d_phi / 2) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def get_distance_km(lat1, lng1, lat2, lng2):
    """
    The ONE function dispatching uses to measure distance.
    Today: straight-line (haversine).
    Later: replace the body with a Dijkstra / road-network call.
    """
    return haversine_km(lat1, lng1, lat2, lng2)


def estimate_eta_minutes(distance_km, speed_kmh=40):
    """Rough travel time. Replace later with real route time from ORS."""
    minutes = round(distance_km / speed_kmh * 60)
    return max(1, minutes)