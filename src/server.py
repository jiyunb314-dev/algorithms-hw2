"""단축 URL 웹 서비스 (SPEC.md 5절). 표준 모듈 http.server 만 쓴다.

    make serve            # 포트 8000
    python3 src/server.py --port 8000

주소
    GET  /                  기본(체이닝) 단축기: URL을 넣는 폼
    POST /shorten           줄이기 -> 짧은 링크를 보여 주는 화면
    GET  /r/<코드>           원래 주소로 302 이동 (없는 코드는 404)
    GET  /table             체이닝 해시 테이블: 칸마다 연결 리스트, 노드마다 호너 해시 계산 근거
    GET  /linear            선형 탐지 단축기 (과제)
    POST /linear/shorten
    GET  /linear/r/<코드>
    GET  /linear/table      선형 탐지 해시 테이블: 들여다본 칸과 계산 근거

짧은 링크의 주소는 X-Forwarded-Proto, X-Forwarded-Host 를 먼저 보고, 없으면 Host 를 본다.
Codespaces 포트 포워딩 뒤에서는 Host 가 localhost:8000 이라서 Host 만 보면
휴대폰에서 열리지 않는 링크가 만들어진다.
"""

import argparse
import html
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, urlsplit

from base62 import decode
from hash_table import HashTable, R, horner, horner_steps
from linear_probing import DELETED, LinearProbingTable
from shortener import Shortener

MAX_BODY = 16 * 1024
# Location 헤더는 ASCII만 된다. 출력 가능한 ASCII는 그대로 두고 나머지(한글 등)만 %인코딩
_ASCII_SAFE = "".join(chr(c) for c in range(33, 127))
_HOST_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-:[]"


def esc(s):
    return html.escape(str(s), quote=True)


class Service:
    """단축기 하나와 그 화면들. prefix 가 '' 이면 기본(체이닝), '/linear' 면 선형 탐지."""

    def __init__(self, prefix, name, table_name, shortener):
        self.prefix = prefix
        self.name = name
        self.table_name = table_name
        self.shortener = shortener
        self.lock = threading.Lock()


def make_services():
    return (
        # 기본(체이닝)과 같은 M = 11 에서 시작한다. 기본값 0.5 로는 URL 6개째에 23칸으로 늘어
        # 화면에서 충돌과 밀려남이 거의 보이지 않으므로, 화면용으로만 0.75 까지 채운다.
        Service("/linear", "선형 탐지 URL 단축기", "선형 탐지 해시 테이블",
                Shortener(LinearProbingTable(capacity=11, max_load=0.75))),
        Service("", "URL 단축기", "체이닝 해시 테이블", Shortener(HashTable())),
    )


def first_value(v):
    """'a, b' 처럼 프록시가 여러 번 붙인 헤더 값에서 첫 값."""
    if not v:
        return ""
    return v.split(",")[0].strip()


def public_base(headers, fallback_port=8000):
    """사용자가 실제로 연 주소의 앞부분 (예: https://xxx-8000.app.github.dev)."""
    proto = first_value(headers.get("X-Forwarded-Proto")).lower()
    if proto not in ("http", "https"):
        proto = "http"
    host = first_value(headers.get("X-Forwarded-Host")) or first_value(headers.get("Host"))
    if not host or any(c not in _HOST_CHARS for c in host):
        host = "localhost:%d" % fallback_port
    return proto + "://" + host


# ---- HTML -------------------------------------------------------------------

CSS = """
body{font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;
  margin:0;background:#f6f7f9;color:#1d2330}
main{max-width:1100px;margin:0 auto;padding:20px 24px 60px}
nav{padding:12px 24px;background:#fff;border-bottom:1px solid #dde1e7;font-size:15px}
nav a{margin:0 6px;color:#2353c9;text-decoration:none}
nav a.on{font-weight:700;color:#1d2330}
h1{font-size:24px;margin:22px 0 8px}
p.note{color:#5a6372;margin:4px 0 14px;line-height:1.55}
form.short{display:flex;gap:8px;margin:18px 0;flex-wrap:wrap}
form.short input{flex:1;min-width:240px;font-size:16px;padding:10px 12px;border:1px solid #b9c1cd;border-radius:6px}
form.short button{font-size:16px;padding:10px 18px;border:0;border-radius:6px;background:#2353c9;color:#fff}
.err{background:#fdecec;border:1px solid #f1b5b5;color:#9b1c1c;padding:10px 12px;border-radius:6px}
.result{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:16px 18px;line-height:1.8}
.result .link{font-size:20px;font-weight:700;word-break:break-all}
code,.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px}
.stats{display:flex;gap:18px;flex-wrap:wrap;margin:8px 0 12px;font-size:14px}
.stats b{font-size:16px}
.strip{display:flex;flex-wrap:wrap;gap:2px;margin:6px 0 18px}
.strip span{width:16px;height:16px;border-radius:2px;background:#e4e7ec;font-size:9px;
  color:#fff;display:flex;align-items:center;justify-content:center}
.strip .c1{background:#7fa3ef}.strip .c2{background:#3f6fd8}.strip .c3{background:#1d3f91}
.strip .d{background:#c9a227}
table.ht{border-collapse:collapse;width:100%;background:#fff}
table.ht th,table.ht td{border:1px solid #dde1e7;padding:6px 8px;vertical-align:top;text-align:left}
table.ht th{background:#eef1f5;font-size:13px}
td.idx{font-weight:700;width:44px}
td.cnt{width:70px;color:#5a6372;font-size:13px}
.chain{display:flex;align-items:flex-start;flex-wrap:wrap;gap:6px 4px}
.node{border:1px solid #9fb0c8;border-radius:6px;padding:6px 9px;background:#fbfcfe;max-width:330px}
.node.moved{border-color:#c9a227;background:#fffaf0}
.node .k{word-break:break-all}
.arrow{margin-top:24px;color:#5a6372}
.null{margin-top:24px;color:#8a93a3;font-family:ui-monospace,Menlo,monospace;font-size:13px}
.empty{color:#8a93a3}
td>.null{margin-top:0;display:inline-block}
.badge{display:inline-block;font-size:11px;padding:1px 6px;border-radius:9px;background:#f3e2a6;color:#6b5200;margin-left:4px}
details{margin-top:4px}
details summary{cursor:pointer;color:#2353c9;font-size:13px}
details ol{margin:6px 0 0;padding-left:28px}
details li{font-family:ui-monospace,Menlo,monospace;font-size:12px;line-height:1.6}
"""


def nav_html(active):
    links = (
        ("/", "기본 홈"),
        ("/table", "기본 해시 테이블"),
        ("/linear", "선형 탐지 홈"),
        ("/linear/table", "선형 탐지 테이블"),
    )
    parts = []
    for href, label in links:
        cls = ' class="on"' if href == active else ""
        parts.append('<a href="%s"%s>%s</a>' % (href, cls, label))
    return "<nav>" + " | ".join(parts) + "</nav>"


def page(title, active, body):
    return (
        "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>%s</title><style>%s</style></head><body>%s<main>%s</main></body></html>"
        % (esc(title), CSS, nav_html(active), body)
    )


def home_body(svc, error="", value=""):
    action = svc.prefix + "/shorten"
    parts = ["<h1>%s</h1>" % esc(svc.name)]
    parts.append('<p class="note">긴 주소를 넣으면 짧은 링크를 만들어 줍니다. '
                 "저장은 직접 만든 %s을 씁니다.</p>" % esc(svc.table_name))
    if error:
        parts.append('<p class="err">%s</p>' % esc(error))
    parts.append(
        '<form class="short" method="post" action="%s">'
        '<input name="url" type="text" inputmode="url" autocomplete="url" '
        'placeholder="https://example.com/아주/긴/주소" value="%s" autofocus required>'
        '<button type="submit">줄이기</button></form>' % (esc(action), esc(value))
    )
    parts.append('<p class="note">지금까지 줄인 URL %d개 · <a href="%s/table">해시 테이블 보기</a></p>'
                 % (len(svc.shortener), esc(svc.prefix)))
    return "".join(parts)


def result_body(svc, url, code, link, again):
    t = svc.shortener.table
    slot = t.index_of(url)
    parts = ["<h1>단축 결과</h1>", '<div class="result">']
    parts.append("원래 URL: <span class=\"mono\">%s</span><br>" % esc(url))
    parts.append('짧은 링크: <a class="link" href="%s">%s</a><br>' % (esc(link), esc(link)))
    parts.append("코드: <code>%s</code> (일련번호 %d → base62)<br>" % (esc(code), decode(code)))
    if again:
        parts.append("이미 줄인 적 있는 URL이라 처음 받은 코드를 그대로 돌려줍니다.<br>")
    parts.append("호너 해시값(원래 자리): %d번 칸 · <a href=\"%s/table#slot-%d\">해시 테이블에서 보기</a>"
                 % (slot, esc(svc.prefix), slot))
    parts.append("</div>")
    parts.append('<p><a href="%s">다른 URL 줄이기</a></p>' % esc(svc.prefix or "/"))
    return "".join(parts)


def horner_details(key, m, label):
    steps = horner_steps(key, m)
    items = []
    for ch, c, before, after in steps:
        items.append("<li>%s: (%d × %d + %d) mod %d = %d</li>"
                     % (esc(repr(ch)), R, before, c, m, after))
    return ("<details><summary>호너 해시 계산 (%s)</summary>"
            "<div class=\"mono\">h₀ = 0, h ← (%d·h + 글자 코드) mod %d</div><ol>%s</ol></details>"
            % (esc(label), R, m, "".join(items)))


def node_box(key, code, base, prefix, m, extra="", moved=False):
    link = base + prefix + "/r/" + code
    cls = "node moved" if moved else "node"
    return (
        '<div class="%s mono"><div class="k">URL 키: %s</div>'
        "<div>짧은 코드: %s</div>"
        '<div>짧은 링크: <a href="%s">%s</a></div>%s%s</div>'
        % (cls, esc(key), esc(code), esc(link), esc(link), extra,
           horner_details(key, m, "→ %d번 칸" % horner(key, m)))
    )


def chaining_table_body(svc, base):
    t = svc.shortener.table
    m = t.capacity
    n = len(t)
    longest = 0
    rows = []
    strip = []
    for i in range(m):
        chain = t.chain(i)
        k = len(chain)
        longest = max(longest, k)
        strip.append('<span class="c%d" title="%d번 칸: 노드 %d개">%s</span>'
                     % (min(k, 3), i, k, k if k else ""))
        if not chain:
            rows.append('<tr id="slot-%d"><td class="idx">%d</td><td class="cnt">0</td>'
                        '<td><span class="null">NULL</span></td></tr>' % (i, i))
            continue
        cells = []
        for key, code in chain:
            cells.append(node_box(key, code, base, svc.prefix, m))
            cells.append('<span class="arrow">→</span>')
        cells.append('<span class="null">NULL</span>')
        rows.append('<tr id="slot-%d"><td class="idx">%d</td><td class="cnt">노드 %d개</td>'
                    '<td><div class="chain">%s</div></td></tr>' % (i, i, k, "".join(cells)))
    ml = t.max_load
    body = [
        "<h1>%s</h1>" % esc(svc.table_name),
        '<p class="note">URL을 키로 호너 해시 h ← (31·h + 글자 코드) mod M 을 구하고, '
        "그 칸의 연결 리스트 끝에 노드를 붙입니다. 짧은 코드는 일련번호를 base62로 바꾼 것이라 "
        "칸 번호와는 관계가 없습니다.</p>",
        '<div class="stats"><span>칸 수 M <b>%d</b></span><span>키 n <b>%d</b></span>'
        "<span>적재율 n/M <b>%.2f</b></span><span>가장 긴 리스트 <b>%d</b></span>"
        "<span>늘리는 기준 <b>%s</b></span></div>"
        % (m, n, n / m, longest, "끔" if ml is None else "적재율 > %g" % ml),
        '<div class="strip" title="칸마다 노드 수">%s</div>' % "".join(strip),
        '<table class="ht"><tr><th>칸</th><th>노드 수</th><th>연결 리스트 (URL 키, 짧은 코드, 짧은 링크)</th></tr>%s</table>'
        % "".join(rows),
    ]
    return "".join(body)


def linear_table_body(svc, base):
    t = svc.shortener.table
    m = t.capacity
    n = len(t)
    rows = []
    strip = []
    deleted = 0
    for i in range(m):
        s = t.slot(i)
        if s is None:
            strip.append('<span title="%d번 칸: 빈 칸"></span>' % i)
            rows.append('<tr id="slot-%d"><td class="idx">%d</td><td class="cnt">빈 칸</td>'
                        '<td><span class="empty">비어 있음</span></td></tr>' % (i, i))
            continue
        if s is DELETED:
            deleted += 1
            strip.append('<span class="d" title="%d번 칸: 지운 자리"></span>' % i)
            rows.append('<tr id="slot-%d"><td class="idx">%d</td><td class="cnt">지운 자리</td>'
                        '<td><span class="empty">지운 자리 표시 (탐색은 지나감)</span></td></tr>' % (i, i))
            continue
        key, code = s
        path = t.probe_path(key)
        home = path[0]
        moved = len(path) > 1
        strip.append('<span class="%s" title="%d번 칸: %s">%s</span>'
                     % ("c3" if moved else "c1", i, esc(key), ""))
        path_txt = " → ".join(str(p) for p in path)
        extra = ("<div>원래 자리: %d번 칸%s</div><div>들여다본 칸: %s (%d칸)</div>"
                 % (home, '<span class="badge">밀려남 +%d</span>' % (len(path) - 1) if moved else "",
                    path_txt, len(path)))
        rows.append('<tr id="slot-%d"><td class="idx">%d</td><td class="cnt">키</td><td>%s</td></tr>'
                    % (i, i, node_box(key, code, base, svc.prefix, m, extra, moved)))
    clusters = t.clusters()
    ml = t.max_load
    body = [
        "<h1>%s</h1>" % esc(svc.table_name),
        '<p class="note">원래 자리 h(URL) = 호너 해시값입니다. 그 칸이 차 있으면 다음 칸으로 넘어가며 '
        "빈 칸을 찾습니다 (마지막 칸 다음은 0번 칸). 노란 테두리는 원래 자리에서 밀려난 키입니다. "
        "차 있는 칸이 길게 이어진 덩어리(1차 군집)가 생기면 들여다볼 칸이 늘어납니다.</p>",
        '<div class="stats"><span>칸 수 M <b>%d</b></span><span>키 n <b>%d</b></span>'
        "<span>지운 자리 <b>%d</b></span><span>적재율 n/M <b>%.2f</b></span>"
        "<span>가장 긴 덩어리 <b>%d칸</b></span><span>늘리는 기준 <b>%s</b></span></div>"
        % (m, n, deleted, n / m, max(clusters) if clusters else 0,
           "끔" if ml is None else "(키+지운 자리)/M > %g" % ml),
        '<div class="strip" title="연한 파랑: 원래 자리, 진한 파랑: 밀려난 키, 노랑: 지운 자리">%s</div>'
        % "".join(strip),
        '<table class="ht"><tr><th>칸</th><th>상태</th><th>내용 (URL 키, 짧은 코드, 짧은 링크, 들여다본 칸)</th></tr>%s</table>'
        % "".join(rows),
    ]
    return "".join(body)


# ---- 요청 처리 ----------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "hw2-shortener/1.0"

    def pick(self):
        """(서비스, 서비스 안의 경로). /linear/... 이면 선형 탐지, 나머지는 기본."""
        path = urlsplit(self.path).path
        for svc in self.server.services:
            if svc.prefix == "":
                return svc, path or "/"
            if path == svc.prefix or path.startswith(svc.prefix + "/"):
                return svc, path[len(svc.prefix):] or "/"
        return self.server.services[-1], path

    def base(self):
        return public_base(self.headers, self.server.server_address[1])

    def send_html(self, status, title, active, body):
        data = page(title, active, body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def not_found(self, svc, what="없는 주소입니다."):
        body = ("<h1>찾을 수 없습니다</h1><p class=\"err\">%s</p><p><a href=\"%s\">홈으로</a></p>"
                % (esc(what), esc(svc.prefix or "/")))
        self.send_html(404, "404", "", body)

    def do_GET(self):
        svc, rest = self.pick()
        if rest == "/":
            self.send_html(200, svc.name, svc.prefix or "/", home_body(svc))
        elif rest == "/table":
            with svc.lock:
                if svc.prefix:
                    body = linear_table_body(svc, self.base())
                else:
                    body = chaining_table_body(svc, self.base())
            self.send_html(200, svc.table_name, svc.prefix + "/table", body)
        elif rest.startswith("/r/"):
            code = rest[3:]
            try:
                with svc.lock:
                    url = svc.shortener.expand(code)
            except KeyError:
                self.not_found(svc, "없는 코드입니다: %s" % code)
                return
            self.send_response(302)
            self.send_header("Location", quote(url, safe=_ASCII_SAFE))
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.not_found(svc)

    def do_POST(self):
        svc, rest = self.pick()
        if rest != "/shorten":
            self.not_found(svc)
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self.send_html(413 if length > MAX_BODY else 411, "오류", "",
                           '<p class="err">요청 본문의 길이가 잘못되었습니다.</p>')
            return
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        url = ""
        for name, value in parse_qsl(raw, keep_blank_values=True):
            if name == "url":
                url = value
                break
        try:
            with svc.lock:
                again = url.strip() in svc.shortener.table
                code = svc.shortener.shorten(url)
                normalized = svc.shortener.expand(code)
        except (ValueError, TypeError) as e:
            self.send_html(400, svc.name, svc.prefix or "/", home_body(svc, str(e), url))
            return
        link = self.base() + svc.prefix + "/r/" + code
        self.send_html(200, "단축 결과", svc.prefix or "/",
                       result_body(svc, normalized, code, link, again))


class ShortenerServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, services=None):
        super().__init__(address, Handler)
        self.services = services if services is not None else make_services()


def main(argv=None):
    ap = argparse.ArgumentParser(description="단축 URL 웹 서비스")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args(argv)
    httpd = ShortenerServer((args.host, args.port))
    print("http://localhost:%d 에서 실행 중 (끝내려면 Ctrl+C)" % args.port, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
