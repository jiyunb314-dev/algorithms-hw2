import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from hash_table import HashTable  # noqa: E402
from linear_probing import LinearProbingTable  # noqa: E402
from shortener import MAX_URL_LENGTH, Shortener  # noqa: E402


class ShortenerCases:
    """두 테이블에서 똑같이 돌리는 단축기 테스트. 아래 두 클래스가 make_table 을 정한다."""

    def make(self):
        return Shortener(self.make_table())

    # ---- 코드 발급 ---------------------------------------------------------
    def test_first_code_is_0(self):
        s = self.make()
        self.assertEqual(s.shorten("https://www.yonsei.ac.kr"), "0")
        self.assertEqual(s.shorten("https://github.com"), "1")

    def test_codes_are_serial_numbers_in_base62(self):
        s = self.make()
        codes = [s.shorten("https://example.com/%d" % i) for i in range(63)]
        self.assertEqual(codes[9], "9")
        self.assertEqual(codes[10], "a")
        self.assertEqual(codes[61], "Z")
        self.assertEqual(codes[62], "10")
        self.assertEqual(len(set(codes)), len(codes))  # 모두 다르다

    def test_same_url_twice_returns_same_code(self):
        s = self.make()
        c1 = s.shorten("https://github.com")
        c2 = s.shorten("https://github.com")
        self.assertEqual(c1, c2)
        self.assertEqual(len(s), 1)

    def test_different_urls_different_codes(self):
        s = self.make()
        self.assertNotEqual(s.shorten("https://a.com"), s.shorten("https://b.com"))

    def test_round_trip(self):
        s = self.make()
        urls = ["https://example.com/page/%d?q=%d" % (i, i * i) for i in range(500)]
        codes = [s.shorten(u) for u in urls]
        for u, c in zip(urls, codes):
            self.assertEqual(s.expand(c), u)

    def test_table_holds_url_to_code(self):
        s = self.make()
        c = s.shorten("https://docs.python.org/3/")
        self.assertEqual(s.table.get("https://docs.python.org/3/"), c)

    # ---- URL 검사 ----------------------------------------------------------
    def test_rejects_other_schemes(self):
        s = self.make()
        for bad in ("ftp://files.example.com", "javascript:alert(1)", "file:///etc/passwd",
                    "mailto:a@b.com"):
            with self.assertRaises(ValueError):
                s.shorten(bad)

    def test_rejects_missing_scheme_or_host(self):
        s = self.make()
        for bad in ("example.com", "www.yonsei.ac.kr", "https://", "http:///path", "https:example.com"):
            with self.assertRaises(ValueError):
                s.shorten(bad)

    def test_rejects_empty_and_blank(self):
        s = self.make()
        for bad in ("", "   ", "\t\n"):
            with self.assertRaises(ValueError):
                s.shorten(bad)

    def test_rejects_inner_whitespace_and_control(self):
        s = self.make()
        for bad in ("https://exa mple.com", "https://a.com/x\ty", "https://a.com/\x00", "https://a.com/\nb"):
            with self.assertRaises(ValueError):
                s.shorten(bad)

    def test_strips_outer_whitespace(self):
        s = self.make()
        c1 = s.shorten("  https://a.com  ")
        c2 = s.shorten("https://a.com")
        self.assertEqual(c1, c2)
        self.assertEqual(s.expand(c1), "https://a.com")

    def test_length_limit(self):
        s = self.make()
        base = "https://a.com/"
        ok = base + "x" * (MAX_URL_LENGTH - len(base))
        too_long = ok + "x"
        self.assertEqual(len(ok), 2048)
        self.assertEqual(s.expand(s.shorten(ok)), ok)
        with self.assertRaises(ValueError):
            s.shorten(too_long)
        self.assertEqual(len(s), 1)

    def test_scheme_case_and_trailing_slash(self):
        s = self.make()
        self.assertEqual(s.expand(s.shorten("HTTPS://Example.com")), "HTTPS://Example.com")
        # 끝의 / 하나라도 다르면 다른 URL로 본다
        self.assertNotEqual(s.shorten("https://a.com"), s.shorten("https://a.com/"))

    def test_non_ascii_url(self):
        s = self.make()
        c = s.shorten("https://ko.wikipedia.org/wiki/해시_테이블")
        self.assertEqual(s.expand(c), "https://ko.wikipedia.org/wiki/해시_테이블")

    def test_rejected_url_does_not_use_a_code(self):
        s = self.make()
        with self.assertRaises(ValueError):
            s.shorten("ftp://x.com")
        self.assertEqual(s.shorten("https://x.com"), "0")

    def test_non_string(self):
        s = self.make()
        with self.assertRaises(TypeError):
            s.shorten(None)

    # ---- 없는 코드 -----------------------------------------------------------
    def test_unknown_code(self):
        s = self.make()
        s.shorten("https://a.com")
        for bad in ("1", "zz", "Z9"):
            with self.assertRaises(KeyError):
                s.expand(bad)

    def test_invalid_code(self):
        s = self.make()
        s.shorten("https://a.com")
        for bad in ("", "a-b", "!", "가", None):
            with self.assertRaises(KeyError):
                s.expand(bad)

    def test_leading_zero_code_is_not_an_alias(self):
        s = self.make()
        for i in range(3):
            s.shorten("https://a%d.com" % i)
        self.assertEqual(s.expand("1"), "https://a1.com")
        with self.assertRaises(KeyError):
            s.expand("01")
        with self.assertRaises(KeyError):
            s.expand("00")

    def test_empty_shortener(self):
        s = self.make()
        with self.assertRaises(KeyError):
            s.expand("0")


class TestShortenerWithChaining(ShortenerCases, unittest.TestCase):
    def make_table(self):
        return HashTable()

    def test_default_table_is_chaining(self):
        self.assertIsInstance(Shortener().table, HashTable)


class TestShortenerWithLinearProbing(ShortenerCases, unittest.TestCase):
    def make_table(self):
        return LinearProbingTable()


if __name__ == "__main__":
    unittest.main()
