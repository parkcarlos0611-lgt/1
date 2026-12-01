# A small drafting kit on PIL: white sheets, views in millimetres, dimension lines with arrows, numbers and a source tag.
# Every dimension drawn is looked up in the measure table (data.M) by its id and logged, so a sheet's picture and its
# numbers in dims.json cannot differ.
import math, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, 'tools/drawings/n33'); import bp
SS = 2                                    # supersampling
W, H = 2400, 1700                         # a sheet, final pixels
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
SRC_COL = {'BP-S': (20, 80, 190), 'BP-F': (0, 130, 135), 'BP-R': (110, 60, 180), 'BP-P': (30, 125, 50), 'PH-M': (190, 90, 0), 'PH-B': (190, 90, 0), 'PH-R': (190, 90, 0),
           'PH-T': (190, 90, 0), 'PH-S': (190, 90, 0), 'SPEC': (0, 0, 0), 'SPEC~': (90, 90, 90), 'MISSING': (215, 0, 30)}
INK, GREY, LIGHT = (20, 20, 20), (120, 120, 120), (200, 205, 210)
_fc = {}
def font(sz):
    k = int(sz * SS)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONT, k)
    return _fc[k]
_clean = None
def clean_bp():
    """the blueprint's ink without its stipple (a dark pixel stays when its 7 x 7 neighbourhood holds 7 or more)"""
    global _clean
    if _clean is None:
        A = bp.arr(); ink = (A < 150).astype(int); P = np.pad(ink, 3); c = sum(P[i:i + ink.shape[0], j:j + ink.shape[1]] for i in range(7) for j in range(7))
        keep = (ink == 1) & (c >= 7); out = np.where(keep, np.minimum(A, 110), 255).astype(np.uint8); _clean = Image.fromarray(out, 'L')
    return _clean

class Sheet:
    def __init__(self, no, name, title, sub=''):
        self.no, self.name, self.title = no, name, title; self.im = Image.new('RGB', (W * SS, H * SS), 'white'); self.d = ImageDraw.Draw(self.im); self.dims = []
        self.rect(14, 14, W - 14, H - 14, INK, 2); self.rect(14, 14, W - 14, 74, INK, 2)
        self.text(30, 22, '%02d  %s' % (no, title), 30); self.text(W - 30, 24, 'N33 치수 도면  ·  mm  ·  x: 코끝→뒤(앞바퀴 중심 = 950), y: 중심선(+y = 차의 왼쪽), z: 지면 위', 16, GREY, anchor='ra')
        if sub: self.text(30, 80, sub, 15, GREY)
        x = 30; self.text(x, H - 40, '출처:', 14, INK); x += 46
        for k, t in (('SPEC', '공표 제원'), ('SPEC~', '공표값(저장소 밖, 확인 필요)'), ('BP-S', '도면 측면 픽셀'), ('BP-F', '도면 정면'), ('BP-R', '도면 후면'), ('BP-P', '도면 평면'), ('PH-M', '사진 카메라 판독(M 박물관 · B 파랑 · R 빨강 · T 테일 확대)'), ('MISSING', '자료 없음')):
            self.text(x, H - 40, k, 14, SRC_COL[k]); x += self.tw(k, 14) + 5; self.text(x, H - 40, t, 13, GREY); x += self.tw(t, 13) + 18
        self.text(W - 30, H - 40, '[Cn] = 자료끼리 충돌, 문서 140 §3', 13, GREY, anchor='ra')
    def tw(self, s, sz): return self.d.textlength(s, font=font(sz)) / SS
    def text(self, x, y, s, sz=14, col=INK, anchor='la'): self.d.text((x * SS, y * SS), s, fill=col, font=font(sz), anchor=anchor)
    def rect(self, x0, y0, x1, y1, col=INK, w=1, fill=None): self.d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], outline=col, width=int(w * SS), fill=fill)
    def line(self, pts, col=INK, w=1.0): self.d.line([(x * SS, y * SS) for x, y in pts], fill=col, width=max(1, int(round(w * SS))), joint='curve')
    def dash(self, p, q, col=INK, w=1.0, pat=(10, 6)):
        L = math.hypot(q[0] - p[0], q[1] - p[1]); t = 0.0; k = 0
        while t < L:
            s = pat[k % len(pat)]
            if k % 2 == 0: a, b = t / L, min(L, t + s) / L; self.line([(p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a), (p[0] + (q[0] - p[0]) * b, p[1] + (q[1] - p[1]) * b)], col, w)
            t += s; k += 1
    def arrow(self, tip, frm, col, sz=9):
        a = math.atan2(tip[1] - frm[1], tip[0] - frm[0]); p = [(tip[0] - sz * math.cos(a + s * 0.3), tip[1] - sz * math.sin(a + s * 0.3)) for s in (-1, 1)]
        self.d.polygon([(tip[0] * SS, tip[1] * SS)] + [(x * SS, y * SS) for x, y in p], fill=col)
    def vtext(self, x, y, s, sz, col):
        f = font(sz); w = int(self.d.textlength(s, font=f)) + 4; h = int(sz * SS * 1.35); t = Image.new('RGBA', (w, h), (255, 255, 255, 0)); ImageDraw.Draw(t).text((2, 0), s, fill=col, font=f)
        t = t.rotate(90, expand=True); self.im.paste(t, (int(x * SS - t.size[0] / 2), int(y * SS - t.size[1] / 2)), t)
    def label(self, x, y, parts, sz=13, vertical=False, anchor='m'):
        """a run of (text, colour) pieces on a white pad, centred at (x, y)"""
        tot = sum(self.tw(s, sz if i == 0 else sz - 2) + 3 for i, (s, c) in enumerate(parts))
        if vertical:
            self.vtext(x, y, '  '.join(s for s, c in parts), sz, parts[-1][1] if parts[0][1] == INK and len(parts) > 1 else parts[0][1]); return
        x0 = x - tot / 2 if anchor == 'm' else (x if anchor == 'l' else x - tot)
        self.d.rectangle([(x0 - 2) * SS, (y - sz * 0.62) * SS, (x0 + tot) * SS, (y + sz * 0.62) * SS], fill='white')
        for i, (s, c) in enumerate(parts): z = sz if i == 0 else sz - 2; self.text(x0, y, s, z, c, anchor='lm'); x0 += self.tw(s, z) + 3
    def paste(self, im, x, y, w=None, h=None, cap=None):
        if w: im = im.resize((int(w * SS), int(im.size[1] * w * SS / im.size[0])), Image.LANCZOS)
        elif h: im = im.resize((int(im.size[0] * h * SS / im.size[1]), int(h * SS)), Image.LANCZOS)
        self.im.paste(im, (int(x * SS), int(y * SS))); self.rect(x, y, x + im.size[0] / SS, y + im.size[1] / SS, GREY, 1)
        if cap: self.text(x, y + im.size[1] / SS + 4, cap, 12, GREY)
        return im.size[0] / SS, im.size[1] / SS
    def table(self, x, y, cols, rows, sz=13, lh=None, head=True):
        lh = lh or sz * 1.55; xs = [x]
        for c in cols: xs.append(xs[-1] + c[1])
        if head:
            self.rect(x, y, xs[-1], y + lh, GREY, 1, fill=(238, 240, 243))
            for (c, w), xx in zip(cols, xs): self.text(xx + 5, y + lh / 2, c, sz, INK, anchor='lm')
            y += lh
        for r in rows:
            for k, (cell, xx) in enumerate(zip(r, xs)):
                col = INK; s = cell
                if isinstance(cell, tuple): s, col = cell
                self.text(xx + 5, y + lh / 2, str(s), sz, col, anchor='lm')
            self.line([(x, y + lh), (xs[-1], y + lh)], LIGHT, 0.5); y += lh
        return y
    def save(self, path): self.im.resize((W, H), Image.LANCZOS).save(path, optimize=True); return path

class View:
    """a rectangle of the sheet showing a window of two of the car's axes (a across, b up), to one scale"""
    def __init__(s, sheet, M, box, region, title, bpview=None, flip=False, grid=100, under=175, centre=None, ticks=True, scale=None):
        s.S, s.M = sheet, M; s.x, s.y, s.w, s.h = box; s.a0, s.a1, s.b0, s.b1 = region; s.flip = flip
        s.k = scale or min(s.w / (s.a1 - s.a0), s.h / (s.b1 - s.b0)); s.w, s.h = (s.a1 - s.a0) * s.k, (s.b1 - s.b0) * s.k
        if grid:
            for a in np.arange(math.ceil(s.a0 / grid) * grid, s.a1 + 1e-6, grid): p, q = s.to(a, s.b0), s.to(a, s.b1); sheet.line([p, q], (225, 230, 236) if a % (grid * 5) else (198, 206, 216), 0.5)
            for b in np.arange(math.ceil(s.b0 / grid) * grid, s.b1 + 1e-6, grid): p, q = s.to(s.a0, b), s.to(s.a1, b); sheet.line([p, q], (225, 230, 236) if b % (grid * 5) else (198, 206, 216), 0.5)
            if ticks:
                st = grid * 5 if (s.a1 - s.a0) / grid > 14 else grid
                for a in np.arange(math.ceil(s.a0 / st) * st, s.a1 + 1e-6, st): sheet.text(s.to(a, s.b0)[0], s.y + s.h + 3, '%d' % a, 10, (150, 160, 172), anchor='ma')
                st = grid * 5 if (s.b1 - s.b0) / grid > 14 else grid
                for b in np.arange(math.ceil(s.b0 / st) * st, s.b1 + 1e-6, st): sheet.text(s.x - 4, s.to(s.a0, b)[1], '%d' % b, 10, (150, 160, 172), anchor='rm')
        if bpview: s.underlay(bpview, under)
        sheet.text(s.x, s.y - 20, title, 15, INK)
    def to(s, a, b):
        return (s.x + ((s.a1 - a) if s.flip else (a - s.a0)) * s.k, s.y + (s.b1 - b) * s.k)
    def underlay(s, view, tone=175):
        """the blueprint's ink, rectified through the view's own calibration (its two scales differ), as grey linework"""
        v = bp.views()[view]; k = s.k * SS; sg = -1 if s.flip else 1; aa = s.a1 if s.flip else s.a0
        co = (sg / (k * v['ka']), 0, v['o'][0] + (aa - sg * s.x * SS / k) / v['ka'], 0, -1 / (k * v['kb']), v['o'][1] + (s.b1 + s.y * SS / k) / v['kb'])
        u = clean_bp().transform(s.S.im.size, Image.AFFINE, co, Image.BICUBIC, fillcolor=255); m = Image.new('L', s.S.im.size, 0); ImageDraw.Draw(m).rectangle([s.x * SS, s.y * SS, (s.x + s.w) * SS, (s.y + s.h) * SS], fill=255)
        ua = np.asarray(u).astype(float); ua = 255 - (255 - ua) * (255 - tone) / 145.0; u = Image.fromarray(np.clip(ua, 0, 255).astype(np.uint8), 'L')
        base = np.asarray(s.S.im).astype(float); uu = np.asarray(u).astype(float)[..., None] / 255.0; mm = (np.asarray(m) > 0)[..., None]
        s.S.im = Image.fromarray(np.where(mm, base * uu, base).astype(np.uint8), 'RGB'); s.S.d = ImageDraw.Draw(s.S.im)
    # ---- linework
    def _clip(s, p, q):
        # Liang-Barsky: the part of the segment inside the view's window
        t0, t1 = 0.0, 1.0; dx, dy = q[0] - p[0], q[1] - p[1]
        for pp, qq in ((-dx, p[0] - s.a0), (dx, s.a1 - p[0]), (-dy, p[1] - s.b0), (dy, s.b1 - p[1])):
            if pp == 0:
                if qq < 0: return None
            else:
                t = qq / pp
                if pp < 0: t0 = max(t0, t)
                else: t1 = min(t1, t)
        if t0 > t1: return None
        return (p[0] + dx * t0, p[1] + dy * t0), (p[0] + dx * t1, p[1] + dy * t1)
    def line(s, pts, col=INK, w=1.6, closed=False):
        P = list(pts) + ([pts[0]] if closed else [])
        for p, q in zip(P, P[1:]):
            c = s._clip(p, q)
            if c: s.S.line([s.to(*c[0]), s.to(*c[1])], col, w)
    def dash(s, p, q, col=GREY, w=1.0, pat=(9, 5)): s.S.dash(s.to(*p), s.to(*q), col, w, pat)
    def dashline(s, pts, col=GREY, w=1.0, pat=(9, 5), closed=False):
        P = list(pts) + ([pts[0]] if closed else [])
        for p, q in zip(P, P[1:]): s.dash(p, q, col, w, pat)
    def centre(s, p, q): s.S.dash(s.to(*p), s.to(*q), (200, 60, 60), 0.8, (22, 5, 4, 5))
    def circle(s, a, b, r, col=INK, w=1.6, n=72, a0=0, a1=360, dash=False):
        P = [(a + r * math.cos(math.radians(t)), b + r * math.sin(math.radians(t))) for t in np.linspace(a0, a1, n + 1)]
        (s.dashline(P, col, w) if dash else s.line(P, col, w))
    def rrect(s, a0, b0, a1, b1, r=0, col=INK, w=1.6, dash=False):
        r = min(r, abs(a1 - a0) / 2, abs(b1 - b0) / 2); P = []
        for (ca, cb, t0) in ((a1 - r, b1 - r, 0), (a0 + r, b1 - r, 90), (a0 + r, b0 + r, 180), (a1 - r, b0 + r, 270)):
            P += [(ca + r * math.cos(math.radians(t0 + t)), cb + r * math.sin(math.radians(t0 + t))) for t in (0, 22.5, 45, 67.5, 90)] if r else [(ca, cb)]
        (s.dashline(P, col, w, closed=True) if dash else s.line(P, col, w, closed=True)); return P
    def mark(s, a, b, col=INK, r=3):
        p = s.to(a, b); s.S.line([(p[0] - r, p[1]), (p[0] + r, p[1])], col, 1); s.S.line([(p[0], p[1] - r), (p[0], p[1] + r)], col, 1)
    # ---- dimensions
    def _parts(s, id, prefix='', text=None):
        m = s.M[id]; s.S.dims.append(id); col = SRC_COL.get(m['src'].split('+')[0], INK)
        val = '?' if m['v'] is None else (text or (prefix + (('%g' % m['v']) if not isinstance(m['v'], str) else m['v'])))
        tag = m['src'] + (' [%s]' % m['c'] if m.get('c') else '')
        return [(val, INK if m['v'] is not None else SRC_COL['MISSING']), (tag, col)], col
    def dimh(s, a1, a2, b, id, off=28, frm=None, text=None):
        """a horizontal dimension between a1 and a2; its line `off` pixels above (below when negative) the level b"""
        parts, col = s._parts(id, text=text); p1, p2 = s.to(a1, b if frm is None else frm[0]), s.to(a2, b if frm is None else frm[1]); y = s.to(a1, b)[1] - off; S = s.S
        for p in (p1, p2): S.line([(p[0], p[1] - math.copysign(3, off)), (p[0], y - math.copysign(5, off))], col, 0.6)
        S.line([(p1[0], y), (p2[0], y)], col, 0.9);
        if abs(p2[0] - p1[0]) > 26: S.arrow((p1[0], y), (p2[0], y), col); S.arrow((p2[0], y), (p1[0], y), col)
        else:
            for p, q in ((p1, p2), (p2, p1)): S.arrow((p[0], y), (p[0] - (q[0] - p[0]) * 3, y), col, 7)
        tw = sum(S.tw(t, 13) + 3 for t, c in parts); cx = (p1[0] + p2[0]) / 2
        if tw + 8 > abs(p2[0] - p1[0]): cx = max(p1[0], p2[0]) + tw / 2 + 8
        S.label(cx, y - 9 if off > 0 else y + 10, parts)
    def dimv(s, b1, b2, a, id, off=28, frm=None, text=None):
        """a vertical dimension between the levels b1 and b2; its line `off` pixels right of a (left when negative)"""
        parts, col = s._parts(id, text=text); p1, p2 = s.to(a if frm is None else frm[0], b1), s.to(a if frm is None else frm[1], b2); x = s.to(a, b1)[0] + off; S = s.S
        for p in (p1, p2): S.line([(p[0] + math.copysign(3, off), p[1]), (x + math.copysign(5, off), p[1])], col, 0.6)
        S.line([(x, p1[1]), (x, p2[1])], col, 0.9)
        if abs(p2[1] - p1[1]) > 26: S.arrow((x, p1[1]), (x, p2[1]), col); S.arrow((x, p2[1]), (x, p1[1]), col)
        else:
            for p, q in ((p1, p2), (p2, p1)): S.arrow((x, p[1]), (x, p[1] - (q[1] - p[1]) * 3), col, 7)
        tw = sum(S.tw(t, 13) + 3 for t, c in parts)
        if abs(p2[1] - p1[1]) > tw + 10: S.vtext(x - 10 if off < 0 else x + 11, (p1[1] + p2[1]) / 2, parts[0][0] + '  ' + parts[1][0], 13, col if parts[0][1] == INK else parts[0][1])
        else: S.label(x + (8 if off > 0 else -8), min(p1[1], p2[1]) - 10 if abs(p2[1] - p1[1]) > 4 else p1[1] - 10, parts, anchor='l' if off > 0 else 'r')
    def leader(s, a, b, dx, dy, id=None, text=None, prefix='', col=None):
        """a leader from the point (a, b) to a label dx, dy pixels away"""
        p = s.to(a, b); q = (p[0] + dx, p[1] + dy); S = s.S
        if id: parts, c = s._parts(id, prefix, text)
        else: parts, c = [(text, col or INK)], col or GREY
        S.line([p, q], c, 0.8); S.arrow(p, q, c, 8); S.label(q[0] + (4 if dx >= 0 else -4), q[1], parts, anchor='l' if dx >= 0 else 'r')
    def radius(s, a, b, r, ang, id, dx=40, dy=-30, prefix='R'):
        s.leader(a + r * math.cos(math.radians(ang)), b + r * math.sin(math.radians(ang)), dx, dy, id, prefix=prefix)
    def note(s, a, b, text, sz=12, col=GREY, anchor='la'):
        p = s.to(a, b); s.S.text(p[0], p[1], text, sz, col, anchor=anchor)
