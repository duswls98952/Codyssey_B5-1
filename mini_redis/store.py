"""저장소: 자료구조 3개를 묶어 값, 사용 순서, 만료 시각, 메모리를 관리한다."""

import math
import time

from mini_redis.hash_map import HashMap
from mini_redis.linked_list import DoublyLinkedList
from mini_redis.min_heap import MinHeap


class Record:
    """키 하나의 값, 사용 순서 노드, 만료 시각을 담는다."""

    def __init__(self, value, lru_node):
        self.value = value
        self.lru_node = lru_node
        self.expire_at = None  # None이면 만료가 없다.


class Store:
    """키마다 Record를 해시맵에 담고, 사용 순서와 만료를 함께 관리한다.

    _records: 키로 Record를 찾는 해시맵. 진짜 만료 시각은 여기에 있다.
    _usage: 키를 사용 순서대로 둔 리스트. 맨 앞이 방금 사용한 키다.
    _expirations: 가장 먼저 만료될 기록을 빠르게 알려 주는 힙.

    used_memory: 모든 키와 값의 UTF-8 바이트 수를 더한 값.
    max_memory: 메모리 한도(바이트). 0이면 무제한이다.
    evicted_keys: 한도를 넘어 지운 키의 누적 개수.
    """

    def __init__(self):
        self._records = HashMap()
        self._usage = DoublyLinkedList()
        self._expirations = MinHeap()
        self.used_memory = 0
        self.max_memory = 0
        self.evicted_keys = 0

    def set(self, key, value):
        """값을 저장하고 방금 사용한 키로 만든다. 기존 만료는 없앤다.

        키와 값만으로 한도를 넘으면 아무것도 바꾸지 않고 False를 돌려준다.
        저장한 뒤 한도를 넘으면 오래 안 쓴 키부터 지운다.
        """
        new_size = _entry_size(key, value)
        if 0 < self.max_memory < new_size:
            return False

        record = self._records.get(key)
        if record is None:
            node = self._usage.insert_front(key)
            self._records.put(key, Record(value, node))
            self.used_memory += new_size
        else:
            self.used_memory += new_size - _entry_size(key, record.value)
            record.value = value
            record.expire_at = None
            self._usage.move_to_front(record.lru_node)

        self._evict()
        return True

    def get(self, key):
        """값을 돌려주고 방금 사용한 키로 만든다. 없으면 None."""
        record = self._records.get(key)
        if record is None:
            return None
        self._usage.move_to_front(record.lru_node)
        return record.value

    def delete(self, key):
        """키를 해시맵과 사용 순서에서 지운다. 지웠으면 True, 없으면 False.

        힙에 남은 기록은 remove_expired가 나중에 확인하고 버린다.
        """
        record = self._records.remove(key)
        if record is None:
            return False
        self._usage.remove_node(record.lru_node)
        self.used_memory -= _entry_size(key, record.value)
        return True

    def exists(self, key):
        """키가 있으면 True. 사용 순서는 바꾸지 않는다."""
        return self._records.contains(key)

    def size(self):
        """저장된 키 개수를 돌려준다."""
        return self._records.size()

    def keys(self):
        """모든 키를 목록으로 돌려준다."""
        return self._records.keys()

    def expire(self, key, seconds):
        """만료 시간을 건다. 키가 있으면 True, 없으면 False."""
        record = self._records.get(key)
        if record is None:
            return False
        if seconds <= 0:
            return self.delete(key)
        record.expire_at = time.monotonic() + seconds
        self._expirations.push((record.expire_at, key))
        return True

    def ttl(self, key):
        """남은 초를 올림해 돌려준다. 키가 없으면 -2, 만료가 없으면 -1."""
        record = self._records.get(key)
        if record is None:
            return -2
        if record.expire_at is None:
            return -1
        # 계산하는 사이 시간이 다 되어도 살아 있는 키는 1로 보여 준다.
        return max(1, math.ceil(record.expire_at - time.monotonic()))

    def set_max_memory(self, limit):
        """한도를 바꾸고, 이미 넘었으면 바로 지운다. 지운 키 개수를 돌려준다."""
        self.max_memory = limit
        return self._evict()

    def remove_expired(self):
        """힙의 맨 위부터 시간이 지난 기록을 꺼내 만료된 키를 지운다."""
        now = time.monotonic()
        while self._expirations.size() > 0 and self._expirations.peek()[0] <= now:
            expire_at, key = self._expirations.pop()
            record = self._records.get(key)
            # 해시맵의 시각과 다르면 옛 기록이므로 키는 그대로 둔다.
            if record is not None and record.expire_at == expire_at:
                self.delete(key)

    def _evict(self):
        """사용량이 한도 이하가 될 때까지 맨 뒤, 즉 가장 오래 안 쓴 키를 지운다."""
        count = 0
        while 0 < self.max_memory < self.used_memory:
            key = self._usage.remove_back()
            record = self._records.remove(key)
            self.used_memory -= _entry_size(key, record.value)
            count += 1
        self.evicted_keys += count
        return count


def _entry_size(key, value):
    """키와 값의 UTF-8 바이트 수를 더한다."""
    return len(key.encode("utf-8")) + len(value.encode("utf-8"))
