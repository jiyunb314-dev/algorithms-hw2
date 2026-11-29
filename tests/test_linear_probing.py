import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from hash_table import horner  # noqa: E402
from linear_probing import LinearProbingTable  # noqa: E402


def keys_with_home(m, home, count, prefix="https://k"):
    """크기 m 에서 원래 자리가 home 인 키 count 개."""
    out = []
    i = 0
    while len(out) < count:
        key = "%s%d.com" % (prefix, i)
        if horner(key, m) == home:
            out.append(key)
        i += 1
    return out


class TestSameInterface(unittest.TestCase):
    def test_empty(self):
        t = LinearProbingTable()
        self.assertEqual(len(t), 0)
        self.assertEqual(t.capacity, 11)
        self.assertNotIn("https://a.com", t)
        with self.assertRaises(KeyError):
            t.get("https://a.com")

    def test_put_get_update(self):
        t = LinearProbingTable()
        t.put("https://a.com", "0")
        t.put("https://a.com", "5")
        self.assertEqual(t.get("https://a.com"), "5")
        self.assertEqual(len(t), 1)

    def test_remove(self):
        t = LinearProbingTable()
        t.put("https://a.com", "0")
        self.assertEqual(t.remove("https://a.com"), "0")
        self.assertNotIn("https://a.com", t)
        with self.assertRaises(KeyError):
            t.remove("https://a.com")

    def test_non_string_key(self):
        t = LinearProbingTable()
        with self.assertRaises(TypeError):
            t.put(1, "x")
        self.assertNotIn(1, t)

    def test_bad_options(self):
        with self.assertRaises(ValueError):
            LinearProbingTable(capacity=0)


class TestProbing(unittest.TestCase):
    def test_collision_goes_to_next_slot(self):
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b = keys_with_home(11, 4, 2)
        t.put(a, "a")
        t.put(b, "b")
        self.assertEqual(t.slot(4), (a, "a"))
        self.assertEqual(t.slot(5), (b, "b"))
        self.assertEqual(t.probe_path(b), [4, 5])

    def test_wraps_from_last_slot_to_zero(self):
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b, c = keys_with_home(11, 10, 3)
        for k in (a, b, c):
            t.put(k, k)
        self.assertEqual(t.slot(10), (a, a))
        self.assertEqual(t.slot(0), (b, b))
        self.assertEqual(t.slot(1), (c, c))
        self.assertEqual(t.get(c), c)
        self.assertEqual(t.probe_path(c), [10, 0, 1])

    def test_probe_count_counts_the_empty_slot(self):
        t = LinearProbingTable(capacity=11, max_load=None)
        # 빈 테이블에서 없는 키: 원래 자리 한 칸을 보고 빈 칸이라 멈춘다
        self.assertEqual(t.probe_count("https://nothing.here"), 1)
        a, b = keys_with_home(11, 3, 2)
        t.put(a, a)
        self.assertEqual(t.probe_count(a), 1)
        self.assertEqual(t.probe_count(b), 2)  # 3번(a) 을 보고 4번(빈 칸)에서 멈춤


class TestFullTable(unittest.TestCase):
    def make_full(self):
        t = LinearProbingTable(capacity=5, max_load=None)
        keys = ["https://full%d.com" % i for i in range(5)]
        for k in keys:
            t.put(k, k)
        return t, keys

    def test_all_keys_found_when_full(self):
        t, keys = self.make_full()
        self.assertEqual(len(t), 5)
        for k in keys:
            self.assertEqual(t.get(k), k)

    def test_missing_key_search_stops(self):
        t, _ = self.make_full()
        # 빈 칸이 없어도 M 칸을 보면 멈춰야 한다 (무한 반복 금지)
        self.assertNotIn("https://not-there.com", t)
        with self.assertRaises(KeyError):
            t.get("https://not-there.com")
        self.assertEqual(t.probe_count("https://not-there.com"), 5)

    def test_insert_into_full_table_raises(self):
        t, _ = self.make_full()
        with self.assertRaises(OverflowError):
            t.put("https://one-more.com", "x")
        self.assertEqual(len(t), 5)

    def test_update_in_full_table_works(self):
        t, keys = self.make_full()
        t.put(keys[2], "new")
        self.assertEqual(t.get(keys[2]), "new")
        self.assertEqual(len(t), 5)


class TestDelete(unittest.TestCase):
    def test_find_after_deleting_earlier_key_in_cluster(self):
        # a 를 지울 때 칸을 그냥 비우면, 그 뒤로 밀려난 b 를 찾다가 빈 칸에서 멈춘다
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b, c = keys_with_home(11, 7, 3)
        for k in (a, b, c):
            t.put(k, k)
        t.remove(a)
        self.assertIsNotNone(t.slot(7))  # 지운 자리는 빈 칸(None)이 아니어야 한다
        self.assertEqual(t.get(b), b)
        self.assertEqual(t.get(c), c)

    def test_insert_reuses_deleted_slot(self):
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b, c = keys_with_home(11, 2, 3)
        t.put(a, a)
        t.put(b, b)
        t.remove(a)
        t.put(c, c)
        self.assertEqual(t.slot(2), (c, c))
        self.assertEqual(len(t), 2)

    def test_no_duplicate_when_key_is_past_deleted_slot(self):
        # 지운 자리에 바로 넣으면 뒤에 이미 있는 같은 키가 두 개가 된다
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b = keys_with_home(11, 6, 2)
        t.put(a, "a")
        t.put(b, "b")
        t.remove(a)
        t.put(b, "b2")
        self.assertEqual(len(t), 1)
        self.assertEqual([v for k, v in t.items() if k == b], ["b2"])

    def test_wraparound_with_delete(self):
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b = keys_with_home(11, 10, 2)
        t.put(a, a)
        t.put(b, b)       # 0번 칸
        t.remove(a)       # 10번 칸은 지운 자리
        self.assertEqual(t.get(b), b)
        self.assertEqual(t.probe_path(b), [10, 0])


class TestResize(unittest.TestCase):
    def test_grows_when_load_exceeds_half(self):
        t = LinearProbingTable(capacity=11, max_load=0.5)
        keys = ["https://site%d.com" % i for i in range(6)]
        for k in keys[:5]:
            t.put(k, k)
        self.assertEqual(t.capacity, 11)
        t.put(keys[5], keys[5])
        self.assertEqual(t.capacity, 23)
        for k in keys:
            self.assertEqual(t.get(k), k)

    def test_rebuild_clears_deleted_slots(self):
        t = LinearProbingTable(capacity=11, max_load=0.5)
        for i in range(20):
            k = "https://tmp%d.com" % i
            t.put(k, i)
            t.remove(k)
        self.assertEqual(len(t), 0)
        # 지운 자리만 쌓여 가며 크기가 끝없이 늘지 않는다
        self.assertEqual(t.capacity, 11)

    def test_many_keys(self):
        t = LinearProbingTable()
        for i in range(2000):
            t.put("https://example.com/%d" % i, i)
        self.assertEqual(len(t), 2000)
        self.assertLessEqual(t.load_factor(), 0.5)
        for i in range(0, 2000, 7):
            self.assertEqual(t.get("https://example.com/%d" % i), i)

    def test_clusters(self):
        t = LinearProbingTable(capacity=11, max_load=None)
        a, b, c = keys_with_home(11, 9, 3)  # 9, 10, 0 을 차지 (원형으로 한 덩어리)
        for k in (a, b, c):
            t.put(k, k)
        self.assertEqual(t.clusters(), [3])


if __name__ == "__main__":
    unittest.main()
