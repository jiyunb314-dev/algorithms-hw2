import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from base62 import ALPHABET, decode, encode  # noqa: E402


class TestEncode(unittest.TestCase):
    def test_zero_is_0(self):
        # 흔한 구현은 while n > 0 을 한 번도 돌지 않아 "" 를 돌려준다
        self.assertEqual(encode(0), "0")

    def test_single_digits_follow_0_9_a_z_A_Z(self):
        self.assertEqual(encode(9), "9")
        self.assertEqual(encode(10), "a")
        self.assertEqual(encode(35), "z")
        self.assertEqual(encode(36), "A")
        self.assertEqual(encode(61), "Z")

    def test_carry(self):
        self.assertEqual(encode(62), "10")
        self.assertEqual(encode(3843), "ZZ")
        self.assertEqual(encode(3844), "100")

    def test_alphabet(self):
        self.assertEqual(len(ALPHABET), 62)
        self.assertEqual(ALPHABET[:10], "0123456789")

    def test_negative_raises(self):
        with self.assertRaises(ValueError):
            encode(-1)

    def test_non_integer_raises(self):
        for bad in (1.5, "3", None, True):
            with self.assertRaises(TypeError):
                encode(bad)


class TestDecode(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(decode("0"), 0)
        self.assertEqual(decode("a"), 10)
        self.assertEqual(decode("Z"), 61)
        self.assertEqual(decode("10"), 62)
        self.assertEqual(decode("100"), 3844)

    def test_round_trip_small(self):
        for n in range(5000):
            self.assertEqual(decode(encode(n)), n)

    def test_round_trip_large(self):
        for n in (62 ** 5 - 1, 62 ** 5, 10 ** 18, 2 ** 64 + 12345):
            self.assertEqual(decode(encode(n)), n)

    def test_leading_zero_is_just_math(self):
        # decode 는 수학적인 역변환일 뿐이다. 앞의 0을 거르는 일은 단축기가 한다
        self.assertEqual(decode("007"), 7)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            decode("")

    def test_invalid_characters_raise(self):
        for bad in ("a-b", "ab!", " a", "가", "Ａ"):
            with self.assertRaises(ValueError):
                decode(bad)

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            decode(10)


if __name__ == "__main__":
    unittest.main()
