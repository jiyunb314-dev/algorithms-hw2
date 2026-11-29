"""base62 인코딩.

encode(n): 0 이상의 정수 n을 0-9, a-z, A-Z 순서의 62진법 문자열로 바꾼다.
decode(s): encode의 역변환.

SPEC.md 2절을 따른다.
"""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)  # 62


def encode(n):
    """0 이상의 정수를 base62 문자열로 바꾼다. encode(0) == "0"."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("encode()는 정수만 받습니다: %r" % (n,))
    if n < 0:
        raise ValueError("음수는 인코딩할 수 없습니다: %d" % n)
    if n == 0:
        return ALPHABET[0]
    digits = []
    while n > 0:
        n, r = divmod(n, BASE)
        digits.append(ALPHABET[r])
    # 나머지를 아래에서 위로 읽는다
    digits.reverse()
    return "".join(digits)


def _digit_value(ch):
    """글자 하나의 값(0~61). base62 글자가 아니면 -1."""
    if "0" <= ch <= "9":
        return ord(ch) - ord("0")
    if "a" <= ch <= "z":
        return ord(ch) - ord("a") + 10
    if "A" <= ch <= "Z":
        return ord(ch) - ord("A") + 36
    return -1


def decode(s):
    """base62 문자열을 정수로 되돌린다. 빈 문자열이나 다른 글자는 ValueError."""
    if not isinstance(s, str):
        raise TypeError("decode()는 문자열만 받습니다: %r" % (s,))
    if s == "":
        raise ValueError("빈 문자열은 디코딩할 수 없습니다")
    n = 0
    for ch in s:
        v = _digit_value(ch)
        if v < 0:
            raise ValueError("base62 글자가 아닙니다: %r" % ch)
        n = n * BASE + v
    return n
