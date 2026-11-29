"""개별 체이닝 해시 테이블 (SPEC.md 3절).

- 해시 함수: 호너 방식. 글자마다 h <- (31 * h + 글자 코드) mod M
- 충돌 처리: 칸마다 단일 연결 리스트. 새 노드는 리스트 끝에 붙인다.
- 크기 조정: 넣은 뒤 적재율 n/M 이 max_load 를 넘으면 2M 이상인 가장 작은 소수로 늘린다.
  max_load=None 이면 크기를 바꾸지 않는다 (6단계 실험용).
- 파이썬 내장 해시 테이블과 내장 해시 함수는 쓰지 않는다.
"""

R = 31  # 호너 해시의 밑


def horner(key, m):
    """호너 해시. 글자마다 나머지를 구해 값이 m 보다 커지지 않게 한다."""
    h = 0
    for ch in key:
        h = (R * h + ord(ch)) % m
    return h


def horner_steps(key, m):
    """/table 화면용 계산 근거. (글자, 글자 코드, 이전 h, 새 h) 의 목록."""
    steps = []
    h = 0
    for ch in key:
        new_h = (R * h + ord(ch)) % m
        steps.append((ch, ord(ch), h, new_h))
        h = new_h
    return steps


def is_prime(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def next_prime(n):
    """n 이상인 가장 작은 소수."""
    while not is_prime(n):
        n += 1
    return n


def check_key(key):
    if not isinstance(key, str):
        raise TypeError("키는 문자열이어야 합니다: %r" % (key,))


def check_options(capacity, max_load):
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
        raise ValueError("capacity 는 1 이상의 정수여야 합니다: %r" % (capacity,))
    if max_load is not None and not max_load > 0:
        raise ValueError("max_load 는 양수이거나 None 이어야 합니다: %r" % (max_load,))


class Node:
    """연결 리스트의 노드 하나."""

    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, next=None):
        self.key = key
        self.value = value
        self.next = next


class HashTable:
    """개별 체이닝 해시 테이블. 키는 문자열."""

    def __init__(self, capacity=11, max_load=1.0):
        check_options(capacity, max_load)
        self._m = capacity
        self._max_load = max_load
        self._heads = [None] * capacity
        self._size = 0

    # ---- 크기 ----------------------------------------------------------
    def __len__(self):
        return self._size

    @property
    def capacity(self):
        return self._m

    @property
    def max_load(self):
        return self._max_load

    def load_factor(self):
        return self._size / self._m

    def index_of(self, key):
        """key 가 들어갈 칸 번호 (호너 해시값)."""
        check_key(key)
        return horner(key, self._m)

    # ---- 기본 연산 -------------------------------------------------------
    def put(self, key, value):
        """key 가 있으면 값을 바꾸고, 없으면 그 칸 리스트의 끝에 붙인다."""
        i = self.index_of(key)
        node = self._heads[i]
        if node is None:
            self._heads[i] = Node(key, value)
        else:
            while True:
                if node.key == key:
                    node.value = value
                    return
                if node.next is None:
                    break
                node = node.next
            node.next = Node(key, value)
        self._size += 1
        if self._max_load is not None and self._size / self._m > self._max_load:
            self._resize(next_prime(2 * self._m))

    def get(self, key):
        """key 의 값. 없으면 KeyError."""
        node = self._find(key)
        if node is None:
            raise KeyError(key)
        return node.value

    def __contains__(self, key):
        if not isinstance(key, str):
            return False
        return self._find(key) is not None

    def remove(self, key):
        """key 를 지우고 그 값을 돌려준다. 없으면 KeyError."""
        i = self.index_of(key)
        prev = None
        node = self._heads[i]
        while node is not None:
            if node.key == key:
                if prev is None:
                    self._heads[i] = node.next
                else:
                    prev.next = node.next
                self._size -= 1
                return node.value
            prev = node
            node = node.next
        raise KeyError(key)

    def items(self):
        """(key, value) 를 칸 순서, 리스트 순서대로."""
        for head in self._heads:
            node = head
            while node is not None:
                yield node.key, node.value
                node = node.next

    # ---- 실험과 화면용 ------------------------------------------------------
    def probe_count(self, key):
        """key 를 찾을 때 비교한 노드 수.

        성공: 리스트에서 key 가 몇 번째 노드인지 (1부터).
        실패: 그 칸 리스트의 길이. 빈 칸이면 0 (비교할 노드가 없다).
        """
        i = self.index_of(key)
        count = 0
        node = self._heads[i]
        while node is not None:
            count += 1
            if node.key == key:
                return count
            node = node.next
        return count

    def chain(self, i):
        """i 번 칸의 연결 리스트를 (key, value) 목록으로."""
        out = []
        node = self._heads[i]
        while node is not None:
            out.append((node.key, node.value))
            node = node.next
        return out

    # ---- 내부 --------------------------------------------------------------
    def _find(self, key):
        node = self._heads[self.index_of(key)]
        while node is not None:
            if node.key == key:
                return node
            node = node.next
        return None

    def _resize(self, new_m):
        old_heads = self._heads
        self._m = new_m
        self._heads = [None] * new_m
        tails = [None] * new_m
        # 옛 칸 순서, 리스트 순서대로 옮겨서 같은 칸 안의 넣은 순서를 지킨다
        for head in old_heads:
            node = head
            while node is not None:
                nxt = node.next
                node.next = None
                i = horner(node.key, new_m)
                if tails[i] is None:
                    self._heads[i] = node
                else:
                    tails[i].next = node
                tails[i] = node
                node = nxt
