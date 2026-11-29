"""URL 단축기 (SPEC.md 4절).

- URL -> 코드: 직접 만든 해시 테이블 (기본은 체이닝 HashTable, 선형 탐지로 바꿔 끼울 수 있다)
- 코드 -> URL: 역방향 조회 테이블. 코드는 일련번호를 base62로 바꾼 것.
- 같은 URL을 다시 넣으면 처음 받은 코드를 그대로 돌려준다.
"""

from urllib.parse import urlsplit

from base62 import encode
from hash_table import HashTable

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES = {"http", "https"}


def normalize_url(url):
    """앞뒤 공백을 잘라 낸 URL을 돌려준다. 받을 수 없는 URL이면 ValueError.

    받는 것: http:// 또는 https:// 로 시작하고 호스트가 있는, 2048자 이하의 URL.
    대소문자나 끝의 / 는 바꾸지 않는다. 글자가 하나라도 다르면 다른 URL이다.
    """
    if not isinstance(url, str):
        raise TypeError("URL은 문자열이어야 합니다: %r" % (url,))
    url = url.strip()
    if url == "":
        raise ValueError("URL이 비어 있습니다")
    if len(url) > MAX_URL_LENGTH:
        raise ValueError("URL이 너무 깁니다 (%d자, 최대 %d자)" % (len(url), MAX_URL_LENGTH))
    for ch in url:
        if ch.isspace() or ord(ch) < 32 or ord(ch) == 127:
            raise ValueError("URL 안에 공백이나 제어 문자가 있습니다")
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        raise ValueError("URL 형식이 잘못되었습니다") from None
    if parts.scheme.lower() not in ALLOWED_SCHEMES:
        raise ValueError("http:// 또는 https:// 주소만 줄일 수 있습니다")
    if not host:
        raise ValueError("URL에 호스트가 없습니다")
    return url


class Shortener:
    """shorten(url) -> 코드, expand(코드) -> url."""

    def __init__(self, table=None):
        self._table = table if table is not None else HashTable()
        self._by_code = {}  # 코드 -> URL 역방향 조회용 dict (expand 를 O(1)로)
        self._next = 0      # 다음에 줄 일련번호

    def __len__(self):
        return self._next

    @property
    def table(self):
        return self._table

    def shorten(self, url):
        url = normalize_url(url)
        if url in self._table:
            return self._table.get(url)
        code = encode(self._next)
        self._next += 1
        self._table.put(url, code)
        self._by_code[code] = url
        return code

    def expand(self, code):
        """코드에 해당하는 URL. 없는 코드면 KeyError."""
        if code not in self._by_code:
            raise KeyError(code)
        return self._by_code[code]
