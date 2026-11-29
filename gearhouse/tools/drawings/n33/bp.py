# The four-view line drawing as calibrated millimetre frames, and the tools to read it:
#   python3 tools/drawings/n33/bp.py calib                      print the calibration measured off the drawing
#   python3 tools/drawings/n33/bp.py crop <view> a0 a1 b0 b1 out.png [scale] [grid mm]
#   python3 tools/drawings/n33/bp.py scan <view> a|b <at> <lo> <hi>   ink crossings along one line, in mm
# Frame: x from the nose back with the front wheel centre at 950 by definition, y from the centre line (+y = the
# car's LEFT), z up from the ground. view: side (a = x, b = z) | plan (a = x, b = |y|) | front, rear (a = y on the
# page, b = z). On the page: side = the car's left side, nose left; front view page-left = the car's right;
# rear view page-left = the car's left; plan page-up = the car's right (steering wheel and fuel lid are there).
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
BP = 'docs/reference/bnr33/bp_line_4view_hires.png'
SPEC = dict(length=4675, width=1780, height=1360, wheelbase=2720, trackF=1480, trackR=1490)
_im = None
def image():
    global _im
    if _im is None: _im = Image.open(BP).convert('L')
    return _im
def arr(): return np.asarray(image()).astype(float)

def _edge(v, lo, hi, first=True, thr=150):
    """centre of the first (or last) stroke of ink along a 1-D run, sub-pixel by darkness"""
    idx = [i for i in range(lo, hi) if v[i] < thr]
    if not idx: return None
    i = idx[0] if first else idx[-1]; j = i
    while j + (1 if first else -1) in idx: j += 1 if first else -1
    a, b = sorted((i, j)); w = 255 - v[a:b + 1]; return float((np.arange(a, b + 1) * w).sum() / w.sum())

def circle(cx0, cy0, rs, span=5, step=0.25):
    d = (255 - arr()) / 255; th = np.linspace(0, 2 * np.pi, 360, endpoint=False); best = None
    for r in rs:
        for cx in np.arange(cx0 - span, cx0 + span + 1e-6, step):
            for cy in np.arange(cy0 - span, cy0 + span + 1e-6, step):
                xi = np.clip(np.round(cx + r * np.cos(th)).astype(int), 0, d.shape[1] - 1); yi = np.clip(np.round(cy + r * np.sin(th)).astype(int), 0, d.shape[0] - 1)
                s = d[yi, xi].mean()
                if best is None or s > best[0]: best = (s, cx, cy, r)
    return best[1:]

def measure():
    """every calibration figure, measured off the drawing's ink (pixels)"""
    A = arr(); m = {}
    f = circle(183.5, 210, np.arange(56, 62, 0.25)); r = circle(678, 210, np.arange(56, 62, 0.25))
    # an extreme of the ink over a band of rows (along = 0) or columns (along = 1): the outermost stroke's centre
    def ext(r0, r1, lo, hi, first, along=0):
        e = [_edge(A[q] if along == 0 else A[:, q], lo, hi, first) for q in range(r0, r1)]; e = [x for x in e if x is not None]
        return min(e) if first else max(e)
    m['side'] = dict(wheelF=f, wheelR=r, nose=ext(100, 270, 0, 200, True), tail=ext(60, 270, 700, 882, False),
                     roof=ext(300, 600, 0, 150, True, 1), ground=ext(150, 710, 200, 300, False, 1))
    for v, (c0, c1) in (('front', (0, 440)), ('rear', (441, 882))):
        rows = range(425, 520); L = [_edge(A[q], c0, c1) for q in rows]; R = [_edge(A[q], c0, c1, False) for q in rows]
        w = [b - a for a, b in zip(L, R)]; k = int(np.argmax(w))
        tl = [_edge(A[q], c0, c1) for q in range(560, 578)]; tr = [_edge(A[q], c0, c1, False) for q in range(560, 578)]
        m[v] = dict(bodyL=L[k], bodyR=R[k], bodyRow=rows[k], bodyW=w[k], centre=(L[k] + R[k]) / 2, tyreL=float(np.median(tl)), tyreR=float(np.median(tr)),
                    roof=ext(c0 + 150, c0 + 240, 320, 400, True, 1), ground=ext(c0 + 20, c0 + 360, 500, 600, False, 1))
    cols = [q for q in range(60, 800) if not 335 <= q <= 362]      # the mirrors' columns left out
    T = [_edge(A[:, q], 610, 1000) for q in cols]; B = [_edge(A[:, q], 610, 1000, False) for q in cols]; w = [b - a for a, b in zip(T, B)]
    kf = int(np.argmax([x if c < 400 else 0 for x, c in zip(w, cols)])); kr = int(np.argmax([x if c >= 400 else 0 for x, c in zip(w, cols)]))
    m['plan'] = dict(nose=ext(700, 910, 0, 200, True), tail=ext(700, 910, 700, 882, False), widthF=w[kf], colF=cols[kf], widthR=w[kr], colR=cols[kr],
                     centre=float(np.median([(a + b) / 2 for a, b in zip(T, B)])))
    return m

def calibration():
    m = measure(); s = m['side']; wb = s['wheelR'][0] - s['wheelF'][0]; kx = SPEC['wheelbase'] / wb
    kz = SPEC['height'] / (s['ground'] - s['roof'])
    V = {'side': dict(o=[s['wheelF'][0] - 950 / kx, s['ground']], ka=kx, kb=-kz)}
    for v in ('front', 'rear'):
        q = m[v]; ky = SPEC['width'] / q['bodyW']; V[v] = dict(o=[q['centre'], q['ground']], ka=ky, kb=-SPEC['height'] / (q['ground'] - q['roof']))
    p = m['plan']; V['plan'] = dict(o=[V['side']['o'][0], p['centre']], ka=kx, kb=-SPEC['width'] / max(p['widthF'], p['widthR']))
    return m, V
_V = None
def views():
    global _V
    if _V is None:
        try: _V = json.load(open('docs/drawings/n33/refs.json'))['blueprint']['views']
        except Exception: _V = calibration()[1]
    return _V
def to_mm(view, px, py): v = views()[view]; return ((px - v['o'][0]) * v['ka'], (py - v['o'][1]) * v['kb'])
def to_px(view, a, b): v = views()[view]; return (v['o'][0] + a / v['ka'], v['o'][1] + b / v['kb'])

def font(sz):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', sz)
    except Exception: return ImageFont.load_default()
def crop(view, a0, a1, b0, b1, out, scale=5, step=100, marks=None):
    im = image(); (x0, y0), (x1, y1) = to_px(view, a0, b1), to_px(view, a1, b0); x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    W, H = int((x1 - x0) * scale), int((y1 - y0) * scale)
    c = im.transform((W, H), Image.AFFINE, (1 / scale, 0, x0, 0, 1 / scale, y0), Image.BICUBIC).convert('RGB'); d = ImageDraw.Draw(c)
    P = lambda a, b: ((to_px(view, a, b)[0] - x0) * scale, (to_px(view, a, b)[1] - y0) * scale); f = font(12)
    for a in np.arange(np.ceil(min(a0, a1) / step) * step, max(a0, a1) + 1, step):
        big = a % (step * 5) == 0; d.line([P(a, b0), P(a, b1)], fill=(255, 120, 40) if big else (110, 190, 255), width=1); d.text((P(a, b1)[0] + 2, 2), str(int(a)), fill=(0, 70, 200), font=f)
    for b in np.arange(np.ceil(min(b0, b1) / step) * step, max(b0, b1) + 1, step):
        big = b % (step * 5) == 0; d.line([P(a0, b), P(a1, b)], fill=(255, 120, 40) if big else (110, 190, 255), width=1); d.text((2, P(a0, b)[1] + 1), str(int(b)), fill=(0, 70, 200), font=f)
    for (a, b, t) in marks or []:
        q = P(a, b); d.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], outline=(230, 0, 40), width=2); d.text((q[0] + 5, q[1] - 6), t, fill=(230, 0, 40), font=f)
    c.save(out); print(out, c.size)
def scan(view, axis, at, lo, hi, thr=150):
    """the strokes crossed along a line of the view: axis 'a' runs along a at b = at, 'b' along b at a = at; mm centres"""
    A = arr(); out = []; n = int(abs(hi - lo) / 1.0) + 1; run = []
    for t in np.linspace(lo, hi, n):
        p = to_px(view, t, at) if axis == 'a' else to_px(view, at, t); xi, yi = int(round(p[0])), int(round(p[1]))
        dark = 0 <= yi < A.shape[0] and 0 <= xi < A.shape[1] and A[yi, xi] < thr
        if dark: run.append(t)
        elif run: out.append(round((run[0] + run[-1]) / 2)); run = []
    if run: out.append(round((run[0] + run[-1]) / 2))
    return out
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'calib':
        m, V = calibration(); print(json.dumps(m, indent=1, default=float)); print(json.dumps(V, indent=1, default=float))
    elif a[1] == 'crop': crop(a[2], *[float(v) for v in a[3:7]], a[7], float(a[8]) if len(a) > 8 else 5, float(a[9]) if len(a) > 9 else 100)
    elif a[1] == 'scan': print(scan(a[2], a[3], float(a[4]), float(a[5]), float(a[6])))
