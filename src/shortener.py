"""URL 단축기 (SPEC.md 4절).

- URL -> 코드: 직접 만든 해시 테이블 (기본은 체이닝 HashTable, 선형 탐지로 바꿔 끼울 수 있다)
- 코드 -> URL: 일련번호 리스트. 코드는 일련번호를 base62로 바꾼 것이므로
  decode(code) 가 곧 리스트의 인덱스다. 해시가 필요 없다.
- 같은 URL을 다시 넣으면 처음 받은 코드를 그대로 돌려준다.
"""

from urllib.parse import urlsplit

from base62 import decode, encode
from hash_table import HashTable

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES = ("http", "https")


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
        self._urls = []  # 일련번호 n 번째 URL. 코드 = encode(n)

    def __len__(self):
        return len(self._urls)

    @property
    def table(self):
        return self._table

    def shorten(self, url):
        url = normalize_url(url)
        if url in self._table:
            return self._table.get(url)
        n = len(self._urls)
        code = encode(n)
        self._urls.append(url)
        self._table.put(url, code)
        return code

    def expand(self, code):
        """코드에 해당하는 URL. 없는 코드면 KeyError."""
        if not isinstance(code, str):
            raise KeyError(code)
        try:
            n = decode(code)
        except ValueError:
            raise KeyError(code) from None
        # "01" 처럼 앞에 0이 붙은 코드는 발급한 적이 없다
        if n >= len(self._urls) or encode(n) != code:
            raise KeyError(code)
        return self._urls[n]
