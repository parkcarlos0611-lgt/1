# The cage's finish (docs/systems/139 §4 `cage.py`, 108 §4.2): a coarse quad grid of points that lie on the fitted
# lines is (1) subdivided across its columns by an INTERPOLATING scheme (the four-point rule: the cage's points stay
# where they are, so nothing shrinks off the traced lines), (2) given narrow edge bands where a section turns a real
# corner (the new columns beside the corner slide to `band` mm from it and the corner steps onto the arc: a two-step
# fillet 2 x band wide, docs/systems/108 S8), and (3) given its shading normals from the grid itself (the cross of
# the tangents along rows and columns, one-sided at a split) instead of from the triangles, so the shading has no
# ripples whatever the triangulation. No bpy here.
import numpy as np

def _turn(a, b, c):
    u, v = b - a, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
    if lu < 0.5 or lv < 0.5: return 0.0
    return float(np.degrees(np.arccos(np.clip(np.dot(u, v) / (lu * lv), -1, 1))))
def _mir(p): return np.array([p[0], -p[1], p[2]])
def neigh(P, sym=False):
    """along each row's points (axis 1): the nearest DISTINCT point before and after every point (points standing on
    one another are one corner: lines that run together, a fan's centre), whether each exists, the turn there
    (degrees) and the run of coincident points it belongs to. -> prev, next, has_prev, has_next, turn, first, last"""
    n, m = P.shape[:2]; PV = np.zeros((n, m, 3)); NX = np.zeros((n, m, 3)); hp = np.zeros((n, m), bool); hn = np.zeros((n, m), bool); T = np.zeros((n, m)); F = np.zeros((n, m), int); L = np.zeros((n, m), int)
    for i in range(n):
        j = 0
        while j < m:
            k = j
            while k + 1 < m and np.linalg.norm(P[i, k + 1] - P[i, j]) < 0.5: k += 1
            c = P[i, j]; pv = P[i, j - 1] if j > 0 else (_mir(P[i, k + 1]) if sym and k + 1 < m and abs(c[1]) < 0.5 else None); nx = P[i, k + 1] if k + 1 < m else None
            t = _turn(pv, c, nx) if pv is not None and nx is not None else 0.0
            for q in range(j, k + 1):
                F[i, q], L[i, q], T[i, q] = j, k, t
                if pv is not None: PV[i, q] = pv; hp[i, q] = True
                if nx is not None: NX[i, q] = nx; hn[i, q] = True
            j = k + 1
    return PV, NX, hp, hn, T, F, L
def turns(P, axis, sym=False):
    """the turning angle (degrees) at every point along the rows' points (axis 1) or the columns' (axis 0)"""
    P = np.asarray(P, float)
    return neigh(P, sym)[4] if axis == 1 else neigh(np.transpose(P, (1, 0, 2)))[4].T
def refine_cols(P, sym=False, corner=30.0, band=17.0, band_from=22.0, hard=()):
    """a column put between every two (the four-point rule along each row; straight beside a corner sharper than
    `corner` degrees), then the edge bands. hard: columns never banded (a declared crease stays a knife edge).
    -> (points n x (2m-1), corner turn per cage point n x m)"""
    P = np.asarray(P, float); n, m = P.shape[:2]; PV, NX, hp, hn, T, F, L = neigh(P, sym); Q = np.zeros((n, 2 * m - 1, 3)); Q[:, ::2] = P
    for i in range(n):
        for j in range(m - 1):
            p1, p2 = P[i, j], P[i, j + 1]
            if F[i, j] == F[i, j + 1]: Q[i, 2 * j + 1] = p1; continue
            p0 = PV[i, j] if hp[i, j] and T[i, j] <= corner else 2 * p1 - p2; p3 = NX[i, j + 1] if hn[i, j + 1] and T[i, j + 1] <= corner else 2 * p2 - p1
            Q[i, 2 * j + 1] = (-p0 + 9 * p1 + 9 * p2 - p3) / 16
    if band > 0:
        for i in range(n):
            for j in range(1, m - 1):
                t = T[i, j]
                if F[i, j] != j or not (hp[i, j] and hn[i, j]) or t < band_from or t > 110 or any(F[i, j] <= h <= L[i, j] for h in hard) or F[i, j] == 0: continue
                c = P[i, j].copy(); a, b = PV[i, j], NX[i, j]; la, lb = np.linalg.norm(a - c), np.linalg.norm(b - c)
                bw = min(band, la / 2.4, lb / 2.4)                 # between close lines the band narrows
                if bw < 5.0: continue
                k = min(1.0, (t - band_from) / 8.0); k = k * k * (3 - 2 * k); f, l = F[i, j], L[i, j]
                ma, mb = c + (a - c) / la * bw, c + (b - c) / lb * bw
                Q[i, 2 * f - 1] = Q[i, 2 * f - 1] * (1 - k) + ma * k; Q[i, 2 * l + 1] = Q[i, 2 * l + 1] * (1 - k) + mb * k
                Q[i, 2 * f:2 * l + 1] = c + ((ma + mb) / 2 - c) * 0.5 * k
    return Q, T
def refine_rows(P, corner=30.0):
    """the same along the columns (for grids with no function behind their rows: swept profiles)"""
    Q, _ = refine_cols(np.transpose(np.asarray(P, float), (1, 0, 2)), False, corner, 0.0); return np.transpose(Q, (1, 0, 2))

def _tan(pm, p, pp, t, split, toward):
    """the tangent at p along a line pm - p - pp (either may be None); one-sided toward +1/-1 at a split"""
    um = None if pm is None else p - pm; up = None if pp is None else pp - p
    if um is None and up is None: return None
    if um is None: return up / np.linalg.norm(up)
    if up is None: return um / np.linalg.norm(um)
    lm, lp = np.linalg.norm(um), np.linalg.norm(up); v = um / lm * lp + up / lp * lm; v = v / (np.linalg.norm(v) or 1)
    b = min(1.0, max(0.0, (t - 8.0) / 12.0)); b = b * b * (3 - 2 * b)             # at a corner the bisector, whatever the spacing: a length-weighted tangent there jumps wherever the cells' size does
    if b > 0: o = um / lm + up / lp; v = v * (1 - b) + o / (np.linalg.norm(o) or 1) * b; v = v / (np.linalg.norm(v) or 1)
    w = min(1.0, max(0.0, (t - split) / 20.0)); w = w * w * (3 - 2 * w)          # the split comes in over 20 degrees: a line whose turn wanders about the threshold must not flicker between split and smooth
    if w > 0: o = (up / lp if toward > 0 else um / lm); v = v * (1 - w) + o * w; v = v / (np.linalg.norm(v) or 1)
    return v
def grid_normals(P, sym=False, split=50.0, flip=False):
    """shading normals for every cell's four corners: N[i][j] = [n(i,j), n(i+1,j), n(i+1,j+1), n(i,j+1)] (None where
    the grid gives none: the face's own is used). A turn sharper than `split` splits the normals."""
    P = np.asarray(P, float); n, m = P.shape[:2]; N = [[None] * (m - 1) for _ in range(n - 1)]
    JP, JN, jhp, jhn, Tj = neigh(P, sym)[:5]; IP, IN, ihp, ihn, Ti = (np.transpose(a, (1, 0, 2)) if a.ndim == 3 else a.T for a in neigh(np.transpose(P, (1, 0, 2)))[:5])
    def at(a, b, di, dj):
        p = P[a, b]
        ti = _tan(IP[a, b] if ihp[a, b] else None, p, IN[a, b] if ihn[a, b] else None, Ti[a, b], split, di)
        tj = _tan(JP[a, b] if jhp[a, b] else None, p, JN[a, b] if jhn[a, b] else None, Tj[a, b], split, dj)
        if ti is None or tj is None: return None
        v = np.cross(ti, tj); l = np.linalg.norm(v)
        if l < 0.15: return None
        return (-v if flip else v) / l
    for i in range(n - 1):
        for j in range(m - 1):
            fn = np.cross(P[i + 1, j + 1] - P[i, j], P[i, j + 1] - P[i + 1, j]); lf = np.linalg.norm(fn); c = []
            for a, b, di, dj in ((i, j, 1, 1), (i + 1, j, -1, 1), (i + 1, j + 1, -1, -1), (i, j + 1, 1, -1)):
                v = at(a, b, di, dj)
                if v is not None and lf > 1e-6 and np.dot(v, fn / lf * (-1 if flip else 1)) < 0.3: v = None          # a pinched corner: the face's own
                c.append(v)
            N[i][j] = c
    return N

def fold_report(P, tag_of, sym=True, names=None):
    """docs/systems/108 §4.2 on a grid of the painted skin: per panel the turning angles between neighbouring cells
    across both sets of lines, in the standard's bands (flat < 2, smooth 2-8, soft 8-20, mushy 20-35, crease >= 35),
    the isolated folds (a 4-30 degree turn more than three times both its neighbours along the line), the lines'
    curvature sign changes and the short dimples (a concave run under 400 mm deeper than 0.3 mm). -> dict"""
    P = np.asarray(P, float); n, m = P.shape[:2]; out = {}
    def signed(i, j, di, dj):
        a, b, c = P[i - di, j - dj], P[i, j], P[i + di, j + dj]; t = _turn(a, b, c)
        nrm = np.cross(P[min(i + 1, n - 1), j] - P[max(i - 1, 0), j], P[i, min(j + 1, m - 1)] - P[i, max(j - 1, 0)])
        return t if np.dot(np.cross(b - a, c - b), np.cross(nrm, c - a)) >= 0 else -t
    lines = []                       # per grid line: [(panel, signed turn)]
    for j in range(m):               # along the car
        lines.append([(tag_of(min(i, n - 2), min(j, m - 2)), signed(i, j, 1, 0)) for i in range(1, n - 1) if tag_of(min(i, n - 2), min(j, m - 2)) is not None])
    for i in range(n):               # across
        lines.append([(tag_of(min(i, n - 2), min(j, m - 2)), signed(i, j, 0, 1)) for j in range(1, m - 1) if tag_of(min(i, n - 2), min(j, m - 2)) is not None])
    for run in lines:
        for k, (tg, t) in enumerate(run):
            d = out.setdefault(tg, dict(flat=0, smooth=0, soft=0, mushy=0, crease=0, folds=0, flips=0, worst=0.0)); a = abs(t)
            d['flat' if a < 2 else 'smooth' if a < 8 else 'soft' if a < 20 else 'mushy' if a < 35 else 'crease'] += 1; d['worst'] = max(d['worst'], round(a, 1) if a < 35 else d['worst'])
            if 0 < k < len(run) - 1:
                a0, a1 = abs(run[k - 1][1]), abs(run[k + 1][1])
                if 4 <= a < 30 and a > 3 * max(a0, 1.0) and a > 3 * max(a1, 1.0): d['folds'] += 1
                t0 = run[k - 1][1]
                if abs(t) > 0.6 and abs(t0) > 0.6 and (t > 0) != (t0 > 0) and run[k - 1][0] == tg: d['flips'] += 1
    return out
