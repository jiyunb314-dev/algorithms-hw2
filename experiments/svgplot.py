"""외부 라이브러리 없이 꺾은선 그래프를 SVG로 그린다.

이론값은 선, 실험값은 점으로 그린다. 패널 여러 개를 가로로 붙일 수 있다.
점마다 <title> 이 있어 브라우저에서 마우스를 올리면 값이 보인다.
"""

from xml.sax.saxutils import escape

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"


def fmt(v):
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return ("%.2f" % v).rstrip("0").rstrip(".")


def panel(x0, y0, w, h, p):
    """p: title, xlabel, ylabel, xmax, ymax, xticks, yticks, series[]
    series: name, color, xs, theory, measured, label_at (직접 라벨을 붙일 x 인덱스, 없으면 마지막)"""
    out = []
    left, right, top, bottom = 56, 16, 34, 46
    pw, ph = w - left - right, h - top - bottom
    xmin = p.get("xmin", 0)
    xmax, ymax = p["xmax"], p["ymax"]

    def X(v):
        return x0 + left + (v - xmin) / (xmax - xmin) * pw

    def Y(v):
        return y0 + top + ph - min(v, ymax) / ymax * ph

    out.append('<text x="%.1f" y="%.1f" font-size="14" font-weight="600" fill="%s">%s</text>'
               % (x0 + left, y0 + 20, TEXT, escape(p["title"])))
    for t in p["yticks"]:
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                   % (X(xmin), Y(t), X(xmax), Y(t), GRID))
        out.append('<text x="%.1f" y="%.1f" font-size="11" fill="%s" text-anchor="end">%s</text>'
                   % (X(xmin) - 6, Y(t) + 4, TEXT2, fmt(t)))
    for t in p["xticks"]:
        out.append('<text x="%.1f" y="%.1f" font-size="11" fill="%s" text-anchor="middle">%s</text>'
                   % (X(t), Y(0) + 16, TEXT2, fmt(t)))
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
               % (X(xmin), Y(0), X(xmax), Y(0), TEXT2))
    out.append('<text x="%.1f" y="%.1f" font-size="12" fill="%s" text-anchor="middle">%s</text>'
               % (x0 + left + pw / 2, y0 + h - 8, TEXT2, escape(p["xlabel"])))
    out.append('<text x="%.1f" y="%.1f" font-size="12" fill="%s" text-anchor="middle" '
               'transform="rotate(-90 %.1f %.1f)">%s</text>'
               % (x0 + 14, y0 + top + ph / 2, TEXT2, x0 + 14, y0 + top + ph / 2, escape(p["ylabel"])))
    for s in p["series"]:
        xs = s["xs"]
        if s.get("theory"):
            pts = " ".join("%.1f,%.1f" % (X(x), Y(y)) for x, y in zip(xs, s["theory"]) if y <= ymax * 1.0001)
            dense = s.get("theory_curve")
            if dense:
                pts = " ".join("%.1f,%.1f" % (X(x), Y(y)) for x, y in dense if y <= ymax * 1.0001)
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2" '
                       'stroke-linejoin="round"/>' % (pts, s["color"]))
        for x, y, ty in zip(xs, s["measured"], s.get("theory") or [None] * len(xs)):
            if y > ymax:
                continue
            tip = "%s · α=%s · 실험 %.2f" % (s["name"], fmt(x), y)
            if ty is not None:
                tip += " · 이론 %.2f" % ty
            out.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="%s" stroke-width="2">'
                       "<title>%s</title></circle>" % (X(x), Y(y), s["color"], SURFACE, escape(tip)))
        i = s.get("label_at", len(xs) - 1)
        ly = s["measured"][i] if s["measured"][i] <= ymax else ymax
        out.append('<text x="%.1f" y="%.1f" font-size="12" fill="%s" text-anchor="end">%s</text>'
                   % (X(xs[i]) - 8, Y(ly) - 10 + s.get("label_dy", 0), TEXT, escape(s["name"])))
    return out


def legend(x, y, items):
    """items: (이름, 색) — 선과 점 모양을 같이 보여 준다."""
    out = []
    cx = x
    for name, color in items:
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>'
                   % (cx, y, cx + 22, y, color))
        out.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="%s" stroke-width="2"/>'
                   % (cx + 11, y, color, SURFACE))
        out.append('<text x="%.1f" y="%.1f" font-size="12" fill="%s">%s</text>'
                   % (cx + 28, y + 4, TEXT, escape(name)))
        cx += 48 + 12.5 * len(name)
    return out


def write_svg(path, panels, width, height, title, note, legend_items):
    n = len(panels)
    pw = width / n
    body = []
    body.append('<rect width="%d" height="%d" fill="%s"/>' % (width, height, SURFACE))
    body.append('<text x="16" y="24" font-size="16" font-weight="700" fill="%s">%s</text>'
                % (TEXT, escape(title)))
    body.append('<text x="16" y="44" font-size="12" fill="%s">%s</text>' % (TEXT2, escape(note)))
    body.extend(legend(16, 64, legend_items))
    for k, p in enumerate(panels):
        body.extend(panel(k * pw, 76, pw, height - 76, p))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
           'font-family="Noto Sans KR, Apple SD Gothic Neo, Malgun Gothic, sans-serif">\n%s\n</svg>\n'
           % (width, height, width, height, "\n".join(body)))
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
