"""실험 공통: 무작위 URL 만들기. 외부 라이브러리는 쓰지 않는다."""

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from hash_table import HashTable  # noqa: E402

HOSTS = ("github.com", "www.yonsei.ac.kr", "docs.python.org", "ko.wikipedia.org",
         "news.naver.com", "example.com", "lec-algorithm.github.io", "www.youtube.com")
ALNUM = "abcdefghijklmnopqrstuvwxyz0123456789"


def random_url(rng):
    path = "".join(rng.choice(ALNUM) for _ in range(rng.randint(6, 14)))
    return "https://%s/%s" % (rng.choice(HOSTS), path)


def unique_urls(seed, count):
    """서로 다른 무작위 URL count 개. 중복 검사도 직접 만든 HashTable 로 한다."""
    rng = random.Random(seed)
    seen = HashTable()
    out = []
    while len(out) < count:
        u = random_url(rng)
        if u not in seen:
            seen.put(u, True)
            out.append(u)
    return out
