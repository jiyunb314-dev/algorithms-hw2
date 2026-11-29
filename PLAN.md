# 구현 계획

SPEC.md를 바탕으로 한 단계별 구현 계획입니다.

## 1단계: 해시 테이블 (`src/hash_table.py`)

- `Node` 클래스: `key`, `value`, `next`
- `HashTable` 클래스
  - `__init__(capacity=11, max_load=1.0)`: 버킷 배열을 `[None] * capacity` 로 만든다.
  - `_hash(key)`: 호너 방식, 글자마다 `(31 * h + ord(c)) % capacity`
  - `put`, `get`, `remove`, `__contains__`, `__len__`, `items`
  - `_resize()`: 적재율이 `max_load` 를 넘으면 2M 이상의 소수로 늘리고 재해싱

## 2단계: 단축기 (`src/shortener.py`)

- `normalize_url(url)`: SPEC 4절의 규칙대로 검사
- `Shortener`
  - `self.table = HashTable()` : URL → 코드
  - `self.code_to_url = {}` : 코드 → URL 역방향 조회. `expand` 를 O(1)로 만들기 위해 dict를 쓴다.
  - `shorten(url)`: 이미 있으면 기존 코드 반환. 없으면 `encode(_hash(url))` 로 코드를 만든다.
    URL마다 코드가 정해지므로 같은 URL은 늘 같은 코드가 된다.
  - `expand(code)`: `code_to_url` 에서 찾고 없으면 `KeyError`

## 3단계: 웹 서버 (`src/server.py`)

- `http.server.BaseHTTPRequestHandler` 를 상속
- 라우팅은 경로 → 처리 함수 dict로 관리
- `GET /`, `POST /shorten`, `GET /r/<code>`, `GET /table`

## 4단계: 테스트

- 구현이 끝난 뒤 `tests/test_hash_table.py`, `tests/test_shortener.py` 를 작성
- `make test` 로 전체 확인
