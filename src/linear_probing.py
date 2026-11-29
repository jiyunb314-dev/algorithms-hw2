"""선형 탐지(linear probing) 해시 테이블 (SPEC.md 3.2절, 과제).

HashTable 과 같은 인터페이스를 가진다. 단축기에 그대로 바꿔 끼울 수 있다.

- 해시 함수: HashTable 과 같은 호너 해시
- 충돌 처리: 자리가 차 있으면 i+1, i+2, ... 칸을 본다. 마지막 칸 다음은 0번 칸.
- 지우기: 칸을 비우지 않고 '지운 자리' 표시를 남긴다.
  비우면 그 뒤로 밀려난 키를 찾다가 빈 칸에서 멈춰 버린다.
- 탐색은 빈 칸을 만나거나 M 칸을 다 보면 멈춘다. 가득 찬 테이블에서도 끝난다.
- 크기 조정: 넣기 전에 (키 수 + 지운 자리 수 + 1)/M 이 max_load 를 넘으면 다시 짓는다.
  max_load=None 이면 크기를 바꾸지 않고, 빈 칸이 없으면 OverflowError.
"""

from hash_table import check_key, check_options, horner, next_prime


class _Deleted:
    """지운 자리 표시. 하나만 만들어 쓴다."""

    __slots__ = ()

    def __repr__(self):
        return "DELETED"


DELETED = _Deleted()


class _Entry:
    __slots__ = ("key", "value")

    def __init__(self, key, value):
        self.key = key
        self.value = value


class LinearProbingTable:
    """선형 탐지 해시 테이블. 키는 문자열."""

    def __init__(self, capacity=11, max_load=0.5):
        check_options(capacity, max_load)
        self._m = capacity
        self._max_load = max_load
        self._slots = [None] * capacity  # None: 빈 칸, DELETED: 지운 자리, _Entry: 키
        self._size = 0      # 들어 있는 키 수
        self._deleted = 0   # 지운 자리 수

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
        """key 의 원래 자리 (호너 해시값)."""
        check_key(key)
        return horner(key, self._m)

    # ---- 기본 연산 -------------------------------------------------------
    def put(self, key, value):
        found, free, _ = self._search(key)
        if found >= 0:
            self._slots[found].value = value
            return
        if self._max_load is not None and \
                (self._size + self._deleted + 1) / self._m > self._max_load:
            self._rebuild()
            found, free, _ = self._search(key)
        if free < 0:
            raise OverflowError("테이블이 가득 찼습니다 (M=%d)" % self._m)
        if self._slots[free] is DELETED:
            self._deleted -= 1
        self._slots[free] = _Entry(key, value)
        self._size += 1

    def get(self, key):
        found, _, _ = self._search(key)
        if found < 0:
            raise KeyError(key)
        return self._slots[found].value

    def __contains__(self, key):
        if not isinstance(key, str):
            return False
        return self._search(key)[0] >= 0

    def remove(self, key):
        found, _, _ = self._search(key)
        if found < 0:
            raise KeyError(key)
        value = self._slots[found].value
        self._slots[found] = DELETED
        self._size -= 1
        self._deleted += 1
        return value

    def items(self):
        for slot in self._slots:
            if slot is not None and slot is not DELETED:
                yield slot.key, slot.value

    # ---- 실험과 화면용 ------------------------------------------------------
    def probe_count(self, key):
        """key 를 찾을 때 들여다본 칸 수. 멈춘 빈 칸도 센다 (빈 칸을 봐야 멈춘다)."""
        return self._search(key)[2]

    def probe_path(self, key):
        """key 를 찾으며 들여다본 칸 번호들, 원래 자리부터 순서대로."""
        start = self.index_of(key)
        n = self.probe_count(key)
        return [(start + k) % self._m for k in range(n)]

    def slot(self, i):
        """i 번 칸의 상태: None(빈 칸), DELETED, 또는 (key, value)."""
        s = self._slots[i]
        if s is None or s is DELETED:
            return s
        return (s.key, s.value)

    def clusters(self):
        """차 있는 칸(키 또는 지운 자리)이 이어진 덩어리들의 길이 목록. 원형으로 본다."""
        m = self._m
        used = [s is not None for s in self._slots]
        if all(used):
            return [m]
        # 빈 칸 하나에서 시작해 한 바퀴 돈다
        start = used.index(False)
        out = []
        run = 0
        for k in range(1, m + 1):
            if used[(start + k) % m]:
                run += 1
            elif run:
                out.append(run)
                run = 0
        return out

    # ---- 내부 --------------------------------------------------------------
    def _search(self, key):
        """(찾은 칸 또는 -1, 넣을 수 있는 칸 또는 -1, 들여다본 칸 수)."""
        i = self.index_of(key)
        first_free = -1
        probes = 0
        for _ in range(self._m):
            probes += 1
            s = self._slots[i]
            if s is None:
                if first_free < 0:
                    first_free = i
                return -1, first_free, probes
            if s is DELETED:
                if first_free < 0:
                    first_free = i
            elif s.key == key:
                return i, -1, probes
            i = (i + 1) % self._m
        # M 칸을 다 봤다: 빈 칸이 없는 테이블
        return -1, first_free, probes

    def _rebuild(self):
        """지운 자리를 치우고, 필요하면 2M 이상의 소수 크기로 늘려 다시 넣는다."""
        if (self._size + 1) / self._m > self._max_load / 2:
            new_m = next_prime(2 * self._m)
        else:
            new_m = self._m
        old = self._slots
        self._m = new_m
        self._slots = [None] * new_m
        self._size = 0
        self._deleted = 0
        for s in old:
            if s is not None and s is not DELETED:
                i = horner(s.key, new_m)
                while self._slots[i] is not None:
                    i = (i + 1) % new_m
                self._slots[i] = s
                self._size += 1
