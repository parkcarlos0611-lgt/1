# S0 (docs/systems/117 §27): the body's lines traced off the blueprint. Each line is a few seed points read by eye off a
# gridded crop (bp.py crop); the tracer then walks the drawing's own dark line between them (least-cost path over the
# ink), centres every point on the ink across the path, and thins the result. So every number written out lies on the
# drawing; a trace's `ink` is the share of its length that ran over ink (below ~0.8: look at it).
#   python tools/blender/n33w/s0_trace.py            -> render/car/n33/blender5/traces.json (+ overlay with s0_overlay.py)
import json, sys, os, numpy as np
from PIL import Image
from skimage.graph import route_through_array
from skimage.morphology import remove_small_objects
from skimage.measure import approximate_polygon
sys.path.insert(0, os.path.dirname(__file__))
import bp
from seeds import SEEDS, AUTO, ARCH
OUT = 'render/car/n33/blender5/traces.json'
G = np.array(bp.image()).astype(float) / 255.0
ink = remove_small_objects(G < 0.78, max_size=9, connectivity=2)        # the stipple shading's dots are not lines
dark = np.where(ink, 1.0 - G, 0.0)
cost = 1.0 + 40.0 * (1.0 - np.clip(dark * 2.5, 0, 1)) ** 2
def centre(p, t, r=2.0):
    """the point moved across the path (normal to tangent t) onto the ink's centre of weight"""
    n = np.array([-t[1], t[0]]); ws = []; ss = np.arange(-r, r + 0.01, 0.5)
    for s in ss:
        q = p + n * s; x, y = int(round(q[0])), int(round(q[1])); ws.append(dark[y, x] if 0 <= y < dark.shape[0] and 0 <= x < dark.shape[1] else 0)
    ws = np.array(ws); return p + n * float((ws * ss).sum() / ws.sum()) if ws.sum() > 0.2 else p
def snap(x, y, r=5):
    """a seed moved to the darkest ink within r pixels (nearest first)"""
    best = None
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            yy, xx = int(round(y)) + dy, int(round(x)) + dx
            if dark[yy, xx] > 0.3:
                d = np.hypot(dx, dy) - dark[yy, xx]
                if best is None or d < best[0]: best = (d, xx, yy)
    return (best[1], best[2]) if best else (x, y)
def trace(view, seeds, closed=False, tol=0.45):
    px = [snap(*bp.to_px(view, a, b)) for a, b in seeds]
    if closed: px = px + [px[0]]
    path = []
    for (x0, y0), (x1, y1) in zip(px, px[1:]):
        seg, _ = route_through_array(cost, (int(round(y0)), int(round(x0))), (int(round(y1)), int(round(x1))), fully_connected=True, geometric=True)
        path += [(c, r) for r, c in seg][(1 if path else 0):]
    P = np.array(path, float); on = float(np.mean([dark[int(y), int(x)] > 0 for x, y in P]))
    Q = []
    for i in range(len(P)):
        t = P[min(i + 3, len(P) - 1)] - P[max(i - 3, 0)]; l = np.hypot(*t); Q.append(centre(P[i], t / l) if l > 0 else P[i])
    Q = np.array(Q)
    # a light smoothing along the path (the pixel staircase), ends kept
    S = Q.copy()
    for i in range(1, len(Q) - 1): S[i] = (Q[max(i - 2, 0):i + 3]).mean(0)
    S = approximate_polygon(S, tol)
    if closed and len(S) > 2 and np.hypot(*(S[0] - S[-1])) < 1.5: S = S[:-1]
    return dict(seeds=[list(s) for s in seeds], pts=[[round(v, 1) for v in bp.to_mm(view, x, y)] for x, y in S], ink=round(on, 2), closed=closed)
def auto(view, kind, lo, hi, a_lim=None, b_lim=None, tol=0.45):
    """an outline read without seeds: per column the first ink from above ('top') or below ('bottom'), per row the first
    from the left ('left') or the right ('right'), inside a window of the view (mm)"""
    v = bp.VIEWS[view]; pts = []
    (xa, ya), (xb, yb) = bp.to_px(view, a_lim[0], b_lim[1]), bp.to_px(view, a_lim[1], b_lim[0]); xa, xb = sorted((int(xa), int(xb))); ya, yb = sorted((int(ya), int(yb)))
    win = dark[ya:yb + 1, xa:xb + 1] > 0.25
    if kind in ('top', 'bottom'):
        x0, x1 = sorted((bp.to_px(view, lo, 0)[0], bp.to_px(view, hi, 0)[0]))
        for x in range(int(np.ceil(x0)), int(x1) + 1):
            ys = np.nonzero(win[:, x - xa])[0]
            if len(ys):
                y = ys[0] if kind == 'top' else ys[-1]; run = [y]
                while 0 <= run[-1] + (1 if kind == 'top' else -1) < win.shape[0] and win[run[-1] + (1 if kind == 'top' else -1), x - xa] and len(run) < 4: run.append(run[-1] + (1 if kind == 'top' else -1))
                pts.append((x, ya + float(np.mean(run))))
    else:
        y0, y1 = sorted((bp.to_px(view, 0, lo)[1], bp.to_px(view, 0, hi)[1]))
        for y in range(int(np.ceil(y0)), int(y1) + 1):
            xs = np.nonzero(win[y - ya, :])[0]
            if len(xs):
                x = xs[0] if kind == 'left' else xs[-1]; run = [x]
                while 0 <= run[-1] + (1 if kind == 'left' else -1) < win.shape[1] and win[y - ya, run[-1] + (1 if kind == 'left' else -1)] and len(run) < 4: run.append(run[-1] + (1 if kind == 'left' else -1))
                pts.append((xa + float(np.mean(run)), y))
    S = approximate_polygon(np.array(pts, float), tol)
    return dict(auto=kind, window=[list(a_lim), list(b_lim)], pts=[[round(q, 1) for q in bp.to_mm(view, x, y)] for x, y in S], ink=1.0, closed=False)
def arch(view, cx, cz, r0, r1, tyre=336):
    """a wheel arch: along rays from the wheel's centre (every 5 degrees over the top half) the ink bands beyond the
    tyre: the first is the opening's edge (lip), the second the flare's outer edge; a circle fitted to each"""
    rings = {'lip': [], 'flare': []}
    for deg in range(20, 181, 5):
        a = np.radians(deg); rs = np.arange(r0, r1, 1.0); runs = []; i = 0
        prof = [dark[int(round(bp.to_px(view, cx + r * np.cos(a), cz + r * np.sin(a))[1])), int(round(bp.to_px(view, cx + r * np.cos(a), cz + r * np.sin(a))[0]))] for r in rs]
        while i < len(rs):
            if prof[i] > 0.3:
                j = i
                while j < len(rs) and prof[j] > 0.3: j += 1
                if rs[i] > tyre and j - i < 22: runs.append((rs[i] + rs[j - 1]) / 2)
                i = j
            else: i += 1
        for nm, r in zip(('lip', 'flare'), runs): rings[nm].append((cx + r * np.cos(a), cz + r * np.sin(a)))
    out = dict(guess=[cx, cz])
    for nm, pts in rings.items():
        # the ring as read: (degrees from the car's rear-pointing axis, radius from the guess centre), kept beside the fit
        out[nm + '_polar'] = [[round(float(np.degrees(np.arctan2(z - cz, x - cx)))), round(float(np.hypot(x - cx, z - cz)), 1)] for x, z in pts]
        fx, fz, fr = fit_circle(pts); res = np.array([np.hypot(x - fx, z - fz) - fr for x, z in pts]); keep = [p for p, e in zip(pts, res) if abs(e) < 12]
        fx, fz, fr = fit_circle(keep); res = [np.hypot(x - fx, z - fz) - fr for x, z in keep]
        out[nm] = dict(centre=[round(fx, 1), round(fz, 1)], r=round(fr, 1), n=len(keep), rms=round(float(np.sqrt(np.mean(np.square(res)))), 1), pts=[[round(x, 1), round(z, 1)] for x, z in keep])
    return out
def fit_circle(pts):
    A = np.array([[2 * x, 2 * z, 1] for x, z in pts]); b = np.array([x * x + z * z for x, z in pts]); (cx, cz, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    return float(cx), float(cz), float(np.sqrt(c + cx * cx + cz * cz))
if __name__ == '__main__':
    T = {}
    for view, lines in SEEDS.items():
        T[view] = {}
        for name, s in lines.items():
            closed = s[0] == 'closed'; T[view][name] = trace(view, s[1:] if closed else s, closed)
    for view, lines in AUTO.items():
        for name, (kind, lo, hi, al, bl) in lines.items(): T[view][name] = auto(view, kind, lo, hi, al, bl)
    T['arch'] = {}
    for name, (cx, cz, r0, r1) in ARCH.items():
        a = arch('side', cx, cz, r0, r1); T['arch'][name] = a
        print(name, a['lip']['centre'], a['lip']['r'], a['lip']['rms'], a['flare']['centre'], a['flare']['r'], a['flare']['rms'])
    low = [(v, n, t['ink']) for v in ('side', 'plan', 'front', 'rear') for n, t in T[v].items() if t['ink'] < 0.8]
    print('low ink:', low); print({v: len(T[v]) for v in T})
    json.dump(dict(source=bp.BP, mm_per_px=bp.MM, views={k: dict(o=[round(v['o'][0], 2), v['o'][1]], ka=round(v['ka'], 4), kb=round(v['kb'], 4)) for k, v in bp.VIEWS.items()}, **T), open(OUT, 'w'), separators=(',', ':'))
    print(OUT, os.path.getsize(OUT))
