from algorithms.dijkstra import dijkstra
from algorithms.graph import build_sample_graph, haversine_km

# The road network is built once, when the backend starts.
_graph = build_sample_graph()

# A GPS point farther than this from every road node is treated as off the map.
MAX_SNAP_KM = 15.0


def _snap_to_road_node(lat, lng):
    """
    Find the nearest graph node that actually has roads.
    Returns (node_id, straight_line_gap_km).
    Nodes with no roads (like ISLAND in the sample map) are skipped.
    """
    best_node = None
    best_km = None
    for node_id in _graph.nodes():
        if not _graph.neighbors(node_id):
            continue
        node_lat, node_lng = _graph.get_coords(node_id)
        km = haversine_km(lat, lng, node_lat, node_lng)
        if best_km is None or km < best_km:
            best_node, best_km = node_id, km
    return best_node, best_km


def get_distance_km(lat1, lng1, lat2, lng2):
    """
    Road distance in km from point 1 (the ambulance) to point 2 (the emergency).
    Returns None if no route exists, so dispatching skips that ambulance.
    """
    start, start_gap = _snap_to_road_node(lat1, lng1)
    goal, goal_gap = _snap_to_road_node(lat2, lng2)

    if start is None or goal is None:
        return None
    if start_gap > MAX_SNAP_KM or goal_gap > MAX_SNAP_KM:
        return None

    road_km, _path = dijkstra(_graph, start, goal)
    if road_km is None:
        return None

    return road_km + start_gap + goal_gap


def get_route_details(lat1, lng1, lat2, lng2):
    """
    Road distance and polyline coordinates from point 1 to point 2.
    Returns None if no route exists on the road network.
    """
    start, start_gap = _snap_to_road_node(lat1, lng1)
    goal, goal_gap = _snap_to_road_node(lat2, lng2)

    if start is None or goal is None:
        return None
    if start_gap > MAX_SNAP_KM or goal_gap > MAX_SNAP_KM:
        return None

    road_km, path = dijkstra(_graph, start, goal)
    if road_km is None:
        return None

    coords = [[round(lat1, 6), round(lng1, 6)]]
    for node_id in path:
        node_lat, node_lng = _graph.get_coords(node_id)
        coords.append([node_lat, node_lng])
    coords.append([round(lat2, 6), round(lng2, 6)])

    return {
        "distance_km": round(road_km + start_gap + goal_gap, 2),
        "path": coords,
    }


def estimate_eta_minutes(distance_km, speed_kmh=40):
    """Rough travel time. Replace later with real route time from ORS."""
    minutes = round(distance_km / speed_kmh * 60)
    return max(1, minutes)