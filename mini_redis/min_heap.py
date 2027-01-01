"""최소 힙: 가장 작은 항목을 항상 맨 위에 둔다."""


class MinHeap:
    """(expire_at, key) 같은 항목을 담고 가장 작은 것을 바로 찾는 힙.

    나무 모양을 목록 하나에 위에서 아래로, 왼쪽부터 담는다.
    i번 항목의 부모는 (i - 1) // 2번, 자식은 2 * i + 1번과 2 * i + 2번이다.
    """

    def __init__(self):
        self._items = []

    def push(self, item):
        """항목을 맨 끝에 넣고 제자리까지 올린다. O(log n)"""
        self._items.append(item)
        self._heapify_up(len(self._items) - 1)

    def pop(self):
        """가장 작은 항목을 꺼내 돌려준다. 비어 있으면 None. O(log n)"""
        if not self._items:
            return None
        self._swap(0, len(self._items) - 1)
        smallest = self._items.pop()
        self._heapify_down(0)
        return smallest

    def peek(self):
        """가장 작은 항목을 꺼내지 않고 보여 준다. 비어 있으면 None. O(1)"""
        if not self._items:
            return None
        return self._items[0]

    def size(self):
        """담긴 항목 개수를 돌려준다."""
        return len(self._items)

    def _heapify_up(self, index):
        """부모보다 작으면 부모와 자리를 바꾸며 위로 올린다."""
        while index > 0:
            parent = (index - 1) // 2
            if self._items[index] >= self._items[parent]:
                return
            self._swap(index, parent)
            index = parent

    def _heapify_down(self, index):
        """더 작은 자식이 있으면 그 자식과 자리를 바꾸며 아래로 내린다."""
        count = len(self._items)
        while True:
            smallest = index
            for child in (2 * index + 1, 2 * index + 2):
                if child < count and self._items[child] < self._items[smallest]:
                    smallest = child
            if smallest == index:
                return
            self._swap(index, smallest)
            index = smallest

    def _swap(self, a, b):
        """두 항목의 자리를 바꾼다."""
        self._items[a], self._items[b] = self._items[b], self._items[a]
