"""
dijkstra.py  --  Task 3 (Graph and Dijkstra), file 2 of 2
=========================================================
Dijkstra's shortest-path algorithm, written from scratch.

Why a NEW min-heap here?
  * Dijkstra must always take the node with the SMALLEST distance first.
  * priority_queue.py (EmergencyPriorityQueue) is a MAX-heap ordered by
    emergency severity. Using it would give the LONGEST route, which is wrong.
  * So this file has its own small MinHeap. Nothing is imported from
    priority_queue.py and that file is not modified.

No heapq, no queue.PriorityQueue, no networkx. Pure algorithm: no database,
no FastAPI.

Usage from other modules (routing, dispatch):

    from algorithms.graph import Graph
    from algorithms.dijkstra import dijkstra

    distance, path = dijkstra(graph, "LIBERTY", "UET")
    # distance = total km (float) or None;  path = list of node ids or []
"""
from algorithms.graph import haversine_km

class MinHeap:
    """Array-based binary MIN-heap. The smallest priority is always at index 0.

    Each item is a pair (priority, value). Only the priority is compared,
    so values (node ids) may be strings, numbers, anything.

    For the item at index i:
        parent      = (i - 1) // 2
        left child  = 2 * i + 1
        right child = 2 * i + 2
    """

    def __init__(self):
        self._items = []

    def is_empty(self):
        return len(self._items) == 0

    def __len__(self):
        return len(self._items)

    def push(self, priority, value):
        """Add an item at the end, then move it UP until the heap is valid."""
        self._items.append((priority, value))
        self._sift_up(len(self._items) - 1)

    def pop(self):
        """Remove and return the item with the SMALLEST priority."""
        if self.is_empty():
            raise IndexError("pop from an empty MinHeap")
        smallest = self._items[0]
        last = self._items.pop()              # take the last item out
        if self._items:                       # heap still has items
            self._items[0] = last             # put it at the top...
            self._sift_down(0)                # ...and move it DOWN
        return smallest

    def _sift_up(self, i):
        """While the item is smaller than its parent, swap with the parent."""
        while i > 0:
            parent = (i - 1) // 2
            if self._items[i][0] < self._items[parent][0]:
                self._items[i], self._items[parent] = self._items[parent], self._items[i]
                i = parent
            else:
                break

    def _sift_down(self, i):
        """While the item is bigger than a child, swap with the smaller child."""
        size = len(self._items)
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            smallest = i
            if left < size and self._items[left][0] < self._items[smallest][0]:
                smallest = left
            if right < size and self._items[right][0] < self._items[smallest][0]:
                smallest = right
            if smallest == i:
                break
            self._items[i], self._items[smallest] = self._items[smallest], self._items[i]
            i = smallest


def dijkstra(graph, start, goal):
    """Find the shortest road route from start to goal.

    Returns (total_distance, path):
        total_distance : float/int, sum of road weights (km)
        path           : list of node ids from start to goal

    Returns (None, []) if start or goal is not in the graph, or if no
    route exists (for example because of one-way roads or a cut-off area).
    """
    # 1. Invalid start/goal -> no route.
    if not graph.has_node(start) or not graph.has_node(goal):
        return None, []

    # 2. Same place -> distance 0, path is just that node.
    if start == goal:
        return 0, [start]

    distance = {start: 0}      # best distance found so far for each node
    previous = {}              # previous[n] = node we came from on the best route
    visited = set()            # nodes whose distance is final
    heap = MinHeap()
    heap.push(0, start)

    while not heap.is_empty():
        current_dist, current = heap.pop()     # closest unfinished node

        # The same node can be pushed several times (older, longer entries).
        # If it is already finished, this entry is out of date: skip it.
        if current in visited:
            continue
        visited.add(current)

        # The first time the goal is taken out, its distance is final. Stop.
        if current == goal:
            break

        # "Relax" every road leaving the current node.
        for neighbor, weight in graph.neighbors(current):
            if neighbor in visited:
                continue
            new_dist = current_dist + weight
            # Better than anything known so far? Remember it.
            if neighbor not in distance or new_dist < distance[neighbor]:
                distance[neighbor] = new_dist
                previous[neighbor] = current
                heap.push(new_dist, neighbor)

    # Goal never finished -> unreachable.
    if goal not in visited:
        return None, []

    # Rebuild the path by walking backwards from goal to start.
    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()

    return distance[goal], path

def astar(graph, start, goal):
    """A* shortest path: Dijkstra plus a GUESS of the remaining distance.

    Each node is ranked by   f = g + h
        g = real distance from start to this node (known)
        h = straight-line (haversine) distance from this node to the goal (guess)
    Nodes that point towards the goal get a smaller f, so A* usually looks at
    fewer nodes than Dijkstra.

    The answer is still the shortest route, because a straight line is never
    longer than a real road (the guess never over-estimates).

    Returns the same as dijkstra(): (total_distance, path) or (None, []).
    """
    if not graph.has_node(start) or not graph.has_node(goal):
        return None, []
    if start == goal:
        return 0, [start]

    goal_lat, goal_lng = graph.get_coords(goal)

    def guess(node):
        """h: straight-line km from node to the goal."""
        lat, lng = graph.get_coords(node)
        return haversine_km(lat, lng, goal_lat, goal_lng)

    distance = {start: 0}      # g values: real distance from start
    previous = {}
    visited = set()
    heap = MinHeap()
    heap.push(guess(start), start)           # priority = g + h = 0 + h

    while not heap.is_empty():
        _priority, current = heap.pop()
        if current in visited:               # old, out-of-date entry
            continue
        visited.add(current)

        if current == goal:
            break

        for neighbor, weight in graph.neighbors(current):
            if neighbor in visited:
                continue
            new_dist = distance[current] + weight
            if neighbor not in distance or new_dist < distance[neighbor]:
                distance[neighbor] = new_dist
                previous[neighbor] = current
                heap.push(new_dist + guess(neighbor), neighbor)

    if goal not in visited:
        return None, []

    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()
    return distance[goal], path

def nearest_node(graph, lat, lng):
    """Return the id of the graph node closest to a GPS point (straight line).

    The database stores ambulances and emergencies as latitude/longitude, but
    Dijkstra works on graph nodes. This converts a GPS point to a node.
    Returns None if the graph has no nodes.
    """
    best_node = None
    best_km = None
    for node_id in graph.nodes():
        node_lat, node_lng = graph.get_coords(node_id)
        km = haversine_km(lat, lng, node_lat, node_lng)
        if best_km is None or km < best_km:
            best_node, best_km = node_id, km
    return best_node


def find_nearest_ambulance(graph, emergency_node, ambulances):
    """Pick the AVAILABLE ambulance with the shortest ROAD distance to the emergency.

    ambulances: list of dicts, for example
        {"ambulance_id": 1, "node": "GPO", "status": "available"}
    (The routing module builds this list from the database. This function
    itself never touches the database.)

    Returns {"ambulance_id": ..., "distance": km, "path": [nodes]}
    or None if no available ambulance can reach the emergency.
    """
    best = None
    best_distance = None
    for ambulance in ambulances:
        # Only available ambulances can be sent.
        if ambulance.get("status") != "available":
            continue

        # The ambulance DRIVES FROM its own node TO the emergency, so that
        # is the direction used (this matters for one-way roads).
        distance, path = dijkstra(graph, ambulance.get("node"), emergency_node)
        if distance is None:              # cannot reach the emergency
            continue

        if best is None or distance < best_distance:
            best_distance = distance
            best = {
                "ambulance_id": ambulance.get("ambulance_id"),
                "distance": round(distance, 2),   # round away float noise
                "path": path,
            }
    return best

# ======================================================================
# Test block.  Run from the backend folder:
#     python -m algorithms.dijkstra
# ======================================================================
def _check(name, condition):
    print(f"  {'PASS' if condition else 'FAIL'}  {name}")


if __name__ == "__main__":
    from algorithms.graph import build_sample_graph

    print("=== Test 1: MinHeap gives smallest first ===")
    h = MinHeap()
    for p in [5, 1, 4, 2, 3, 0]:
        h.push(p, f"item{p}")
    order = []
    while not h.is_empty():
        order.append(h.pop()[0])
    print("  Pop order:", order)
    _check("sorted ascending", order == [0, 1, 2, 3, 4, 5])

    g = build_sample_graph()

    print("\n=== Test 2: shortest path LIBERTY -> UET ===")
    dist, path = dijkstra(g, "LIBERTY", "UET")
    print("  Distance:", round(dist, 1), "km")
    print("  Path    :", " -> ".join(path))
    _check("distance is 11.7", round(dist, 1) == 11.7)

    print("\n=== Test 3: longer route MODEL -> FORT ===")
    dist, path = dijkstra(g, "MODEL", "FORT")
    print("  Distance:", round(dist, 1), "km")
    print("  Path    :", " -> ".join(path))
    _check("distance is 14.8", round(dist, 1) == 14.8)

    print("\n=== Test 4: one-way road (SHADMAN -> GPO only) ===")
    d1, p1 = dijkstra(g, "SHADMAN", "GPO")
    d2, p2 = dijkstra(g, "GPO", "SHADMAN")
    print("  SHADMAN -> GPO:", round(d1, 1), "km via", " -> ".join(p1))
    print("  GPO -> SHADMAN:", round(d2, 1), "km via", " -> ".join(p2))
    _check("forward uses the flyover (3.2)", round(d1, 1) == 3.2 and p1 == ["SHADMAN", "GPO"])
    _check("reverse must go around (4.6)", round(d2, 1) == 4.6)

    print("\n=== Test 5: unreachable destination ===")
    result = dijkstra(g, "LIBERTY", "ISLAND")
    print("  LIBERTY -> ISLAND:", result)
    _check("returns (None, [])", result == (None, []))

    print("\n=== Test 6: invalid and special inputs ===")
    _check("unknown start -> (None, [])", dijkstra(g, "NOWHERE", "UET") == (None, []))
    _check("unknown goal  -> (None, [])", dijkstra(g, "UET", "NOWHERE") == (None, []))
    _check("start == goal -> (0, [node])", dijkstra(g, "GPO", "GPO") == (0, ["GPO"]))
    
    
    print("\n=== Test 7: A* gives the same answer as Dijkstra ===")
    d, p = astar(g, "LIBERTY", "UET")
    print("  A* LIBERTY -> UET:", round(d, 1), "km via", " -> ".join(p))
    _check("A* distance is 11.7", round(d, 1) == 11.7)

    def round_or_none(value):          # keeps None as None
        return None if value is None else round(value, 6)

    mismatches = 0
    pairs = 0
    for a in g.nodes():
        for b in g.nodes():
            pairs += 1
            if round_or_none(dijkstra(g, a, b)[0]) != round_or_none(astar(g, a, b)[0]):
                mismatches += 1
    print(f"  Compared {pairs} start/goal pairs, mismatches: {mismatches}")
    _check("A* matches Dijkstra on every pair", mismatches == 0)
    _check("A* unreachable -> (None, [])", astar(g, "LIBERTY", "ISLAND") == (None, []))
    _check("A* unknown node -> (None, [])", astar(g, "NOWHERE", "UET") == (None, []))
    
    
    print("\n=== Test 8: nearest available ambulance ===")
    fleet = [
        {"ambulance_id": 1, "node": "MODEL",  "status": "available"},
        {"ambulance_id": 2, "node": "JAIL",   "status": "busy"},        # closest, but busy
        {"ambulance_id": 3, "node": "GPO",    "status": "available"},
        {"ambulance_id": 4, "node": "ISLAND", "status": "available"},   # no road to the city
    ]
    best = find_nearest_ambulance(g, "SHADMAN", fleet)
    print("  Emergency at SHADMAN ->", best)
    _check("ambulance 3 is chosen", best["ambulance_id"] == 3)
    _check("distance is 4.6 km (one-way road respected)", round(best["distance"], 1) == 4.6)
    _check("busy ambulance is ignored", best["ambulance_id"] != 2)

    offline_fleet = [{"ambulance_id": 5, "node": "GPO", "status": "offline"}]
    _check("no available ambulance -> None", find_nearest_ambulance(g, "SHADMAN", offline_fleet) is None)
    _check("empty fleet -> None", find_nearest_ambulance(g, "SHADMAN", []) is None)

    print("\n=== Test 9: GPS point to nearest node ===")
    print("  (31.5781, 74.3558) ->", nearest_node(g, 31.5781, 74.3558))
    print("  (31.5125, 74.3425) ->", nearest_node(g, 31.5125, 74.3425))
    _check("point near UET gives UET", nearest_node(g, 31.5781, 74.3558) == "UET")
    _check("point near Liberty gives LIBERTY", nearest_node(g, 31.5125, 74.3425) == "LIBERTY")