# 구현 계획

SPEC.md를 바탕으로 한 단계별 구현 계획입니다.
에이전트 초안을 읽고 고쳤습니다. 고친 곳은 맨 아래와 이슈 #3 댓글에 있습니다.

## 1. 테스트 먼저 (`tests/`)

- SPEC.md 6절의 경계 사례를 `unittest` 로 옮긴다.
  - `tests/test_hash_table.py`: 6절 7~15
  - `tests/test_shortener.py`: 6절 16~29
- 이 시점에 `make test` 가 실패하는 것은 정상이다. 빠진 사례는 직접 더한다.
- 구현하는 동안 **테스트는 고치지 않는다.** 실패하면 코드를 고친다.

## 2. 해시 테이블 (`src/hash_table.py`)

- `horner(key, m)`: 글자마다 `h = (31 * h + ord(c)) % m`
- `Node`: `key`, `value`, `next`
- `HashTable(capacity=11, max_load=1.0)`
  - 칸 배열 `[None] * capacity`, 칸마다 연결 리스트의 머리
  - `put`(있으면 교체, 없으면 끝에 붙임), `get`, `remove`, `__contains__`, `__len__`, `items`, `chain(i)`
  - 넣은 뒤 `n/M > max_load` 면 `next_prime(2M)` 으로 늘리고 다시 넣는다. `max_load=None` 이면 늘리지 않는다.
- 여기까지 `make test` 의 `test_hash_table` 이 통과해야 다음으로 간다.

## 3. 단축기 (`src/shortener.py`)

- `normalize_url(url)`: SPEC 4절의 규칙대로 검사하고 앞뒤 공백을 자른 URL을 돌려준다.
- `Shortener(table=None)`
  - `self._table`: URL → 코드. 직접 만든 `HashTable` (나중에 선형 탐지로 바꿔 끼움)
  - `self._urls`: 코드 → URL. **파이썬 리스트**, 인덱스가 일련번호
  - `shorten(url)`: 테이블에 있으면 그 코드. 없으면 `n = len(self._urls)`, `code = encode(n)`
  - `expand(code)`: `n = decode(code)`, `encode(n) == code` 이고 `n < len(self._urls)` 일 때만 `self._urls[n]`, 아니면 `KeyError`

## 4. 웹 서버 (`src/server.py`) — 7단계

- `http.server` 만. 경로는 `if/elif` 로 나눈다.
- `GET /`, `POST /shorten`, `GET /r/<code>`, `GET /table`
- 짧은 링크 주소는 `X-Forwarded-Host` → `Host` 순서로 본다.

## 5. 확인

- 단계마다 `make test`, `git diff` 를 읽고 커밋
- `grep -n "dict\|set(\|hash(" src/*.py` 로 규칙 위반 확인

## 초안에서 고친 것

- `code_to_url = {}`(dict) → 일련번호 리스트. SPEC 3.1에서 `src/` 전체에 dict를 쓰지 않기로 했다.
  코드가 일련번호라서 리스트 인덱스로 O(1)에 찾을 수 있다.
- 코드를 `encode(_hash(url))` 로 만들기 → 일련번호. 해시값은 M보다 작아서 서로 다른 URL이 같은 코드를 받는다.
  (M=11이면 12번째 URL부터는 반드시 겹친다.) 테이블이 커지면 같은 URL의 해시값도 바뀐다.
- 라우팅 dict → `if/elif`.
- 테스트를 맨 마지막에 → 맨 처음으로. 구현 중에는 테스트를 고치지 않는다.
