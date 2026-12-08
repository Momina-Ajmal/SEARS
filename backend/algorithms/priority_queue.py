from datetime import datetime


class EmergencyPriorityQueue:
    """
    Priority queue implemented as a binary max-heap stored in a list.
    Order: higher severity first. If severity is equal, the older
    emergency (earlier created_at) comes first.
    Each item is a dict with at least 'severity' and 'created_at'.
    """

    def __init__(self):
        self._heap = []

    # ----- priority rule -----
    def _has_higher_priority(self, a, b):
        if a["severity"] != b["severity"]:
            return a["severity"] > b["severity"]
        return a["created_at"] < b["created_at"]

    # ----- helpers -----
    def _swap(self, i, j):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]

    def _sift_up(self, index):
        while index > 0:
            parent = (index - 1) // 2
            if self._has_higher_priority(self._heap[index], self._heap[parent]):
                self._swap(index, parent)
                index = parent
            else:
                break

    def _sift_down(self, index):
        size = len(self._heap)
        while True:
            left = 2 * index + 1
            right = 2 * index + 2
            best = index
            if left < size and self._has_higher_priority(self._heap[left], self._heap[best]):
                best = left
            if right < size and self._has_higher_priority(self._heap[right], self._heap[best]):
                best = right
            if best == index:
                break
            self._swap(index, best)
            index = best

    # ----- public methods -----
    def push(self, item):
        self._heap.append(item)
        self._sift_up(len(self._heap) - 1)

    def pop(self):
        if self.is_empty():
            raise IndexError("pop from an empty priority queue")
        top = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return top

    def peek(self):
        if self.is_empty():
            raise IndexError("peek at an empty priority queue")
        return self._heap[0]

    def is_empty(self):
        return len(self._heap) == 0

    def size(self):
        return len(self._heap)


if __name__ == "__main__":
    q = EmergencyPriorityQueue()
    q.push({"id": 1, "severity": 2, "created_at": datetime(2026, 12, 7, 10, 0)})
    q.push({"id": 2, "severity": 5, "created_at": datetime(2026, 12, 7, 10, 5)})
    q.push({"id": 3, "severity": 5, "created_at": datetime(2026, 12, 7, 10, 1)})
    q.push({"id": 4, "severity": 3, "created_at": datetime(2026, 12, 7, 9, 0)})

    print("Expected order: 3, 2, 4, 1")
    order = []
    while not q.is_empty():
        order.append(q.pop()["id"])
    print("Actual order:  ", ", ".join(str(i) for i in order))