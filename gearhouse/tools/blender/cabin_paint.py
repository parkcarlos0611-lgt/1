# The cabin's own picture (docs/systems/119 section 16, 117 section 26): the flat detail of a cabin painted on one sheet
# a car, in the drift games' simple manner (soft blocks of tone for vents, keys, displays, wood, cloth; no lettering, no
# maker's mark), laid on simple surfaces by the Blender cabins (tools/blender/interior_lib.py Cabin.add `paint`).
# The game multiplies the picture into a part's colour (docs/systems/132 section 3), so a region for a part that takes
# the trim's colour is a grey modulation near white, and a region for a part painted whole stands on a white part.
# A region is drawn in mm about its middle (a to the right, b up), at its own pixels a mm, supersampled and softened.
import math, base64, io, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def rgb(c):
    if isinstance(c, str): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(int(v) for v in c)
def mix(a, b, t): a, b = rgb(a), rgb(b); return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

class Region:
    def __init__(s, sheet, name, px, py, pw, ph, w, h):
        s.sheet, s.name, s.px, s.py, s.pw, s.ph, s.w, s.h = sheet, name, px, py, pw, ph, w, h; s.k = sheet.SS
        s.im = Image.new('RGB', (pw * s.k, ph * s.k), (255, 255, 255)); s.d = ImageDraw.Draw(s.im); s.sx = pw * s.k / w; s.sy = ph * s.k / h
    def X(s, a): return (a + s.w / 2) * s.sx
    def Y(s, b): return (s.h / 2 - b) * s.sy
    def fill(s, col): s.d.rectangle([0, 0, s.im.width, s.im.height], fill=rgb(col)); return s
    def rect(s, a0, b0, a1, b1, col, r=0.0, outline=None, width=0.0):
        box = [s.X(min(a0, a1)), s.Y(max(b0, b1)), s.X(max(a0, a1)), s.Y(min(b0, b1))]
        s.d.rounded_rectangle(box, radius=max(0, min(r * s.sx, (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)), fill=rgb(col) if col is not None else None, outline=rgb(outline) if outline else None, width=max(1, round(width * s.sx)) if outline else 0); return s
    def disc(s, a, b, r, col, r2=None, outline=None, width=0.0):
        r2 = r if r2 is None else r2; s.d.ellipse([s.X(a - r), s.Y(b + r2), s.X(a + r), s.Y(b - r2)], fill=rgb(col) if col is not None else None, outline=rgb(outline) if outline else None, width=max(1, round(width * s.sx)) if outline else 0); return s
    def line(s, pts, w, col, closed=False):
        q = [(s.X(a), s.Y(b)) for a, b in pts]; q = q + [q[0]] if closed else q; s.d.line(q, fill=rgb(col), width=max(1, round(w * s.sx)), joint='curve'); return s
    def poly(s, pts, col): s.d.polygon([(s.X(a), s.Y(b)) for a, b in pts], fill=rgb(col)); return s
    def arc(s, a, b, r, deg0, deg1, w, col):
        """a ring's band between two clock angles (degrees clockwise from twelve)"""
        n = max(4, int(abs(deg1 - deg0) / 6)); return s.line([(a + r * math.sin(math.radians(deg0 + (deg1 - deg0) * i / n)), b + r * math.cos(math.radians(deg0 + (deg1 - deg0) * i / n))) for i in range(n + 1)], w, col)
    def soften(s, mm):
        """the whole region blurred by `mm` (what is drawn after stays crisp)"""
        s.im = s.im.filter(ImageFilter.GaussianBlur(mm * s.sx)); s.d = ImageDraw.Draw(s.im); return s
    def shade(s, fn):
        """every pixel times fn(a, b) (arrays in mm): a gradient, a grain, a weave"""
        a = (np.arange(s.im.width) + 0.5) / s.sx - s.w / 2; b = s.h / 2 - (np.arange(s.im.height) + 0.5) / s.sy; A, B = np.meshgrid(a, b)
        m = fn(A, B); m = m[..., None] if m.ndim == 2 else m; s.im = Image.fromarray(np.clip(np.asarray(s.im, dtype=np.float32) * m, 0, 255).astype(np.uint8)); s.d = ImageDraw.Draw(s.im); return s
    def uv(s, a, b):
        """the sheet's coordinates (u, v up) of a point of the region"""
        return ((s.px + (a / s.w + 0.5) * s.pw) / s.sheet.W, 1 - (s.py + (0.5 - b / s.h) * s.ph) / s.sheet.H)
    def inside(s, a, b, e=0.6): return abs(a) <= s.w / 2 + e and abs(b) <= s.h / 2 + e

class Sheet:
    def __init__(s, W=1024, H=1024, SS=3, seed=7):
        s.W, s.H, s.SS = W, H, SS; s.im = Image.new('RGB', (W, H), (255, 255, 255)); s.regions = {}; s.rng = np.random.default_rng(seed)
    WHITE = property(lambda s: (3.5 / s.W, 1 - 3.5 / s.H))      # a part's faces that take no picture: the white corner
    def region(s, name, w, h, ppm, pad=2):
        """a region `w` by `h` mm at `ppm` pixels a mm; its place on the sheet is found when the sheet is packed"""
        r = Region(s, name, 0, 0, max(4, round(w * ppm)), max(4, round(h * ppm)), w, h); r.pad = pad; s.regions[name] = r; return r
    def pack(s):
        """the regions' places: the tallest first, each at the lowest place of a skyline where it fits (the white corner kept clear)"""
        sky = [0] * s.W
        for x in range(10): sky[x] = 10
        for r in sorted(s.regions.values(), key=lambda r: -r.ph):
            w, h = r.pw + 2 * r.pad, r.ph + 2 * r.pad; best = None
            for x in range(0, s.W - w + 1, 2):
                y = max(sky[x:x + w])
                if best is None or y < best[0]: best = (y, x)
            if best is None or best[0] + h > s.H: raise RuntimeError('the sheet is full at ' + r.name)
            y, x = best; r.px, r.py = x + r.pad, y + r.pad
            for i in range(x, x + w): sky[i] = y + h
        s.used = max(sky)
    def noise(s, shape, blur):
        """soft noise 0..1 (a blurred field of random numbers, stretched to its range)"""
        n = Image.fromarray((s.rng.random(shape) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)); a = np.asarray(n, dtype=np.float32); return (a - a.min()) / max(1e-6, a.max() - a.min())
    def compose(s):
        for r in s.regions.values():
            small = np.asarray(r.im.resize((r.pw, r.ph), Image.LANCZOS)); p = r.pad; s.im.paste(Image.fromarray(np.pad(small, ((p, p), (p, p), (0, 0)), mode='edge')), (r.px - p, r.py - p))
        s.im.paste((255, 255, 255), (0, 0, 8, 8)); return s.im
    def save(s, png, js=None):
        im = s.compose().quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) if js else s.compose(); im.save(png, optimize=True)
        if js: json.dump({'w': s.W, 'h': s.H, 'url': 'data:image/png;base64,' + base64.b64encode(open(png, 'rb').read()).decode()}, open(js, 'w'), separators=(',', ':'))
        import os; print('sheet', png, os.path.getsize(png), 'bytes', 'used to row', s.used, 'of', s.H)

# ---- the common pictures ---------------------------------------------------------------------------------------------
def wood(sheet, r, tone=1.0, along='a', burr=1.0):
    """a dark burr veneer as a modulation: long soft figure along the panel with slow swirls, a few lighter flecks"""
    r.fill((255, 255, 255)); H, W = r.im.height, r.im.width; n1 = sheet.noise((H, W), 9 * r.k * burr); n2 = sheet.noise((H, W), 2.2 * r.k); n3 = sheet.noise((H, W), 22 * r.k)
    def fn(A, B):
        t = (B if along == 'a' else A) / 7.0; g = 0.5 + 0.5 * np.sin(2 * math.pi * (t + n1 * 5.0 * burr + n3 * 3.0)); g = g ** 1.5
        m = 0.62 + 0.3 * g + 0.1 * (n2 - 0.5); return np.stack([m * tone * 1.02, m * tone, m * tone * 0.97], -1)
    return r.shade(fn).soften(0.5)
def slats(r, a0, b0, a1, b1, n=4, vertical=False, ground='#050506', slat='#2c2d31', rad=3.0, tab=True):
    """a vent as a picture: a dark mouth, soft slats across it, a small tab in its middle"""
    r.rect(a0, b0, a1, b1, ground, rad)
    for i in range(n):
        t = (i + 0.5) / n
        if vertical: x = a0 + (a1 - a0) * t; r.rect(x - (a1 - a0) / n * 0.28, b0 + 2, x + (a1 - a0) / n * 0.28, b1 - 2, slat, 1)
        else: z = b0 + (b1 - b0) * t; r.rect(a0 + 2, z - (b1 - b0) / n * 0.28, a1 - 2, z + (b1 - b0) / n * 0.28, slat, 1)
    if tab: r.rect((a0 + a1) / 2 - 6, (b0 + b1) / 2 - 4.5, (a0 + a1) / 2 + 6, (b0 + b1) / 2 + 4.5, '#3a3b40', 1.5)
    return r
def keys(r, a0, b0, a1, b1, nx, ny, col='#2a2b2f', gap=1.6, mark='#8d9096', rad=1.2, lit=None):
    """a block of keys: soft tiles, each with a small pale bar where its legend would be (no lettering)"""
    w = (a1 - a0) / nx; h = (b1 - b0) / ny
    for j in range(ny):
        for i in range(nx):
            x0, z0 = a0 + i * w + gap / 2, b0 + j * h + gap / 2; r.rect(x0, z0, x0 + w - gap, z0 + h - gap, col, rad)
            if mark: r.rect(x0 + (w - gap) * 0.28, z0 + (h - gap) * 0.42, x0 + (w - gap) * 0.72, z0 + (h - gap) * 0.58, lit[0] if lit and (i, j) in lit[1] else mark, 0.4)
    return r
def cloth(sheet, r, pleats=0, seam=10.0, depth=0.16, vertical=False, weave=0.05):
    """a seat's or a card's panel as a modulation: a soft weave, pleats across it, a stitched seam round it"""
    r.fill((255, 255, 255)); H, W = r.im.height, r.im.width; n = sheet.noise((H, W), 1.0 * r.k); n2 = sheet.noise((H, W), 14 * r.k)
    r.shade(lambda A, B: 1 - weave * 2 * (n - 0.5) - 0.06 * (n2 - 0.5) - 0.03)
    if seam: r.rect(-r.w / 2 + seam, -r.h / 2 + seam, r.w / 2 - seam, r.h / 2 - seam, None, 14, outline=mix('#ffffff', '#000000', depth * 2.2), width=2.2)
    for i in range(pleats):
        t = (i + 1) / (pleats + 1) - 0.5
        if vertical: r.line([(t * (r.w - 2 * seam), -r.h / 2 + seam + 3), (t * (r.w - 2 * seam), r.h / 2 - seam - 3)], 2.6, mix('#ffffff', '#000000', depth * 1.8))
        else: r.line([(-r.w / 2 + seam + 3, t * (r.h - 2 * seam)), (r.w / 2 - seam - 3, t * (r.h - 2 * seam))], 2.6, mix('#ffffff', '#000000', depth * 1.8))
    return r.soften(1.6)
