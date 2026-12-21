"""
graph.py  --  Task 3 (Graph and Dijkstra), file 1 of 2
=======================================================
A Graph class built with an ADJACENCY LIST, written from scratch.

Meaning of the words:
  * node  = a point on the road network (junction / chowk / landmark)
  * edge  = a road joining two nodes
  * weight = road distance in kilometres (always a positive number)

This file is PURE ALGORITHMS: no database, no FastAPI, no external libraries.
Other modules (dijkstra.py, ambulance routing, dispatch) import it like this:

    from algorithms.graph import Graph, build_sample_graph
"""
import math

class Graph:
    """Road network stored as an adjacency list.

    Two dictionaries are used:
        self._coords : node_id -> (lat, lng)
        self._adj    : node_id -> list of (neighbor_id, weight)

    Example of self._adj for a small network:
        {"A": [("B", 2.0), ("C", 5.0)],
         "B": [("A", 2.0)],
         "C": [("A", 5.0)]}
    """

    def __init__(self):
        self._coords = {}   # stores latitude/longitude of every node
        self._adj = {}      # stores the connections (the adjacency list)

    # ------------------------------------------------------------------
    # Adding nodes
    # ------------------------------------------------------------------
    def add_node(self, node_id, lat, lng):
        """Add one node (junction) with its GPS position.

        Raises ValueError if the node already exists or the coordinates
        are not valid GPS values.
        """
        if node_id in self._coords:
            raise ValueError(f"Duplicate node: {node_id!r} already exists")
        if not self._is_number(lat) or not -90 <= lat <= 90:
            raise ValueError(f"Invalid latitude for {node_id!r}: {lat!r}")
        if not self._is_number(lng) or not -180 <= lng <= 180:
            raise ValueError(f"Invalid longitude for {node_id!r}: {lng!r}")

        self._coords[node_id] = (lat, lng)
        self._adj[node_id] = []          # a new node starts with no roads

    # ------------------------------------------------------------------
    # Adding edges (roads)
    # ------------------------------------------------------------------
    def add_edge(self, a, b, weight, bidirectional=True):
        """Add a road from node a to node b.

        bidirectional=True  -> two-way road  (a to b AND b to a)
        bidirectional=False -> one-way road  (a to b only)

        Raises ValueError for an invalid edge:
          * a or b is not a known node
          * a == b (a road cannot start and end at the same node)
          * weight is not a positive finite number
        If the same road is added again, its weight is replaced (no duplicates).
        """
        if a not in self._coords:
            raise ValueError(f"Unknown node: {a!r} (add it with add_node first)")
        if b not in self._coords:
            raise ValueError(f"Unknown node: {b!r} (add it with add_node first)")
        if a == b:
            raise ValueError(f"Invalid edge: {a!r} cannot connect to itself")
        # "weight > 0" is False for NaN too; the upper limit rejects infinity.
        if not self._is_number(weight) or not 0 < weight < float("inf"):
            raise ValueError(f"Invalid weight {weight!r}: must be a positive number")

        self._set_edge(a, b, weight)
        if bidirectional:
            self._set_edge(b, a, weight)

    def _set_edge(self, src, dst, weight):
        """Helper: store one directed edge src -> dst.
        If it already exists, update its weight instead of adding a copy."""
        edges = self._adj[src]
        for i, (neighbor, _old_weight) in enumerate(edges):
            if neighbor == dst:
                edges[i] = (dst, weight)     # replace old weight
                return
        edges.append((dst, weight))          # brand-new edge

    # ------------------------------------------------------------------
    # Reading the graph
    # ------------------------------------------------------------------
    def neighbors(self, node_id):
        """Return a list of (neighbor_id, weight) pairs for node_id.

        A COPY of the list is returned, so outside code cannot
        accidentally damage the graph. Raises ValueError for unknown nodes.
        """
        if node_id not in self._adj:
            raise ValueError(f"Unknown node: {node_id!r}")
        return list(self._adj[node_id])

    def has_node(self, node_id):
        """True if node_id exists in the graph (Dijkstra uses this to
        check start and goal)."""
        return node_id in self._coords

    def get_coords(self, node_id):
        """Return (lat, lng) of a node. Raises ValueError if unknown."""
        if node_id not in self._coords:
            raise ValueError(f"Unknown node: {node_id!r}")
        return self._coords[node_id]

    def nodes(self):
        """Return a list of all node ids."""
        return list(self._coords)

    def __len__(self):
        """len(graph) = number of nodes."""
        return len(self._coords)

    # ------------------------------------------------------------------
    @staticmethod
    def _is_number(value):
        """True for int/float (but not True/False)."""
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    
    
def haversine_km(lat1, lng1, lat2, lng2):
    """Straight-line ("as the crow flies") distance in km between two GPS points.

    Uses the haversine formula. 6371 km is the average radius of the Earth.
    A* uses this as its guess ("heuristic") of the remaining distance.
    """
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (math.sin(d_phi / 2) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2)
    return 2 * earth_radius_km * math.asin(math.sqrt(a))


# ======================================================================
# Sample city road network (13 nodes) -- used for testing
# Approximate Lahore landmarks. Weights are road distances in km.
# ======================================================================
SAMPLE_NODES = [
    # (node_id,   lat,      lng)
    ("LIBERTY",  31.5120, 74.3430),   # Liberty Market
    ("KALMA",    31.5040, 74.3310),   # Kalma Chowk
    ("MODEL",    31.4840, 74.3230),   # Model Town
    ("GPO",      31.5600, 74.3330),   # GPO Chowk, Mall Road
    ("DATA",     31.5790, 74.3070),   # Data Darbar
    ("FORT",     31.5880, 74.3150),   # Lahore Fort
    ("JAIL",     31.5340, 74.3380),   # Jail Road
    ("SHADMAN",  31.5370, 74.3320),   # Shadman Chowk
    ("UET",      31.5780, 74.3560),   # UET Lahore
    ("RAILWAY",  31.5760, 74.3350),   # Railway Station
    ("WAHDAT",   31.5200, 74.3150),   # Wahdat Road
    ("MUSLIM",   31.5260, 74.3260),   # Muslim Town
    ("ISLAND",   31.4700, 74.2700),   # Johar Town: NO roads (for the unreachable test)
]

SAMPLE_ROADS = [
    # (a,        b,         km)   two-way roads
    ("LIBERTY", "KALMA",    1.8),
    ("LIBERTY", "JAIL",     3.1),
    ("LIBERTY", "MUSLIM",   2.9),
    ("KALMA",   "MODEL",    3.0),
    ("KALMA",   "MUSLIM",   3.2),
    ("MODEL",   "WAHDAT",   5.2),
    ("JAIL",    "SHADMAN",  0.9),
    ("JAIL",    "GPO",      3.7),
    ("SHADMAN", "MUSLIM",   1.7),
    ("MUSLIM",  "WAHDAT",   1.6),
    ("GPO",     "RAILWAY",  2.3),
    ("GPO",     "DATA",     4.1),
    ("RAILWAY", "UET",      2.6),
    ("RAILWAY", "FORT",     3.0),
    ("DATA",    "FORT",     1.6),
    ("WAHDAT",  "DATA",     8.0),
]

# One-way roads: you can drive a -> b but NOT b -> a
SAMPLE_ONE_WAY_ROADS = [
    ("SHADMAN", "GPO",      3.2),    # one-way flyover towards Mall Road
]


def build_sample_graph():
    """Build and return the sample city road network."""
    g = Graph()
    for node_id, lat, lng in SAMPLE_NODES:
        g.add_node(node_id, lat, lng)
    for a, b, km in SAMPLE_ROADS:
        g.add_edge(a, b, km)                          # two-way
    for a, b, km in SAMPLE_ONE_WAY_ROADS:
        g.add_edge(a, b, km, bidirectional=False)     # one-way
    return g


# ======================================================================
# Test block:  python algorithms/graph.py
# ======================================================================
def _expect_error(description, func, *args, **kwargs):
    """Helper for tests: the call MUST raise ValueError."""
    try:
        func(*args, **kwargs)
    except ValueError as err:
        print(f"  PASS  {description}  ->  {err}")
    else:
        print(f"  FAIL  {description}  (no error was raised)")


if __name__ == "__main__":
    g = build_sample_graph()

    print("=== Test 1: sample graph ===")
    print("Number of nodes:", len(g))
    print("Neighbors of SHADMAN:", g.neighbors("SHADMAN"))
    print("Coordinates of UET:", g.get_coords("UET"))

    print("\n=== Test 2: two-way vs one-way roads ===")
    print("LIBERTY->KALMA exists:", ("KALMA", 1.8) in g.neighbors("LIBERTY"))
    print("KALMA->LIBERTY exists:", ("LIBERTY", 1.8) in g.neighbors("KALMA"))
    print("SHADMAN->GPO exists  :", ("GPO", 3.2) in g.neighbors("SHADMAN"))
    print("GPO->SHADMAN exists  :", ("SHADMAN", 3.2) in g.neighbors("GPO"),
          "(one-way, so False is correct)")

    print("\n=== Test 3: isolated node ===")
    print("Neighbors of ISLAND:", g.neighbors("ISLAND"))

    print("\n=== Test 4: invalid input must be rejected ===")
    _expect_error("duplicate node", g.add_node, "GPO", 31.0, 74.0)
    _expect_error("bad latitude", g.add_node, "X1", 123.0, 74.0)
    _expect_error("edge to unknown node", g.add_edge, "GPO", "NOWHERE", 1.0)
    _expect_error("zero weight", g.add_edge, "GPO", "UET", 0)
    _expect_error("negative weight", g.add_edge, "GPO", "UET", -2)
    _expect_error("text weight", g.add_edge, "GPO", "UET", "far")
    _expect_error("self-loop", g.add_edge, "GPO", "GPO", 1.0)
    _expect_error("neighbors of unknown node", g.neighbors, "NOWHERE")

    print("\n=== Test 5: re-adding a road updates the weight (no duplicate) ===")
    g.add_edge("LIBERTY", "KALMA", 2.0)
    print("LIBERTY neighbors:", g.neighbors("LIBERTY"))
    
    print("\n=== Test 6: haversine straight-line distance ===")
    lat1, lng1 = g.get_coords("LIBERTY")
    lat2, lng2 = g.get_coords("KALMA")
    straight = haversine_km(lat1, lng1, lat2, lng2)
    print("  LIBERTY to KALMA straight line:", round(straight, 2), "km")
    print("  Same point:", haversine_km(lat1, lng1, lat1, lng1), "km")
    print("  PASS  about 1.44 km" if abs(straight - 1.44) < 0.01 else "  FAIL  wrong distance")
    print("  PASS  symmetric" if abs(straight - haversine_km(lat2, lng2, lat1, lng1)) < 1e-9
          else "  FAIL  not symmetric")