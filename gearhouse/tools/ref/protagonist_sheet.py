"""Protagonist concept sheet: flat vector figures in 3-tone band shading with outlines.

Writes an SVG; with --png, renders it to PNG by calling Node Playwright (Chromium).
Usage: python3 tools/ref/protagonist_sheet.py <out.svg> [--png <out.png>]
"""
import re
import sys

SUMI = "#121212"
WASHI = "#f3eee4"
SHU = "#e0401c"
SKIN = "#f1c9a5"
TONES = (0.86, 0.78)  # band shading: mid and side tones (doc 141)

_uid = [0]


def shade(hexcol, k):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def bbox(d):
    nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]
    xs, ys = nums[0::2], nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def ell(cx, cy, rx, ry):
    k = 0.5523
    return (f"M {cx-rx} {cy} C {cx-rx} {cy-ry*k} {cx-rx*k} {cy-ry} {cx} {cy-ry} "
            f"C {cx+rx*k} {cy-ry} {cx+rx} {cy-ry*k} {cx+rx} {cy} "
            f"C {cx+rx} {cy+ry*k} {cx+rx*k} {cy+ry} {cx} {cy+ry} "
            f"C {cx-rx*k} {cy+ry} {cx-rx} {cy+ry*k} {cx-rx} {cy} Z")


def mirror(d):
    """Mirror a path about x = 0 (every x coordinate negated)."""
    out, toks = [], re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", d)
    i = 0
    xturn = True
    for t in toks:
        if t.isalpha():
            out.append(t)
            xturn = True
            continue
        v = float(t)
        out.append(f"{-v:g}" if xturn else f"{v:g}")
        xturn = not xturn
    return " ".join(out)


def part(d, col, sw=2.2, band=True, split=0.5):
    """Flat fill, then mid and side tone bands on the shadow (right) side, then outline."""
    _uid[0] += 1
    cid = f"c{_uid[0]}"
    x0, y0, x1, y1 = bbox(d)
    w = x1 - x0
    s = f'<clipPath id="{cid}"><path d="{d}"/></clipPath><g clip-path="url(#{cid})">'
    s += f'<path d="{d}" fill="{col}"/>'
    if band:
        xa = x0 + w * split
        xb = x0 + w * (split + (1 - split) * 0.55)
        s += f'<rect x="{xa}" y="{y0-5}" width="{x1-xa+5}" height="{y1-y0+10}" fill="{shade(col, TONES[0])}"/>'
        s += f'<rect x="{xb}" y="{y0-5}" width="{x1-xb+5}" height="{y1-y0+10}" fill="{shade(col, TONES[1])}"/>'
    s += "</g>"
    if sw:
        s += (f'<path d="{d}" fill="none" stroke="{SUMI}" stroke-width="{sw}" '
              f'stroke-linejoin="round" stroke-linecap="round"/>')
    return s


def line(d, w=2.0, col=SUMI):
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


# ---- shared body pieces (origin: top of head, centre; ~5.4 heads tall) ----
FACE = "M -24 18 Q -26 44 -14 56 L 0 64 L 14 56 Q 26 44 24 18 Q 22 2 0 0 Q -22 2 -24 18 Z"
EAR = ell(-25, 37, 4, 7)
NECK = "M -7 58 L -7 76 L 7 76 L 7 58 Z"
SLEEVE = "M -46 80 Q -62 86 -64 112 L -68 196 L -44 198 L -42 114 Z"
HAND = ell(-56, 206, 9, 11)
TORSO = "M -16 72 L -48 79 Q -58 86 -58 102 L -60 188 L 60 188 L 58 102 Q 58 86 48 79 L 16 72 Z"
PANTS = "M -46 184 L 46 184 L 50 318 L 6 318 L 0 226 L -6 318 L -50 318 Z"
SHOE = "M -54 314 L -8 314 L -5 332 Q -5 342 -14 342 L -58 342 Q -64 342 -62 330 Z"


def face(iris):
    s = part(EAR, SKIN) + part(mirror(EAR), SKIN) + part(FACE, SKIN, split=0.62)
    for m in (False, True):
        eye = "M -18 36 Q -12 30 -5 34 L -5 44 Q -12 47 -17 43 Z"
        lash = "M -20 35 Q -12 27 -3 32"
        brow = "M -19 25 Q -12 22 -5 24"
        hl = ell(-9, 37, 2.2, 2.6)
        if m:
            eye, lash, brow, hl = map(mirror, (eye, lash, brow, hl))
        s += f'<path d="{eye}" fill="{iris}" stroke="{SUMI}" stroke-width="1.4"/>'
        s += f'<path d="{hl}" fill="{WASHI}"/>'
        s += line(lash, 3.2) + line(brow, 2.6)
    s += line("M 1 47 L 3 49", 1.4) + line("M -4 54 Q 0 55.5 5 53", 1.8)
    return s


def legs(pants, shoe, sole):
    s = part(PANTS, pants, split=0.55)
    s += line("M 0 226 L 0 200", 1.6)
    for m in (False, True):
        d = mirror(SHOE) if m else SHOE
        s += part(d, shoe, band=not m)
        sd = "M -60 336 L -6 336" if not m else "M 6 336 L 60 336"
        s += line(sd, 3, sole)
    return s


def arms(sleeve, cuff):
    s = ""
    for m in (False, True):
        sl, hd = (mirror(SLEEVE), mirror(HAND)) if m else (SLEEVE, HAND)
        s += part(sl, sleeve, split=0.35 if not m else 0.5)
        cf = "M -68 186 L -44 188 L -44 198 L -68 196 Z"
        s += part(mirror(cf) if m else cf, cuff, band=False)
        s += part(hd, SKIN, band=m)
    return s


# ---- the three variants ----
def variant_a():
    """Varsity jacket + backwards cap (signature: vermilion cap)."""
    body, sleeve, hair, jeans = "#2b3a67", WASHI, "#3a2a22", "#5b7fb0"
    s = legs(jeans, WASHI, SHU) + part(NECK, SKIN) + arms(sleeve, SHU)
    s += part(TORSO, body, split=0.6)
    s += part("M -16 72 L 0 90 L 16 72 Z", WASHI, band=False)
    s += part("M -60 176 L 60 176 L 60 188 L -60 188 Z", SHU, band=False)
    s += line("M -60 182 L 60 182", 1.4, WASHI)
    s += line("M 0 90 L 0 176", 1.6)
    for y in (108, 130, 152):
        s += f'<circle cx="5" cy="{y}" r="2.2" fill="{WASHI}" stroke="{SUMI}" stroke-width="1"/>'
    s += part("M -40 104 L -18 104 L -18 128 L -40 128 Z", WASHI, band=False, sw=1.6)
    s += f'<text x="-29" y="123" font-size="17" text-anchor="middle" font-family="IPAGothic" font-weight="bold" fill="{SHU}">歯</text>'
    s += part("M -27 24 L -29 42 L -22 32 Z", hair, band=False)
    s += part(mirror("M -27 24 L -29 42 L -22 32 Z"), hair, band=False)
    s += face("#3b2a20")
    s += part("M -22 20 L -16 28 L -10 21 L -4 29 L 2 21 L 8 28 L 14 21 L 20 27 L 24 20 Z", hair, band=False)
    cap = "M -28 23 Q -30 -8 0 -9 Q 30 -8 28 23 Q 0 13 -28 23 Z"
    s += part("M 18 -2 Q 40 0 44 14 L 26 14 Z", shade(SHU, 0.86))  # brim at back, peeking
    s += part(cap, SHU, split=0.6)
    s += part("M -9 18 Q 0 9 9 18 Q 0 16 -9 18 Z", hair, band=False, sw=1.4)
    return s, dict(cap=SHU, top=SHU, jacket=body, legs=jeans)


def variant_b():
    """Oversized work jacket + beanie (signature: ochre jacket)."""
    body, collar, hair, cargo, beanie = "#c8902e", "#5a3a22", "#4a2e1e", "#6b6a4a", "#26262a"
    s = legs(cargo, SHU, WASHI)
    for m in (False, True):
        p = "M -50 236 L -34 236 L -33 262 L -51 262 Z"
        s += part(mirror(p) if m else p, cargo, band=m, sw=1.6)
    s += part(NECK, SKIN) + arms(body, collar)
    s += part(TORSO, body, split=0.6)
    s += part("M -16 72 L 0 92 L 16 72 Z", "#8a8f96", band=False)
    s += part("M -24 72 L -6 98 L -10 74 Z", collar, band=False)
    s += part(mirror("M -24 72 L -6 98 L -10 74 Z"), collar, band=False)
    s += line("M 0 92 L 0 188", 1.6)
    for x0 in (-44, 16):
        s += part(f"M {x0} 112 L {x0+28} 112 L {x0+28} 140 L {x0} 140 Z", body, band=x0 > 0, sw=1.6)
    s += line("M -40 124 L -24 124", 1.2) + line("M -36 112 L -36 108 L -34 108", 1.4)
    s += part("M -30 24 L -32 56 L -22 48 L -21 30 Z", hair, band=False)
    s += part(mirror("M -30 24 L -32 56 L -22 48 L -21 30 Z"), hair, band=False)
    s += face("#4a3020")
    s += part("M -24 24 L -17 34 L -10 25 L -3 31 L 5 25 L 12 32 L 18 25 L 23 33 L 25 24 Z", hair, band=False)
    s += part("M -28 18 Q -30 -12 0 -14 Q 30 -12 28 18 Z", beanie, split=0.6)
    s += part("M -30 12 L 30 12 L 30 26 L -30 26 Z", beanie, split=0.6)
    s += part("M -24 16 L -12 16 L -12 22 L -24 22 Z", SHU, band=False, sw=1.2)
    return s, dict(cap=beanie, top=beanie, jacket=body, legs=cargo)


def variant_c():
    """Open MA-1 flight jacket, no hat, tall swept hair with a bleached streak (signature: lining vermilion)."""
    body, rib, hair, jeans = "#55603e", "#26262a", "#1c2230", "#2e2e34"
    s = legs(jeans, WASHI, SHU)
    s += part("M -50 300 L -6 300 L -6 318 L -50 318 Z", WASHI, band=False, sw=1.6)  # high-top collars
    s += part(mirror("M -50 300 L -6 300 L -6 318 L -50 318 Z"), shade(WASHI, 0.86), band=False, sw=1.6)
    s += part(NECK, SKIN) + arms(body, rib)
    s += part(TORSO, body, split=0.6)
    s += part("M -14 74 L 14 74 L 13 186 L -13 186 Z", WASHI, band=False)  # tee
    s += part("M -9 104 L 9 104 L 9 122 L -9 122 Z", SHU, band=False, sw=1.2)
    s += part("M -17 74 L -14 74 L -13 186 L -19 186 Z", SHU, band=False, sw=1.2)  # lining
    s += part(mirror("M -17 74 L -14 74 L -13 186 L -19 186 Z"), SHU, band=False, sw=1.2)
    s += part("M -60 176 L -19 176 L -19 188 L -60 188 Z", rib, band=False)
    s += part("M 19 176 L 60 176 L 60 188 L 19 188 Z", rib, band=False)
    s += part("M -26 70 Q 0 80 26 70 L 22 78 Q 0 86 -22 78 Z", rib, band=False)
    s += part("M -52 96 L -40 92 L -38 102 L -50 106 Z", "#7a8462", band=False, sw=1.4)  # sleeve pocket
    s += face("#2a3040")
    back = ("M -26 34 L -31 10 L -24 -14 L -14 -5 L -8 -30 L 3 -10 L 14 -28 L 17 -6 L 30 -16 L 29 10 L 26 34 "
            "Q 22 14 0 13 Q -22 14 -26 34 Z")
    s += part(back, hair, split=0.6)
    s += part("M 3 -10 L 14 -28 L 13 11 L 5 12 Z", "#d9c48a", band=False, sw=1.4)
    s += part("M -24 22 L -12 13 L -17 36 Z", hair, band=False)
    s += part("M 8 13 L 22 18 L 19 34 Z", hair, band=False)
    return s, dict(cap=hair, top=hair, jacket=body, legs=jeans)


def topdown(c, s=1.0):
    """Tiny 3/4 top-down figure facing the camera (south)."""
    g = f'<g transform="scale({s})">'
    g += f'<path d="{ell(0, 30, 11, 4)}" fill="#000" opacity="0.25"/>'
    g += part("M -8 18 L 8 18 L 8 29 L -8 29 Z", c["legs"], sw=1.2, band=False)
    g += part(ell(0, 12, 12, 9), c["jacket"], sw=1.2)
    g += part(ell(0, 6, 6, 5), SKIN, sw=1.2, band=False)
    g += part(ell(0, 1, 7.5, 6.5), c["top"], sw=1.2)
    return g + "</g>"


def topdown_tile(c, x, y, w=230, h=150):
    s = f'<g transform="translate({x},{y})"><rect width="{w}" height="{h}" fill="#6a6a6a"/>'
    s += f'<rect y="{h-22}" width="{w}" height="4" fill="{WASHI}" opacity="0.8"/>'
    # car at the same scale (about 22 px per metre)
    s += f'<g transform="translate(14,26)">{part("M 0 8 Q 0 0 10 0 L 86 0 Q 97 0 97 10 L 97 38 Q 97 46 88 46 L 9 46 Q 0 46 0 38 Z", "#b9bcc2", sw=1.6)}'
    s += part("M 30 6 L 70 6 L 74 40 L 28 40 Z", "#3a4048", sw=1.2, band=False) + "</g>"
    s += f'<g transform="translate(126,62)">{topdown(c, 1.0)}</g>'
    s += f'<g transform="translate(186,58)">{topdown(c, 2.4)}</g>'
    s += f'<text x="126" y="{h-6}" font-size="11" fill="{WASHI}" font-family="IPAGothic" text-anchor="middle">1x</text>'
    s += f'<text x="186" y="{h-6}" font-size="11" fill="{WASHI}" font-family="IPAGothic" text-anchor="middle">2.4x</text>'
    return s + "</g>"


def column(i, fn, letter, title, name, sig):
    fig, c = fn()
    X = 30 + i * 500
    s = f'<g transform="translate({X},110)">'
    s += f'<rect width="470" height="760" fill="{WASHI}"/>'
    s += f'<rect width="64" height="64" fill="{SUMI}"/><text x="32" y="46" font-size="40" fill="{WASHI}" text-anchor="middle" font-family="IPAGothic" font-weight="bold">{letter}</text>'
    s += f'<text x="80" y="30" font-size="22" fill="{SUMI}" font-family="IPAGothic" font-weight="bold">{title}</text>'
    s += f'<text x="80" y="56" font-size="15" fill="#555" font-family="IPAGothic">{name}</text>'
    s += f'<g transform="translate(120,128) scale(1.55)">{fig}</g>'
    # portrait crop (kanban frame)
    _uid[0] += 1
    pid = f"p{_uid[0]}"
    s += f'<clipPath id="{pid}"><rect x="245" y="90" width="210" height="230"/></clipPath>'
    s += f'<rect x="245" y="90" width="210" height="230" fill="{SUMI}"/>'
    s += f'<g clip-path="url(#{pid})"><g transform="translate(350,150) scale(2.6)">{fig}</g></g>'
    s += f'<rect x="245" y="90" width="26" height="74" fill="{SHU}"/><text x="258" y="122" font-size="18" fill="{WASHI}" text-anchor="middle" font-family="IPAGothic">顔</text>'
    s += topdown_tile(c, 235, 345)
    # palette chips
    for k, col in enumerate(sig):
        s += f'<rect x="{245+k*44}" y="520" width="36" height="36" fill="{col}" stroke="{SUMI}" stroke-width="1.5"/>'
    s += f'<rect x="245" y="562" width="36" height="5" fill="{SHU}"/>'
    s += f'<text x="245" y="586" font-size="12" fill="#555" font-family="IPAGothic">첫 칩 = 대표색</text>'
    return s + "</g>"


def sheet():
    cols = [
        (variant_a, "A", "바시티 + 뒤로 쓴 캡", "캡 = 주색, 남색 몸판·종이색 소매", [SHU, "#2b3a67", WASHI, "#5b7fb0"]),
        (variant_b, "B", "워크 재킷 + 비니", "황토 재킷, 먹 비니, 카고", ["#c8902e", "#26262a", "#5a3a22", "#6b6a4a"]),
        (variant_c, "C", "MA-1 + 세운 머리", "올리브 몸판, 주색 안감, 탈색 한 가닥", ["#55603e", SHU, "#1c2230", "#d9c48a"]),
    ]
    body = "".join(column(i, *c) for i, c in enumerate(cols))
    head = (f'<rect width="1530" height="84" fill="{SUMI}"/>'
            f'<rect x="30" y="14" width="56" height="56" fill="{SHU}"/>'
            f'<text x="58" y="55" font-size="36" fill="{WASHI}" text-anchor="middle" font-family="IPAGothic" font-weight="bold">主</text>'
            f'<text x="104" y="52" font-size="28" fill="{WASHI}" font-family="IPAGothic" font-weight="bold">주인공 시안 · 90년대 거리 옷 · 3톤 밴드 + 외곽선</text>'
            f'<text x="1500" y="52" font-size="15" fill="#bbb" text-anchor="end" font-family="IPAGothic">정면 전신 · 얼굴 크롭 · 게임 배율 위에서 본 모습</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1530" height="900" viewBox="0 0 1530 900">'
            f'<rect width="1530" height="900" fill="#d9d3c7"/>{head}{body}</svg>')


if __name__ == "__main__":
    out = sys.argv[1]
    svg = sheet()
    open(out, "w").write(svg)
    if "--png" in sys.argv:
        png = sys.argv[sys.argv.index("--png") + 1]
        import os, subprocess
        js = ("const {chromium}=require('playwright');const fs=require('fs');(async()=>{"
              "const b=await chromium.launch();const p=await b.newPage({viewport:{width:1530,height:900}});"
              "await p.setContent('<html><body style=\\'margin:0\\'>'+fs.readFileSync(process.argv[1],'utf8')+'</body></html>');"
              "await p.screenshot({path:process.argv[2]});await b.close();})();")
        subprocess.run(["node", "-e", js, os.path.abspath(out), os.path.abspath(png)], check=True,
                       cwd=os.path.dirname(os.path.abspath(__file__)))
