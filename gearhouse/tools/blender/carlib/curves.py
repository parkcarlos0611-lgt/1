# Traced lines as smooth functions (docs/systems/139 §4 `cage.py`'s input side; no bpy here). A blueprint trace is a
# thinned polyline with the drawing's pixel noise in it (a pixel is ~5 mm): used point to point it puts kinks into
# every surface built on it. So each line is FITTED: a smoothing cubic spline whose distance from the traced points is
# held near `tol` millimetres (the noise), with real corners given as breaks. `fit_report` says how far each fit runs
# from its points, so a fit that has rounded off a real feature shows up as a large residual.
import numpy as np
from scipy.interpolate import UnivariateSpline, LSQUnivariateSpline

FITS = []          # (name, n points, rms, max) of every curve fitted, for the report

class Curve:
    """b(a) from traced points: a smoothing spline (root-mean-square distance from the points about `tol` mm), held
    beyond its ends. breaks: values of a where the line has a real corner (the pieces meet there, each fitted alone).
    tol=0 keeps the points exactly (straight between them): for lines that are data, not a trace."""
    def __init__(s, pts, tol=2.0, breaks=(), name='', step=12.0):
        if isinstance(tol, bool): tol = 2.0
        p = sorted((float(a), float(b)) for a, b in pts); a = [p[0][0]]; b = [p[0][1]]
        for q in p[1:]:
            if q[0] > a[-1] + 1e-6: a.append(q[0]); b.append(q[1])
        s.a, s.b = np.array(a), np.array(b); s.lo, s.hi = float(s.a[0]), float(s.a[-1]); s.pieces = []
        if tol <= 0 or len(a) < 3: return
        cuts = [s.lo] + [c for c in sorted(breaks) if s.lo < c < s.hi] + [s.hi]; res = []
        for c0, c1 in zip(cuts, cuts[1:]):
            # the polyline sampled evenly (traced points bunch up at corners and can stand almost over one another)
            n = int(max(6, min(400, (c1 - c0) / step))); xa = np.linspace(c0, c1, n); xb = np.interp(xa, s.a, s.b)
            if c1 - c0 < 1e-6: continue
            w = np.ones(n); w[0] = w[-1] = 8.0          # the ends are where lines meet: hold them closer
            sp = UnivariateSpline(xa, xb, w=w, k=3, s=n * tol * tol); lo_b, hi_b = float(xb.min()) - 3 * tol, float(xb.max()) + 3 * tol
            s.pieces.append((float(c0), float(c1), sp, (float(xb[0]), float(xb[-1]), lo_b, hi_b))); res += list(sp(xa) - xb)
        if res: FITS.append((name, len(a), float(np.sqrt(np.mean(np.square(res)))), float(np.max(np.abs(res)))))
    def __call__(s, a):
        a = min(max(float(a), s.lo), s.hi)
        for a0, a1, sp, (b0, b1, lo_b, hi_b) in s.pieces:
            if a <= a1 + 1e-9: return float(min(max(sp(min(max(a, a0), a1)), lo_b), hi_b))
        return float(np.interp(a, s.a, s.b))
    def d(s, a, h=5.0): return (s(a + h) - s(a - h)) / (2 * h)

def swap(pts): return [(b, a) for a, b in pts]
def branch(pts, mode, step=8.0, closed=True):
    """a closed outline's upper ('max') or lower ('min') edge as points (a, b)"""
    P = list(pts) + ([pts[0]] if closed else []); d = []
    for (a0, b0), (a1, b1) in zip(P, P[1:]):
        n = max(1, int(max(abs(a1 - a0), abs(b1 - b0)) / 2))
        for k in range(n): d.append((a0 + (a1 - a0) * k / n, b0 + (b1 - b0) * k / n))
    out = {}
    for a, b in d:
        k = round(a / step)
        if k not in out or (b > out[k] if mode == 'max' else b < out[k]): out[k] = b
    return [(k * step, out[k]) for k in sorted(out)]
def sstep(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

def refit(fn, lo, hi, breaks=(), knot=320.0, step=10.0, tol=None):
    """a function made of joined pieces (traced lines end to end, straight bridges between them) fitted again as ONE
    smooth line between the real corners `breaks`: least-squares cubic B-splines with a knot about every `knot` mm
    (a body line has no feature shorter than that between its corners), the pieces meeting at the breaks. -> fn(a)"""
    cuts = [lo] + [c for c in sorted(breaks) if lo < c < hi] + [hi]; pieces = []
    for c0, c1 in zip(cuts, cuts[1:]):
        n = max(4, int((c1 - c0) / step) + 1); xa = np.linspace(c0, c1, n); xb = np.array([fn(v) for v in xa]); nk = int((c1 - c0) / knot)
        w = np.ones(n); w[0] = w[-1] = 12.0
        if c1 - c0 < 60: pieces.append((c0, c1, None, (xb[0], xb[-1]))); continue
        t = np.linspace(c0, c1, nk + 2)[1:-1] if nk > 0 else []
        sp = LSQUnivariateSpline(xa, xb, t, w=w, k=3); pieces.append((c0, c1, sp, (float(xb[0]), float(xb[-1]))))
    def f(a):
        a = min(max(float(a), lo), hi)
        for a0, a1, sp, (b0, b1) in pieces:
            if a <= a1 + 1e-9:
                if sp is None: return b0 + (b1 - b0) * (a - a0) / max(1e-9, a1 - a0)
                return float(sp(a))
        return float(pieces[-1][2](hi)) if pieces[-1][2] is not None else pieces[-1][3][1]
    return f
def fit_circle(pts):
    """least-squares circle through points (a, b) -> (centre a, centre b, r, rms)"""
    P = np.array(pts, float); A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]; sol = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    r = float(np.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2)); res = np.hypot(P[:, 0] - sol[0], P[:, 1] - sol[1]) - r
    return float(sol[0]), float(sol[1]), r, float(np.sqrt(np.mean(res ** 2)))
