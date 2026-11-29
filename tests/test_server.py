import http.client
import os
import sys
import threading
import unittest
from urllib.parse import urlencode

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from server import ShortenerServer, public_base  # noqa: E402


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.httpd = ShortenerServer(("127.0.0.1", 0))
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def request(self, method, path, form=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        body = None
        h = {}
        if headers:
            h.update(headers)
        if form is not None:
            body = urlencode(form)
            h["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(method, path, body=body, headers=h)
        resp = conn.getresponse()
        data = resp.read().decode("utf-8")
        conn.close()
        return resp, data

    def test_home_has_form(self):
        resp, data = self.request("GET", "/")
        self.assertEqual(resp.status, 200)
        self.assertIn('action="/shorten"', data)
        self.assertIn("줄이기", data)

    def test_shorten_then_redirect(self):
        resp, data = self.request("POST", "/shorten", {"url": "https://www.yonsei.ac.kr"})
        self.assertEqual(resp.status, 200)
        self.assertIn("http://127.0.0.1:%d/r/0" % self.port, data)
        resp, _ = self.request("GET", "/r/0")
        self.assertEqual(resp.status, 302)
        self.assertEqual(resp.getheader("Location"), "https://www.yonsei.ac.kr")

    def test_short_link_uses_forwarded_host(self):
        # Codespaces 프록시 뒤: Host 는 localhost:8000, 실제 주소는 X-Forwarded-Host
        headers = {
            "X-Forwarded-Host": "fluffy-space-xyz-8000.app.github.dev",
            "X-Forwarded-Proto": "https",
        }
        _, data = self.request("POST", "/shorten", {"url": "https://github.com"}, headers)
        self.assertIn("https://fluffy-space-xyz-8000.app.github.dev/r/0", data)
        self.assertNotIn("127.0.0.1:%d/r/0" % self.port, data)

    def test_public_base(self):
        self.assertEqual(public_base({"Host": "localhost:8000"}), "http://localhost:8000")
        self.assertEqual(
            public_base({"Host": "localhost:8000", "X-Forwarded-Host": "a-8000.app.github.dev, proxy",
                         "X-Forwarded-Proto": "https"}),
            "https://a-8000.app.github.dev")
        self.assertEqual(public_base({"Host": "<bad>"}, 8000), "http://localhost:8000")

    def test_same_url_same_code(self):
        self.request("POST", "/shorten", {"url": "https://a.com"})
        _, data = self.request("POST", "/shorten", {"url": "https://a.com"})
        self.assertIn("/r/0", data)
        self.assertIn("이미 줄인 적", data)

    def test_invalid_url_is_400(self):
        resp, data = self.request("POST", "/shorten", {"url": "ftp://files.example.com"})
        self.assertEqual(resp.status, 400)
        self.assertIn("http:// 또는 https://", data)

    def test_unknown_code_is_404(self):
        resp, _ = self.request("GET", "/r/zz")
        self.assertEqual(resp.status, 404)
        resp, _ = self.request("GET", "/nothing/here")
        self.assertEqual(resp.status, 404)

    def test_non_ascii_redirect(self):
        self.request("POST", "/shorten", {"url": "https://ko.wikipedia.org/wiki/해시"})
        resp, _ = self.request("GET", "/r/0")
        self.assertEqual(resp.status, 302)
        self.assertEqual(resp.getheader("Location"),
                         "https://ko.wikipedia.org/wiki/%ED%95%B4%EC%8B%9C")

    def test_table_page_shows_chain_and_horner(self):
        self.request("POST", "/shorten", {"url": "https://github.com"})
        resp, data = self.request("GET", "/table")
        self.assertEqual(resp.status, 200)
        self.assertIn("https://github.com", data)
        self.assertIn("NULL", data)
        self.assertIn("호너 해시 계산", data)
        self.assertIn("(31 × 0 + 104)", data)  # 'h' = 104 가 첫 글자

    def test_html_is_escaped(self):
        evil = 'https://a.com/"><script>alert(1)</script>'
        self.request("POST", "/shorten", {"url": evil})
        _, data = self.request("GET", "/table")
        self.assertNotIn("<script>alert(1)", data)
        self.assertIn("&lt;script&gt;", data)

    def test_linear_service(self):
        resp, data = self.request("POST", "/linear/shorten", {"url": "https://github.com"})
        self.assertEqual(resp.status, 200)
        self.assertIn("/linear/r/0", data)
        resp, _ = self.request("GET", "/linear/r/0")
        self.assertEqual(resp.getheader("Location"), "https://github.com")
        resp, data = self.request("GET", "/linear/table")
        self.assertEqual(resp.status, 200)
        self.assertIn("들여다본 칸", data)
        self.assertIn("원래 자리", data)
        # 기본 단축기와 따로 센다
        resp, _ = self.request("GET", "/r/0")
        self.assertEqual(resp.status, 404)


    def test_slide_urls_show_collisions_on_both_tables(self):
        urls = ("https://www.yonsei.ac.kr", "https://learnus.yonsei.ac.kr", "https://docs.python.org/3/",
                "https://www.python.org", "https://github.com", "https://lec-algorithm.github.io/lecture/",
                "https://portal.yonsei.ac.kr", "https://library.yonsei.ac.kr")
        for u in urls:
            self.request("POST", "/shorten", {"url": u})
            self.request("POST", "/linear/shorten", {"url": u})
        _, data = self.request("GET", "/table")
        self.assertIn("칸 수 M <b>11</b>", data)
        self.assertEqual(data.count('<td class="cnt">노드 2개</td>'), 3)  # 4, 6, 9번 칸
        _, data = self.request("GET", "/linear/table")
        self.assertIn("칸 수 M <b>11</b>", data)
        self.assertIn("밀려남", data)
        # portal 은 원래 자리 9 -> 9, 10 이 차 있어 0번 칸으로 넘어간다
        self.assertIn("들여다본 칸: 9 → 10 → 0 (3칸)", data)

if __name__ == "__main__":
    unittest.main()
