import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from hash_table import HashTable, horner, horner_steps, next_prime  # noqa: E402


def colliding_keys(m, count, prefix="https://k"):
    """크기 m 에서 같은 칸에 떨어지는 키 count 개."""
    groups = [[] for _ in range(m)]
    i = 0
    while True:
        key = "%s%d.com" % (prefix, i)
        g = groups[horner(key, m)]
        g.append(key)
        if len(g) == count:
            return g
        i += 1


class TestHorner(unittest.TestCase):
    def test_empty_string_is_zero(self):
        self.assertEqual(horner("", 11), 0)

    def test_matches_polynomial(self):
        # 글자마다 mod 를 해도 다항식 전체의 mod 와 같다
        for key in ("stop", "https://github.com", "가나다"):
            for m in (11, 97, 4093):
                full = 0
                for ch in key:
                    full = full * 31 + ord(ch)
                self.assertEqual(horner(key, m), full % m)

    def test_known_value(self):
        # s=115, t=116, o=111, p=112 : ((115*31+116)*31+111)*31+112 = 3540994
        self.assertEqual(horner("stop", 97), 3540994 % 97)
        self.assertEqual(horner("stop", 97), 9)

    def test_anagrams_differ(self):
        # 같은 글자로 된 단어라도 자리마다 곱이 달라 대부분 다른 칸에 간다
        values = [horner(w, 97) for w in ("stop", "pots", "tops", "spot", "opts", "post")]
        self.assertGreater(len(sorted(values)), 1)
        self.assertNotEqual(horner("stop", 97), horner("pots", 97))

    def test_steps_end_at_index(self):
        steps = horner_steps("https://github.com", 11)
        self.assertEqual(len(steps), len("https://github.com"))
        self.assertEqual(steps[-1][3], horner("https://github.com", 11))
        self.assertEqual(steps[0][2], 0)

    def test_next_prime(self):
        self.assertEqual(next_prime(22), 23)
        self.assertEqual(next_prime(23), 23)
        self.assertEqual(next_prime(8186), 8191)


SLIDE_URLS = (  # 슬라이드 36쪽의 URL 10개 (ftp 는 거부, yonsei 는 중복)
    "https://www.yonsei.ac.kr", "https://learnus.yonsei.ac.kr", "ftp://files.example.com",
    "https://docs.python.org/3/", "https://www.python.org", "https://github.com",
    "https://www.yonsei.ac.kr", "https://lec-algorithm.github.io/lecture/",
    "https://portal.yonsei.ac.kr", "https://library.yonsei.ac.kr",
)


class TestSlideCollisions(unittest.TestCase):
    """M = 11 에서 호너 해시 때문에 실제로 충돌하는 URL들 (손으로 계산한 다항식과 비교)."""

    def poly(self, key, m):
        v = 0
        for ch in key:
            v = v * 31 + ord(ch)
        return v % m

    def test_horner_slots_of_slide_urls(self):
        expect = (
            ("https://www.yonsei.ac.kr", 4), ("https://library.yonsei.ac.kr", 4),
            ("https://github.com", 6), ("https://lec-algorithm.github.io/lecture/", 6),
            ("https://learnus.yonsei.ac.kr", 9), ("https://portal.yonsei.ac.kr", 9),
            ("https://docs.python.org/3/", 7), ("https://www.python.org", 10),
        )
        for url, slot in expect:
            self.assertEqual(horner(url, 11), slot, url)
            self.assertEqual(self.poly(url, 11), slot, url)

    def test_colliding_urls_share_a_chain(self):
        t = HashTable(capacity=11)
        for u in SLIDE_URLS:
            if u.startswith("http"):
                t.put(u, u)
        self.assertEqual(t.capacity, 11)
        self.assertEqual([k for k, _ in t.chain(4)],
                         ["https://www.yonsei.ac.kr", "https://library.yonsei.ac.kr"])
        self.assertEqual([k for k, _ in t.chain(6)],
                         ["https://github.com", "https://lec-algorithm.github.io/lecture/"])
        self.assertEqual([k for k, _ in t.chain(9)],
                         ["https://learnus.yonsei.ac.kr", "https://portal.yonsei.ac.kr"])


class TestHashTableBasics(unittest.TestCase):
    def test_empty(self):
        t = HashTable()
        self.assertEqual(len(t), 0)
        self.assertEqual(t.capacity, 11)
        self.assertNotIn("https://a.com", t)
        with self.assertRaises(KeyError):
            t.get("https://a.com")

    def test_put_get(self):
        t = HashTable()
        t.put("https://a.com", "0")
        self.assertEqual(t.get("https://a.com"), "0")
        self.assertIn("https://a.com", t)
        self.assertEqual(len(t), 1)

    def test_put_same_key_updates(self):
        t = HashTable()
        t.put("https://a.com", "0")
        t.put("https://a.com", "9")
        self.assertEqual(t.get("https://a.com"), "9")
        self.assertEqual(len(t), 1)

    def test_empty_string_key(self):
        t = HashTable()
        t.put("", "x")
        self.assertEqual(t.get(""), "x")

    def test_non_string_key(self):
        t = HashTable()
        with self.assertRaises(TypeError):
            t.put(42, "x")
        self.assertNotIn(42, t)

    def test_bad_options(self):
        with self.assertRaises(ValueError):
            HashTable(capacity=0)
        with self.assertRaises(ValueError):
            HashTable(max_load=0)


class TestChaining(unittest.TestCase):
    def test_collisions_share_one_chain_in_order(self):
        t = HashTable(capacity=11, max_load=None)
        keys = colliding_keys(11, 3)
        for n, k in enumerate(keys):
            t.put(k, str(n))
        i = horner(keys[0], 11)
        self.assertEqual([k for k, _ in t.chain(i)], keys)
        for n, k in enumerate(keys):
            self.assertEqual(t.get(k), str(n))

    def test_remove_head_middle_tail(self):
        for victim in range(3):
            t = HashTable(capacity=11, max_load=None)
            keys = colliding_keys(11, 3)
            for k in keys:
                t.put(k, k)
            self.assertEqual(t.remove(keys[victim]), keys[victim])
            self.assertNotIn(keys[victim], t)
            self.assertEqual(len(t), 2)
            for n, k in enumerate(keys):
                if n != victim:
                    self.assertEqual(t.get(k), k)

    def test_remove_missing(self):
        t = HashTable()
        t.put("https://a.com", "0")
        with self.assertRaises(KeyError):
            t.remove("https://b.com")
        self.assertEqual(len(t), 1)

    def test_probe_count(self):
        t = HashTable(capacity=11, max_load=None)
        keys = colliding_keys(11, 3)
        for k in keys:
            t.put(k, k)
        self.assertEqual([t.probe_count(k) for k in keys], [1, 2, 3])
        # 같은 칸에 있는 없는 키: 리스트 길이만큼 비교한다
        i = horner(keys[0], 11)
        n = 0
        while horner("https://missing%d.com" % n, 11) != i:
            n += 1
        self.assertEqual(t.probe_count("https://missing%d.com" % n), 3)

    def test_probe_count_empty_bucket_is_zero(self):
        t = HashTable(capacity=11, max_load=None)
        self.assertEqual(t.probe_count("https://nothing.here"), 0)


class TestResize(unittest.TestCase):
    def test_grows_to_prime_when_load_exceeds_one(self):
        t = HashTable(capacity=11, max_load=1.0)
        keys = ["https://site%d.com" % i for i in range(12)]
        for k in keys[:11]:
            t.put(k, k)
        self.assertEqual(t.capacity, 11)
        t.put(keys[11], keys[11])
        self.assertEqual(t.capacity, 23)
        for k in keys:
            self.assertEqual(t.get(k), k)

    def test_no_resize_when_max_load_none(self):
        t = HashTable(capacity=11, max_load=None)
        for i in range(100):
            t.put("https://site%d.com" % i, i)
        self.assertEqual(t.capacity, 11)
        self.assertAlmostEqual(t.load_factor(), 100 / 11)
        for i in range(100):
            self.assertEqual(t.get("https://site%d.com" % i), i)

    def test_many_keys_survive_resizes(self):
        t = HashTable()
        for i in range(2000):
            t.put("https://example.com/%d" % i, i)
        self.assertEqual(len(t), 2000)
        self.assertLessEqual(t.load_factor(), 1.0)
        self.assertEqual(sorted(v for _, v in t.items()), list(range(2000)))


if __name__ == "__main__":
    unittest.main()
