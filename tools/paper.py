"""UI에 쓰는 종이 조각(SVG). gfx2.css의 paper(#색,모양)을 border-image용 그림 주소로 바꾼다.
모양: cut 가위로 반듯하게 · torn 손으로 찢은 · zig 핑킹가위 · frame 색종이 위에 흰 종이 · tag 끈 달린 꼬리표처럼 한쪽이 뾰족"""
import random, re, urllib.parse
def _edge(style, inset, seed):
    r = random.Random(seed); a, b = 4 + inset, 88 - inset; pts = []
    def side(p, q, horiz, out):
        n = {"torn": 13, "zig": 14}.get(style, 3)
        for i in range(n):
            t = i / n; x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            j = (r.uniform(-1.5, 1.5) if style == "torn" else ((2.6 if i % 2 else 0) if style == "zig" else (0 if i == 0 else r.uniform(-.8, .8))))
            pts.append((x, y + j * out) if horiz else (x + j * out, y))
    j = lambda: r.uniform(-1.3, 1.3)
    c = [(a + j(), a + j()), (b + j(), a + j()), (b + j(), b + j()), (a + j(), b + j())]
    side(c[0], c[1], True, 1); side(c[1], c[2], False, -1); side(c[2], c[3], True, -1); side(c[3], c[0], False, 1)
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
def paper(col, style):
    seed = hash_(col + style); out = _edge("cut" if style == "frame" else style, 0, seed)
    s = f'<path d="{out}" transform="translate(2.6 4)" fill="#2c1620" fill-opacity=".3"/>'
    if style == "frame":
        s += f'<path d="{out}" fill="#fffdf6"/><path d="{_edge("cut", 1.6, seed)}" fill="{col}"/><path d="{_edge("cut", 6.4, seed + 1)}" fill="#fffaf0"/>'
    elif style == "torn":
        s += f'<path d="{out}" fill="#fffdf6"/><path d="{_edge("torn", 3.4, seed + 1)}" fill="{col}"/>'
    else:
        s += f'<path d="{out}" fill="#fffdf6"/><path d="{_edge(style, 2.4, seed)}" fill="{col}"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">{s}</svg>'
    return 'url("data:image/svg+xml,' + urllib.parse.quote(svg, safe="/:=' ()<>").replace("%22", "'").replace("(", "%28").replace(")", "%29").replace("<", "%3C").replace(">", "%3E") + '")'
def hash_(s):
    h = 7
    for ch in s: h = (h * 131 + ord(ch)) % 1000003
    return h
def expand(css):
    return re.sub(r"paper\((#[0-9a-fA-F]{6}),\s*(\w+)\)", lambda m: paper(m[1], m[2]), css)
