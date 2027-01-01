"""체이닝 해시맵: 키로 칸 번호를 계산해 값을 빠르게 찾는다."""

from mini_redis.linked_list import DoublyLinkedList

INITIAL_BUCKETS = 8
MAX_LOAD_FACTOR = 0.75
HASH_MULTIPLIER = 31
HASH_LIMIT = 2 ** 32


class Entry:
    """키와 값을 한 묶음으로 담는다. 리스트 노드의 data에 들어간다."""

    def __init__(self, key, value):
        self.key = key
        self.value = value


class HashMap:
    """칸(버킷)마다 이중 연결 리스트를 둔 해시맵.

    같은 칸에 배정된 키들은 그 칸의 리스트에 이어서 담는다(체이닝).
    """

    def __init__(self):
        self._buckets = self._make_buckets(INITIAL_BUCKETS)
        self._size = 0

    def put(self, key, value):
        """키와 값을 저장한다. 이미 있는 키면 값만 바꾼다."""
        node = self._find_node(key)
        if node is not None:
            node.data.value = value
            return
        self._bucket_of(key).insert_back(Entry(key, value))
        self._size += 1
        if self._size / len(self._buckets) > MAX_LOAD_FACTOR:
            self._resize()

    def get(self, key):
        """키의 값을 돌려준다. 없으면 None."""
        node = self._find_node(key)
        if node is None:
            return None
        return node.data.value

    def remove(self, key):
        """키를 지우고 그 값을 돌려준다. 없으면 None."""
        node = self._find_node(key)
        if node is None:
            return None
        self._bucket_of(key).remove_node(node)
        self._size -= 1
        return node.data.value

    def contains(self, key):
        """키가 있으면 True, 없으면 False."""
        return self._find_node(key) is not None

    def keys(self):
        """모든 키를 목록으로 돌려준다. 순서는 정해져 있지 않다."""
        result = []
        for bucket in self._buckets:
            node = bucket.head.next
            while node is not bucket.tail:
                result.append(node.data.key)
                node = node.next
        return result

    def size(self):
        """저장된 키 개수를 돌려준다."""
        return self._size

    def _hash(self, key):
        """키의 UTF-8 바이트마다 31을 곱하고 더해 숫자 하나로 만든다."""
        result = 0
        for byte in key.encode("utf-8"):
            result = (result * HASH_MULTIPLIER + byte) % HASH_LIMIT
        return result

    def _bucket_of(self, key):
        """키가 들어갈 칸을 돌려준다. 칸 번호는 해시값을 칸 수로 나눈 나머지다."""
        return self._buckets[self._hash(key) % len(self._buckets)]

    def _find_node(self, key):
        """키가 배정된 칸 하나만 살펴 노드를 찾는다. 없으면 None."""
        bucket = self._bucket_of(key)
        node = bucket.head.next
        while node is not bucket.tail:
            if node.data.key == key:
                return node
            node = node.next
        return None

    def _resize(self):
        """칸을 2배로 늘리고 모든 키를 새 칸 번호에 맞게 옮긴다."""
        old_buckets = self._buckets
        self._buckets = self._make_buckets(len(old_buckets) * 2)
        for bucket in old_buckets:
            entry = bucket.remove_front()
            while entry is not None:
                self._bucket_of(entry.key).insert_back(entry)
                entry = bucket.remove_front()

    def _make_buckets(self, count):
        """빈 리스트가 하나씩 든 칸을 count개 만든다."""
        return [DoublyLinkedList() for _ in range(count)]
