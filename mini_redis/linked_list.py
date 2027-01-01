"""이중 연결 리스트: 앞뒤로 이어진 노드의 순서를 관리한다."""


class Node:
    """데이터 하나와 앞뒤 노드의 연결을 담는다."""

    def __init__(self, data):
        self.prev = None
        self.next = None
        self.data = data


class DoublyLinkedList:
    """양 끝에 빈 노드 head와 tail을 둔 이중 연결 리스트.

    진짜 노드는 항상 head와 tail 사이에 있어서 앞뒤 노드가 반드시 있다.
    모든 삽입, 삭제, 이동은 노드 몇 개의 연결만 바꾸므로 O(1)이다.
    """

    def __init__(self):
        self.head = Node(None)
        self.tail = Node(None)
        self.head.next = self.tail
        self.tail.prev = self.head

    def insert_front(self, data):
        """맨 앞에 새 노드를 넣고 그 노드를 돌려준다. O(1)"""
        node = Node(data)
        self._link_after(self.head, node)
        return node

    def insert_back(self, data):
        """맨 뒤에 새 노드를 넣고 그 노드를 돌려준다. O(1)"""
        node = Node(data)
        self._link_after(self.tail.prev, node)
        return node

    def remove_front(self):
        """맨 앞 노드를 빼고 data를 돌려준다. 비어 있으면 None. O(1)"""
        if self.head.next is self.tail:
            return None
        return self.remove_node(self.head.next)

    def remove_back(self):
        """맨 뒤 노드를 빼고 data를 돌려준다. 비어 있으면 None. O(1)"""
        if self.tail.prev is self.head:
            return None
        return self.remove_node(self.tail.prev)

    def remove_node(self, node):
        """이 리스트에 있는 노드를 빼고 data를 돌려준다. O(1)"""
        node.prev.next = node.next
        node.next.prev = node.prev
        # 빠진 노드가 옛 이웃을 계속 가리키지 않게 연결을 끊는다.
        node.prev = None
        node.next = None
        return node.data

    def move_to_front(self, node):
        """이 리스트에 있는 노드를 맨 앞으로 옮긴다. O(1)"""
        self.remove_node(node)
        self._link_after(self.head, node)

    def _link_after(self, left, node):
        """left 바로 뒤에 node를 이어 넣는다. O(1)"""
        right = left.next
        node.prev = left
        node.next = right
        left.next = node
        right.prev = node
