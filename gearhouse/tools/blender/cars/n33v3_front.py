# The N33 front by the v3 method (docs/systems/146): the head lamps as their own assemblies set into an opening the panels
# leave, and the opening's panels (bonnet, front wings, bumper top, grille pillar) refitted to the front plate around it.
# Everything else is the v2 build (n33v2_block.py), reused as it is; this script only replaces the lamp's outline numbers,
# the head lamp part and the bumper's corner stations, then builds and exports the same package (same part names and
# sockets: nothing else in the game changes).
#   python tools/blender/cars/n33v3_front.py [--export]        N33_OUT: another package folder
# v3 lamp (photo_front_straight_white_stock, the front plate):
#   - the opening: the panels' edges (bonnet over the top, the wing round the outer end, the bumper's shelf under the foot,
#     the grille's pillar at the inner end) each turn back in a 14 mm return flange: a real shut line round the lamp
#   - the case: its mouth 3 mm inside the opening (the gap), a dark lip 6 mm wide (the black frame round the photo's lamp),
#     walls straight back to a back plate 45 mm deep; in the plate the two bowls, deeper than v2, and the projector's lens
#     boss standing in its bowl; the plate and bowls painted as v2's lamp painting
#   - the lens: one crowned grid over the whole lamp (no fan to a point), its edge on the opening's surface, 6.5 mm proud
#     at its middle, smooth (no creases)
#   - the outline refitted to the front plate: the outer end 37 mm in (y 801, not 838: the wing's corner shows past it in the
#     photograph), its top 3..5 mm lower (the bonnet's edge), its foot 2..6 mm lower
import bpy, math, os, sys, json, inspect
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import n33v2_block as V2
from carlib import block as K
from carlib.block import pl
from mathutils.geometry import tessellate_polygon
AT = V2.AT

# ------------------------------------------------------------------------------------------------ the outline, refitted
# the front plate's dark lamp (+FZ; plate y read at the lamp's face, x 100..450: y x 1.01..1.02): inner end y 309 (foot) ..
# 340 (top), top z 744 (y 340) / 757 (402) / 760 (460..548) / 758 (617) / 756 (657) / 751 (694) / 741 (731) / 728 (749) /
# 714 (767), the outer end round to y 801, foot z 636 (309..640) .. 647 (790). In plan the face turns back round the end
# to x 450 (the side plate: the lamp seen back to x 445)
V2.X_HL = pl([(307, 100), (420, 127), (520, 156), (658, 238), (720, 272), (760, 310), (783, 355), (796, 405), (801, 450)])
def hlx(y, z): return V2.X_HL(y) + V2.RAKE * (z - 650) * min(max((790 - y) / 40, 0), 1)          # the wrapped end stands upright
V2.hlx = hlx
hp = V2.hp
V2.BLEAD = [(112.0, 0.0, 754.0), (118.0, 150.0, 755.0), (134.0, 300.0, 755.0), hp(420, 758), hp(540, 760), hp(656, 756)]
V2.LEAD = {3: hp(656, 756), 4: hp(731, 741), 5: hp(767, 714), 6: hp(788, 693), 7: hp(799, 671), 8: hp(801, 651)}
L_ = V2.LEAD
V2.HL_OUT = [hp(309, 636), hp(324, 694), V2.blead_at(338), V2.BLEAD[3], V2.BLEAD[4], L_[3], L_[4], L_[5], L_[6], L_[7], L_[8],
             hp(790, 647), hp(770, 643), hp(735, 639), hp(640, 636), hp(540, 635), hp(420, 635)]          # (indices as v2: 11.. the foot)
AT.set_lamp(V2.HL_OUT, V2.X_HL)
AT.HL_BOWLS = {k: (v[0], v[1], v[2], v[3], v[4] + 15.0) for k, v in AT.HL_BOWLS.items()}          # the bowls 15 deeper: the plate is 45 back, not 30
V2.LAMP_TOP = []          # no edge over the lamp skips its return flange any more: the lamp is its own part behind a gap
for r, q in L_.items(): V2.OVER[('lead', r)] = q
V2.P = [[V2.cage_point(c, r) if not (V2.COLS[c][0] == 'lead' and r < 3) else None for r in range(V2.NR)] for c in range(len(V2.COLS))]

# the bumper: v2's build with its stations along the new foot (the last front one at y 770, then the foot's end, the lamp's
# corner, the wing's columns). The two corner stations' face points now lie on the plan plate's round corner (FB_OUT at y 812
# and 842, facing out at 37 and 18 degrees) instead of v2's (405, 856), which left a 120 mm chord across the corner in plan
_src = inspect.getsource(V2.front_bumper)
for a, b in (('735.0, 800.0)', '735.0, 770.0)'), ('(hp(826, 651), (405.0, 856.0))', '(HL_OUT[11], (FB_OUT(812.0), 812.0))'), ('(LEAD[8], (458.0, 866.0))', '(LEAD[8], (FB_OUT(842.0), 842.0))'),
             ('(-0.12, 1.0) if F[0] < 450 else (0.0, 1.0)', '(-0.6, 0.8) if F[0] < 380 else (-0.3, 0.95) if F[0] < 450 else (0.0, 1.0)')):
    assert a in _src; _src = _src.replace(a, b)
exec(compile(_src, V2.__file__, 'exec'), V2.__dict__)

# ------------------------------------------------------------------------------------------------ the head lamp assembly
GAP = 3.0; LIP = 6.0; CASE = 45.0; CROWN = 6.5
def face_n(y, z):
    """the lamp face's outward normal there (it leans back with the rake, and turns with the corner in plan)"""
    e = 2.0; a = Vector(hp(y + e, z)) - Vector(hp(y - e, z)); b = Vector(hp(y, z + e)) - Vector(hp(y, z - e)); n = a.cross(b).normalized()
    return n if n.x < 0 else -n
_S = None
def y_of(s):
    """the inverse of AT.lamp_s"""
    global _S
    if _S is None: ys = [300 + 0.5 * k for k in range(1100)]; _S = (ys, [AT.lamp_s(y) for y in ys])
    ys, ss = _S; lo, hi = 0, len(ss) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if ss[m] <= s: lo = m
        else: hi = m
    t = (s - ss[lo]) / max(ss[hi] - ss[lo], 1e-9); return ys[lo] + (ys[hi] - ys[lo]) * min(max(t, 0), 1)
def to3(s, z, off):
    """a chart point (way along the face in plan, height) on the face, moved `off` mm along its outward normal"""
    y = y_of(s); return tuple(Vector(hp(y, z)) + face_n(y, z) * off)
def dense(loop, step):
    out = []
    for a, b in zip(loop, loop[1:] + loop[:1]):
        n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out
def head_lamp():
    close = V2.ROUND['lamp'] > 12; p = V2.Part('headlamp')
    O = [(AT.lamp_s(q[1]), q[2]) for q in V2.HL_OUT]; Oc = dense(O, 60.0 if close else 95.0); n = len(Oc)
    mouth = AT._inset2(Oc, GAP); lip = AT._inset2(Oc, GAP + LIP); plate = AT._inset2(Oc, GAP + LIP + 3.0)
    M3 = [to3(s, z, -1.0) for s, z in mouth]; L3 = [to3(s, z, -5.0) for s, z in lip]; B3 = [to3(s, z, -CASE) for s, z in plate]
    C = V2.mid(M3); into = lambda m: tuple(Vector(C) - Vector(m) + Vector((60, 0, 0)))
    K.bands(p, [M3, L3], ['dark'], lambda m: tuple(-face_n(m[1], m[2])))          # the dark lip (the photo's black frame), looking out
    K.bands(p, [L3, B3], ['dark'], into)          # the case's walls, looking in
    # the back plate with the bowls' holes (as v2, at 45 back), split at the corner lamp's edge
    nb = V2.ROUND['lamp']; holes = []
    for kind, (yc, zc, ry, rz, deep) in AT.HL_BOWLS.items():
        d = V2.hl_din(yc); sq = kind == 'reflector'; s0 = AT.lamp_s(yc)
        def loop(sc, off, d=d, s0=s0, zc=zc, ry=ry, rz=rz, sq=sq):
            out = []
            for k in range(nb):
                a = 2 * math.pi * (k + 0.5) / nb; ca, sa = math.cos(a), math.sin(a)
                if sq: ca, sa = math.copysign(abs(ca) ** 0.45, ca), math.copysign(abs(sa) ** 0.45, sa)
                out.append(to3(s0 - ry * sc * ca, zc + rz * sc * sa, -off))
            return out
        h = loop(1.0, CASE); fl = loop(0.58, deep); holes.append(h)
        c = Vector(V2.mid(fl))
        K.bands(p, [h, fl], ['painted.bowlwall'], lambda m, c=c: tuple(c - Vector(m) + Vector((40, 0, 0))))
        if sq: p.face(fl, 'painted.bowl', tuple(-Vector(d)))
        else:          # the projector's lens boss standing in its bowl: a low dome on the floor
            dome = loop(0.42, deep - 12.0); K.bands(p, [fl, dome], ['painted.proj'], lambda m: tuple(-Vector(d))); ap = to3(s0, zc, -(deep - 18.0))
            for k in range(nb): p.face([dome[k], dome[(k + 1) % nb], ap], 'painted.proj', tuple(-Vector(d)))
    ss = AT.lamp_s(AT.HL_SPLIT)
    def cut(L, lo, hi):          # the chart loop cut to lo <= s <= hi (a crisp straight divide at the corner lamp's edge)
        out = []
        for a, b in zip(L, L[1:] + L[:1]):
            if lo <= a[0] <= hi: out.append(a)
            for lim in (lo, hi):
                if (a[0] - lim) * (b[0] - lim) < 0: t = (lim - a[0]) / (b[0] - a[0]); out.append((lim, a[1] + (b[1] - a[1]) * t))
        return out
    flat = lambda L: [Vector((AT.lamp_s(q[1]), q[2], 0)) for q in L]
    for lo, hi, sw in ((-1e9, ss, 'painted.hlcase'), (ss, 1e9, 'painted.corner')):
        main = [to3(s_, z_, -CASE) for s_, z_ in cut(plate, lo, hi)]; hs = [h for h in holes if lo <= AT.lamp_s(V2.mid(h)[1]) <= hi]; vs = main + sum(hs, [])
        for t in tessellate_polygon([flat(main)] + [flat(h) for h in hs]):
            tri = [vs[i] for i in t]; m = V2.mid(tri); p.face(tri, sw, tuple(-face_n(m[1], m[2])))
    # the lens: a grid between the top and the foot of the outline (its edge 1 mm inside the mouth), crowned
    E = AT._inset2(Oc, GAP + 1.0); top_i = min(range(n), key=lambda i: (Oc[i][0] - O[2][0]) ** 2 + (Oc[i][1] - O[2][1]) ** 2)
    tip_i = min(range(n), key=lambda i: (Oc[i][0] - O[8][0]) ** 2 + (Oc[i][1] - O[8][1]) ** 2); foot_i = 0
    ring = lambda a, b: [E[k % n] for k in range(a, b + 1 if b >= a else b + n + 1)]
    top = ring(top_i, tip_i); foot = list(reversed(ring(tip_i, foot_i + n)))          # both from the inner end to the tip
    inner = ring(foot_i, top_i)          # foot corner up the inner side to the top corner
    def arc(ch):
        d = [0.0]
        for a, b in zip(ch, ch[1:]): d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        return d
    def at(ch, t):
        d = arc(ch); x = t * d[-1]
        for k in range(len(ch) - 1):
            if d[k + 1] >= x: u = (x - d[k]) / max(d[k + 1] - d[k], 1e-9); return (ch[k][0] + (ch[k + 1][0] - ch[k][0]) * u, ch[k][1] + (ch[k + 1][1] - ch[k][1]) * u)
        return ch[-1]
    NU = 12 if close else 8; NV = 4 if close else 3
    cols = []
    for i in range(NU + 1):
        u = i / NU; a = at(top, u); b = at(foot, u)
        if i == 0: col = [at(inner, j / NV) for j in range(NV + 1)]          # the inner side as it runs
        else: col = [(b[0] + (a[0] - b[0]) * j / NV, b[1] + (a[1] - b[1]) * j / NV) for j in range(NV + 1)]
        cols.append([to3(s, z, CROWN * math.sin(math.pi * j / NV) ** 0.7 * math.sin(math.pi * min(u, 0.97)) ** 0.5 if 0 < j < NV and 0 < i < NU else 0.0) for j, (s, z) in enumerate(col)])
    for i in range(NU):
        for j in range(NV):
            q = [cols[i][j], cols[i + 1][j], cols[i + 1][j + 1], cols[i][j + 1]]; m = V2.mid(q)
            if i == NU - 1: p.face([q[0], q[1], q[3]], 'lens', tuple(face_n(m[1], m[2])))          # the tip column meets in one point
            else: p.face(q, 'lens', tuple(face_n(m[1], m[2])))
    return p
V2.head_lamp = head_lamp

# ------------------------------------------------------------------------------------------------ the opening's other edges
def _near_foot(v, tol=1.6):
    return V2._onpoly(v, [V2.HL_OUT[0]] + V2.HL_OUT[11:][::-1] + [V2.LEAD[8]], tol)
def _near_inner(v, tol=1.6): return V2._onpoly(v, V2.HL_OUT[0:3], tol)
_build = V2.build
def build(close=False):
    parts = _build(close)
    # the bumper's shelf edge under the lamp and the grille's pillar edge at its inner end: a return flange each, as the
    # bonnet's and the wing's (V2.build gives those); the lamp's mouth then sits 3 mm inside a real shut line all round
    for n, test in (('bumperF', _near_foot), ('grille', _near_inner)):
        pt = parts[n]; f = V2._flange(pt.bm, 14.0, lambda e, t=test: t(e.verts[0]) and t(e.verts[1])); K.set_mat(f, pt.L, 'paint')
    return parts
V2.build = build
objects = V2.objects; export = V2.export; ROOT = V2.ROOT; FZ = V2.FZ; CAR = V2.CAR

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = K.tri_counts(objs); print('race', c, 'total', sum(c.values()))
    if '--export' in sys.argv:
        PKG = os.environ.get('N33_OUT') or os.path.join(ROOT, 'render', 'car', 'n33', 'pkg2'); os.makedirs(PKG, exist_ok=True)
        d = export(PKG, None if os.environ.get('N33_REAL') else V2.STYLE); print(json.dumps(d['budget']))
