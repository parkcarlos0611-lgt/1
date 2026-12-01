# Stage 5 (run inside build.py): the face and the rest of the exterior, one part at a time (docs/systems/117 §27 S5).
# Every number here is one read off a reference: the blueprint's traces (render/car/n33/pkg/traces.json), or the museum
# car's and the blue car's photographs through their fitted cameras (the readings recorded in docs/systems/117 §21-24
# and tools/blender/n33_bumper.py: the openings' sides, tops and feet).
from carlib import opening as OP
from carlib.opening import Cutter, rect, circle
def rounded(c, n=2): return OP.rounded(c, n if SUB else 1)          # the race model's corners are one chamfer; the close model's are arcs
CHAM = 3.5 if SUB else 0.0                                              # and only the close model's mouths are chamfered
car.meta['lamps'] = []; car.meta['slots'] = []; car.meta['zones'] = []; car.meta['sockets'] = []
def lamp_slot(role, part, side='pair', **k): car.meta['lamps'].append(dict(role=role, part=part, side=side, **k))
def slot(id, at, n, w, h, up=(0, 0, 1)): car.meta['slots'].append(dict(id=id, at=[round(float(v), 1) for v in at], n=list(n), up=list(up), w=w, h=h))
def quad_strip(bm, A, B, mat, flip=False):
    """faces between two rows of points"""
    L = mat_layer(bm); va = [bm.verts.new(p) for p in A]; vb = [bm.verts.new(p) for p in B]; out = []
    for k in range(len(A) - 1):
        q = [va[k], va[k + 1], vb[k + 1], vb[k]]
        f = bm.faces.new(q[::-1] if flip else q); f[L] = mat.encode(); f.smooth = True; out.append(f)
    return out

# =============================================================================================== F1. the nose: head lamps, grille
# The band between the bonnet's lip (and the wing's leading edge) and the bumper's top. Across it, at top / foot (mm out):
# the grille's hole to 298 / 255 (docs/systems/117 §23: 596 wide at its top, 510 at its foot), its leaning pillar to
# 340 / 297, the lamp to 780 / 770 (the lens' blunt end), the wing's point beyond (body colour).
# The lamp's sections along its length (museum car, docs/systems/117 §21, §23): smoked inner end 0-0.13, the high beam's
# square bowl 0.13-0.33, the projector 0.40-0.63, the corner lamp 0.67-0.88, a dark end.
def nose():
    top = [p for k, p in enumerate(P[0]) if k not in (5, 6, 10, 11, 12, 13)]; bot = [r[0] for r in BF]
    def at(poly, y):
        for a, b in zip(poly, poly[1:]):
            if a[1] <= y <= b[1] + 1e-6 and b[1] > a[1]: t = (y - a[1]) / (b[1] - a[1]); return Vector([SH.lerp(a[i], b[i], t) for i in range(3)])
        return Vector(poly[-1] if y >= poly[-1][1] else poly[0])
    ymax = min(top[-1][1], bot[-1][1]) - 1; Z = [0.0, 0.13, 0.33, 0.40, 0.63, 0.67, 0.88, 1.0]; LT0, LT1, LB0, LB1 = 340.0, 780.0, 297.0, 770.0
    cols = [(0.0, 0.0, 'grille'), (150.0, 128.0, 'grille'), (298.0, 255.0, 'pillar')] + [(LT0 + (LT1 - LT0) * f, (LB0 if k == 0 else LT0 + (LB1 - LT0) * f), 'lz%d' % k) for k, f in enumerate(Z[:-1])] + [(LT1, LB1, 'tip'), (ymax, ymax, None)]
    U = [at(top, c[0]) for c in cols]; Lw = [at(bot, c[1]) for c in cols]
    # the lens' blunt end: its last section draws in toward its middle height
    k = len(cols) - 2; m = (U[k] + Lw[k]) / 2; U[k] = U[k].lerp(m, 0.42); Lw[k] = Lw[k].lerp(m, 0.42)
    N = GridBody(); N.grid([[tuple(u), tuple(l)] for u, l in zip(U, Lw)], lambda i, j: cols[i][2], flip=True); N.bm.normal_update()
    # the wing's point round the lens' end: the faces between the drawn-in end and the lead line / the bumper's top
    tipU, tipL = at(top, LT1), at(bot, LB1); e = Vector(top[-1]) if top[-1][1] <= bot[-1][1] else at(top, ymax); eb = at(bot, ymax)
    N.face([tuple(tipU), tuple(U[k]), tuple(U[k + 1])], 'tip', True); N.face([tuple(Lw[k]), tuple(tipL), tuple(Lw[k + 1])], 'tip', True)
    # ---- the grille: a body-colour frame, the hole's dark walls, the mesh set back, the emblem's plate (no badge: a slot)
    nose = take(N.faces('pillar', 'tip'), 'paint'); car.add('nose', nose, '', 'weld')
    g1, frame = glass_and_seal(N.faces('grille'), seal=6.0, recess=0.0, thick=0.0, glass='mesh', seal_mat='paint', e_pred=not_centre); join(nose, frame)
    g2, walls = glass_and_seal(list(g1.faces), seal=4.0, recess=46.0, thick=0.0, glass='mesh', seal_mat='trim_black', e_pred=not_centre); join(g2, walls)
    c0 = (U[0] + Lw[0]) / 2; nrm = (Lw[0] - U[0]).cross(Vector((0, 1, 0))).normalized(); nrm = -nrm if nrm.x > 0 else nrm; hz = (U[0] - Lw[0]) * 0.34; pc = c0 - nrm * 40.0
    quad_strip(g2, [pc + hz, pc + hz + Vector((0, 50, 0))], [pc - hz, pc - hz + Vector((0, 50, 0))], 'trim_black', flip=True)
    car.add('grille', g2, '', 'weld'); car.parts['grille']['zone'] = 'ZONE_grille'; slot('SLOT_crestF', pc, tuple(round(v, 3) for v in nrm), 100, round(hz.length * 2))
    car.meta['zones'].append(dict(id='ZONE_grille', kind='mesh', parts=['grille']))
    # ---- the head lamp: a dark rim sloping in to a flat lens; the lens' faces are its sections (crisp edges: the picture inside each is painted soft, S8)
    lz = [f for f in N.bm.faces if f[N.tag].decode().startswith('lz')]; names = [f[N.tag].decode() for f in lz]
    lens, rim = glass_and_seal(lz, seal=7.0, recess=6.0, thick=0.0, glass='lamp_lens', seal_mat='lamp_house'); Ll = mat_layer(lens)
    for f, nm in zip(lens.faces, names):
        if nm in ('lz0', 'lz2', 'lz4', 'lz6'): f[Ll] = b'lamp_house'          # the smoked end, the bars between the bowls, the dark end
    join(lens, rim); car.add('headLamp', lens, '', 'pair'); car.parts['headLamp']['tint'] = {'lamp_lens': '#cfd3d6', 'lamp_house': '#2a2c30'}
    for role, k in (('high', 1), ('low', 3), ('turnF', 5)): lamp_slot(role, 'headLamp', zone='lz%d' % k, along=[Z[k], Z[k + 1]])
    car.lines += [dict(kind='lamp', part='headLamp', mirror='pair', pts=[tuple(round(c, 1) for c in p) for p in ([U[i] for i in range(3, k + 1)] + [Lw[i] for i in range(k, 2, -1)])], closed=True),
                  dict(kind='trim', part='grille', mirror='weld', pts=[tuple(round(c, 1) for c in p) for p in (U[0], U[1], U[2], Lw[2], Lw[1], Lw[0])], closed=False)]
nose()

# =============================================================================================== F2. the front bumper's openings
# (tools/blender/n33_bumper.py's readings off the museum car: front view, mm out and up)
def bumper_front_openings():
    b = take(G.faces('bumperF'), 'paint', G.bm); shrink(b, list(b.faces), 2.5, not_centre); b = CL.mirrored(b); L = mat_layer(b)          # (the skin before its return flange: that is made after the cut)
    for f in b.faces:
        if f[L] == b'paint' and f.calc_center_median().z < 262.5: f[L] = b'trim_black'          # the lip
    C = Cutter(b); K = dict(kind='trim', name='bumperF')
    C.add('front', rounded([(-381, 262, 20), (381, 262, 20), (346, 458, 26), (-346, 458, 26)], 3), 55, 'trim_black', 'mesh', mirror=False, **K)      # the intake: wider at its foot, its top corners round
    C.add('front', rounded(rect(176, 364, 478, 518, 10), 2), 28, 'trim_black', 'trim_black', **K)                                                       # the bar's ducts
    C.add('front', rounded(rect(410, 750, 276, 438, 24), 3), 9, 'paint', 'paint', follow=True, **K)                                                     # the pocket's shallow surround
    C.add('left', rounded(rect(436, 538, 290, 446, 14), 2), 28, 'trim_black', 'mesh', **K)                                                              # the upright duct ahead of the wheel
    C.add('front', rounded(rect(598, 716, 198, 232, 9), 2), 22, 'trim_black', 'trim_black', **K)                                                        # the brake duct's slot in the lip
    C.add('front', rounded(rect(-372, 372, 186, 250, 10), 2), 8, 'trim_satin', 'trim_satin', follow=True, mirror=False, **K)                            # the lip's centre tray
    fog = C.hit('front', 667, 359)
    C.add('front', rounded(rect(438, 572, 298, 420, 12), 2), 50, 'trim_black', 'mesh', new_set=True)                                                    # the pocket's inner half: mesh
    C.add('front', rounded(rect(602, 732, 298, 420, 12), 2), 50, 'trim_black', 'trim_black')                                                            # its outer half: the lamp's
    out = C.cut(chamfer=CHAM); arch_flange(out, True)
    car.add('bumperF', out, '', 'none'); car.lines += C.outlines
    for z in ('intakeF', 'pocketF', 'ductF'): car.meta['zones'].append(dict(id='ZONE_' + z, kind='mesh', parts=['bumperF']))
    car.meta['sockets'].append(dict(id='SOCKET_bumperF', kind='bumper', stock='bumperF'))
    # the round amber lamp in the pocket's outer half (museum car): a flat lens in a dark ring
    if fog is not None:
        lm = bmesh.new(); o = fog + Vector((44, 0, 0)); ring = [o + Vector((0, 40 * math.cos(a), 40 * math.sin(a))) for a in (2 * math.pi * k / 14 for k in range(15))]; inner = [o + Vector((-2, 32 * math.cos(a), 32 * math.sin(a))) for a in (2 * math.pi * k / 14 for k in range(15))]
        quad_strip(lm, ring, inner, 'lamp_house'); Lm = mat_layer(lm); f = lm.faces.new([lm.verts.new(p) for p in inner[:-1]]); f[Lm] = b'lamp_lens'; f.smooth = True
        car.add('fogLamp', lm, '', 'pair'); car.parts['fogLamp']['tint'] = {'lamp_lens': '#e58a1c'}; lamp_slot('turnF', 'fogLamp')
    slot('SLOT_plateF', (C.hit('front', 0, 400) or Vector((10, 0, 400))) - Vector((12, 0, 0)), (-1, 0, 0), 330, 165)

# =============================================================================================== helpers: things laid on the skin
from mathutils.bvhtree import BVHTree
GT = BVHTree.FromBMesh(G.bm)
def on(view, a, b, proud=0.0):
    """the skin's point under a view's (a, b) (carlib.opening.VIEW), lifted `proud` off it, and its normal toward the viewer"""
    d, at = OP.VIEW[view]; o = at(a, b, 0) - d * 9000 + (Vector((2300, 0, 0)) if view in ('front', 'rear') else Vector((0, 0, 0))); h, n, _, _ = GT.ray_cast(o, d)
    if h is None: return None, None
    n = -n if n.dot(d) > 0 else n; return h + n * proud, n
def ngon(bm, pts, mat, toward):
    L = mat_layer(bm); f = bm.faces.new([bm.verts.new(p) for p in pts]); f.normal_update()
    if f.normal.dot(toward) < 0: f.normal_flip()
    f[L] = mat.encode(); f.smooth = False; return f
def patch(bm, view, outline, proud, mat, edge=None):
    """a flat-laid piece: the outline thrown on the skin and lifted; edge: a band of this material from its rim down to the skin"""
    P_ = [on(view, a, b, proud) for a, b in outline]; pts = [p for p, n in P_ if p is not None]
    if len(pts) < 3: return None
    f = ngon(bm, pts, mat, -OP.VIEW[view][0])
    if edge:
        base = [on(view, a, b, -1.0)[0] for (a, b), (p, n) in zip(outline, P_) if p is not None]
        for i in range(len(pts)): ngon(bm, [pts[i], pts[(i + 1) % len(pts)], base[(i + 1) % len(pts)], base[i]], edge, (pts[i] - sum(pts, Vector()) / len(pts)))
    return pts
def disc_lamp(bm, view, a, b, r_out, r_in, proud, n=16, rim='lamp_house', lens='lamp_lens'):
    """a round lamp seated on the skin: a flat lens (in the skin's tangent plane at its middle) in a dark rim that rises from the skin"""
    c, nr = on(view, a, b); u = nr.cross(Vector((0, 0, 1))).normalized(); v = nr.cross(u)
    ro = [c - nr * 1.5 + (u * math.cos(t) + v * math.sin(t)) * r_out for t in (2 * math.pi * k / n for k in range(n))]; ri = [c + nr * proud + (u * math.cos(t) + v * math.sin(t)) * r_in for t in (2 * math.pi * k / n for k in range(n))]
    for i in range(n): ngon(bm, [ro[i], ro[(i + 1) % n], ri[(i + 1) % n], ri[i]], rim, nr + (ro[i] - c).normalized())
    ngon(bm, ri, lens, nr); return c + nr * proud, nr
def tube(bm, c0, c1, r, mat, n=12, cap0=None, cap1=None, r1=None):
    ax = (c1 - c0).normalized(); u = ax.cross(Vector((0, 0, 1))).normalized(); v = ax.cross(u); r1 = r if r1 is None else r1
    A = [c0 + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * k / n for k in range(n))]; B = [c1 + (u * math.cos(t) + v * math.sin(t)) * r1 for t in (2 * math.pi * k / n for k in range(n))]
    for i in range(n): f = ngon(bm, [A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]], mat, A[i] - c0); f.smooth = True
    if cap0: ngon(bm, A, cap0, -ax)
    if cap1: ngon(bm, B, cap1, ax)
    return A, B
def rings_skin(bm, R, mat, close=True):
    """a closed form through rings of points (each ring the same count)"""
    n = len(R[0]); c = sum((sum(r, Vector()) / n for r in R), Vector()) / len(R)
    for l in range(len(R) - 1):
        for i in range(n):
            j = (i + 1) % n; f = ngon(bm, [R[l][i], R[l + 1][i], R[l + 1][j], R[l][j]], mat, (R[l][i] + R[l + 1][j]) / 2 - (sum(R[l], Vector()) / n + sum(R[l + 1], Vector()) / n) / 2); f.smooth = True
    if close: ngon(bm, R[0], mat, sum(R[0], Vector()) / n - c); ngon(bm, R[-1], mat, sum(R[-1], Vector()) / n - c)
AMBER, RED, CLEAR = '#e58a1c', '#b3261e', '#d6d3cf'

# =============================================================================================== F3. the tail: lamps, strip, garnish
# Two round lamps a side seated on the body-colour panel (centres 432 and 602 mm out, 810 up, radius 80 with their rims:
# the blueprint's rear view and the blue car, docs/systems/117 §21, §24); under them the clear strip from the lid's edge
# round the corner (reversing lamp inboard, turn lamp outboard); between the strips the lid's garnish (its lettering left off).
def tail():
    t = bmesh.new()
    for y in (432.0, 602.0): disc_lamp(t, 'rear', y, 810.0, 80.0, 68.0, 4.0)
    car.add('tailLamp', t, '', 'pair'); car.parts['tailLamp']['tint'] = {'lamp_lens': RED}; lamp_slot('tail', 'tailLamp'); lamp_slot('brake', 'tailLamp')
    ys = [301, 380, 455, 520, 574, 620, 665, 705, 735]
    for nm, a, b, col, role in (('reverseLamp', 0, 4, CLEAR, 'reverse'), ('turnLampR', 4, 8, AMBER, 'turnR')):
        s_ = bmesh.new(); up = [on('rear', y, 730, 5.0)[0] for y in ys[a:b + 1]]; lo = [on('rear', y, 694, 5.0)[0] for y in ys[a:b + 1]]; quad_strip(s_, up, lo, 'lamp_lens', flip=True)
        b0 = [on('rear', y, 733, -1.0)[0] for y in ys[a:b + 1]]; b1 = [on('rear', y, 691, -1.0)[0] for y in ys[a:b + 1]]; quad_strip(s_, b0, up, 'lamp_house', flip=True); quad_strip(s_, lo, b1, 'lamp_house', flip=True)
        car.add(nm, s_, '', 'pair'); car.parts[nm]['tint'] = {'lamp_lens': col}; lamp_slot(role, nm)
    g = bmesh.new(); gy = [0, 100, 200, 301]; up = [on('rear', y, 730, 4.0)[0] for y in gy]; lo = [on('rear', y, 694, 4.0)[0] for y in gy]; quad_strip(g, up, lo, 'paint', flip=True)
    quad_strip(g, [on('rear', y, 733, -1.0)[0] for y in gy], up, 'paint', flip=True); quad_strip(g, lo, [on('rear', y, 691, -1.0)[0] for y in gy], 'paint', flip=True)
    car.add('tailGarnish', g, 'boot', 'weld'); c, n = on('rear', 0, 712, 5.0); slot('SLOT_logo_rear', c, (1, 0, 0), 420, 30); c, n = on('rear', 0, 815, 1.0); slot('SLOT_crestR', c, (1, 0, 0), 60, 60)
    # the lamps' housing: its outline (the blueprint's rear view: the pointed outer top corner) as a drawn line on the panel
    ol = [on('rear', a, b, 1.0)[0] for a, b in SH.RE('lamp_cluster')]; car.lines.append(dict(kind='lamp', part='tailHousing', mirror='pair', pts=[tuple(round(c, 1) for c in p) for p in ol if p is not None], closed=True))
tail()

# =============================================================================================== F4. the rear bumper: plate recess, exhaust pocket and tips
def bumper_rear_openings():
    b = take(G.faces('bumperR'), 'paint', G.bm); shrink(b, list(b.faces), 2.5, not_centre); b = CL.mirrored(b); C = Cutter(b); K = dict(kind='trim', name='bumperR')
    C.add('rear', rounded(rect(-200, 200, 345, 500, 14), 2), 13, 'paint', 'paint', follow=True, mirror=False, **K)            # the plate's recess: a step in the face (docs/systems/117 §24: 400 wide)
    C.add('rear', rounded(rect(270, 520, 270, 404, 18), 2), 75, 'trim_black', 'trim_black', mirror=False, **K)               # the exhaust's pocket, on the left (y 270-520)
    h = [C.hit('rear', y, 345) for y in (345, 448)]
    out = C.cut(chamfer=CHAM); arch_flange(out, True); car.add('bumperR', out, '', 'none'); car.lines += C.outlines
    car.meta['sockets'].append(dict(id='SOCKET_bumperR', kind='bumper', stock='bumperR')); p = C.hit('rear', 0, 425); slot('SLOT_plateR', (p or Vector((4650, 0, 425))) + Vector((-10, 0, 0)), (1, 0, 0), 330, 165)
    ex = bmesh.new()
    for k, (y, hh) in enumerate(zip((345, 448), h)):
        x1 = (hh.x if hh is not None else 4640) + 22; c0, c1 = Vector((x1 - 150, y, 338)), Vector((x1, y, 338))
        tube(ex, c0, c1, 43, 'chrome'); A, B = tube(ex, c1 - Vector((60, 0, 0)), c1, 37, 'trim_black', cap0='trim_black')
        O = [c1 + (p - c1).normalized() * 43 for p in B]
        for i in range(12): ngon(ex, [O[i], O[(i + 1) % 12], B[(i + 1) % 12], B[i]], 'chrome', Vector((1, 0, 0)))
        slot('SLOT_exhaust_%d' % (k + 1), c1, (1, 0, 0), 86, 86)
    car.add('exhaustTips', ex, '', 'none'); car.meta['sockets'].append(dict(id='SOCKET_exhaust', kind='exhaust', stock='exhaustTips'))

# the arches' lips: a panel's edge on an arch's circle turns in 26 mm (a rolled lip), its other edges return 12 mm
def on_arch(e):
    for a in ('F', 'R'):
        (cx, cz), r = SH.ARCH[a]['c'], SH.ARCH[a]['r']
        if all(abs(math.hypot(v.co.x - cx, v.co.z - cz) - r) < 4.0 and v.co.z > cz - 40 for v in e.verts): return True
    return False
def arch_flange(b, centre_open=False):
    flange(b, 26.0, 'paint', lambda e: on_arch(e) and (centre_open or not centre(e)), direction=lambda v: Vector((0, -1 if v.co.y > 0 else 1, 0)))
    flange(b, RET, 'paint', lambda e: not on_arch(e) and (centre_open or not centre(e)) and not any(abs(math.hypot(v.co.x - SH.ARCH[a]['c'][0], v.co.z - SH.ARCH[a]['c'][1]) - SH.ARCH[a]['r']) < 4.0 and abs(v.co.y) < SH.Y_OUT(v.co.x) - 20 for a in ('F', 'R') for v in e.verts))
bumper_front_openings(); bumper_rear_openings()

# =============================================================================================== F5. the wing
# (docs/systems/117 §24: the stays' levels [front x, rear x, inner y, outer y, height at front, at rear] from the
# blueprint's side and rear views; the blade's section from the side view)
def wing():
    LV = [[4082, 4510, 546, 708, 968, 925], [4122, 4520, 556, 670, 1050, 1045], [4218, 4538, 567, 634, 1108, 1108], [4284, 4551, 577, 613, 1150, 1170], [4304, 4548, 584, 605, 1173, 1196]]
    def ring(xf, xr, yi, yo, zf, zr):
        a = (xr - xf) * 0.16; ym = (yi + yo) / 2; xm = (xf + xr) / 2; k = 0.72; z = lambda x: zf + (zr - zf) * (x - xf) / (xr - xf)
        return [Vector((x, y, z(x))) for x, y in ((xf, ym), (xf + a, ym + (yo - ym) * k), (xm, yo), (xr - a, ym + (yo - ym) * k), (xr, ym), (xr - a, ym - (ym - yi) * k), (xm, yi), (xf + a, ym - (ym - yi) * k))]
    R = [ring(*l) for l in LV]; top = R[-1]; cap = [p + Vector((0, 0, 9)) * (1 if i in (0, 4) else 1) for i, p in enumerate(top)]; m = sum(top, Vector()) / 8
    R.append([p.lerp(m, 0.45) + Vector((0, 0, 9)) for p in top])          # the head's round ridge
    st = bmesh.new(); rings_skin(st, R, 'paint'); car.add('wingStay', st, 'boot', 'pair'); car.parts['wingStay']['sharp'] = 50.0
    sec = [(4322, 1148), (4342, 1164), (4420, 1174), (4500, 1179), (4546, 1181), (4547, 1168), (4480, 1147), (4385, 1134), (4338, 1136)]; bl = bmesh.new(); ys = [0.0, 300.0, 586.0]
    rings_skin(bl, [[Vector((x, y, z)) for x, z in sec] for y in ys], 'paint', close=False); car.add('wingBlade', bl, 'boot', 'weld'); car.parts['wingBlade']['sharp'] = 50.0
    car.meta['sockets'].append(dict(id='SOCKET_wing', kind='wing', stock=['wingStay', 'wingBlade'])); car.meta['zones'].append(dict(id='ZONE_deck', kind='mount', parts=['boot']))
wing()

# =============================================================================================== F6. mirrors, handles, repeaters, fuel lid
def small_parts():
    # the door mirror (docs/systems/117 §18: the blueprint's side and front views): a foot on the door's front corner, a wedge housing, the glass in its back
    def sec(x0, x1, y, z0, z1, cut): return [Vector(p) for p in ((x0 + cut, y, z0), (x1 - cut * 0.4, y, z0), (x1, y, z0 + cut), (x1, y, z1 - cut), (x1 - cut * 0.6, y, z1), (x0 + cut * 1.6, y, z1), (x0, y, z1 - cut * 1.4), (x0, y, z0 + cut))]
    rg = [sec(1800, 1900, 842, 930, 1008, 16), sec(1792, 1925, 878, 918, 1030, 22), sec(1808, 1936, 968, 922, 1028, 24), sec(1838, 1930, 996, 940, 1012, 20)]
    m = bmesh.new(); rings_skin(m, rg, 'paint'); f0 = [Vector(p) for p in ((1745, 806, 922), (1830, 806, 922), (1815, 806, 968), (1772, 806, 950))]; f1 = [Vector(p) for p in ((1806, 846, 934), (1880, 846, 934), (1880, 846, 990), (1810, 846, 980))]
    rings_skin(m, [f0, f1], 'trim_black', close=False)
    ngon(m, [Vector(p) for p in ((1938, 886, 932), (1938, 960, 936), (1938, 960, 1014), (1938, 886, 1016))], 'mirror', Vector((1, 0, 0)))          # the glass
    ngon(m, [Vector(p) for p in ((1790, 905, 936), (1790, 962, 938), (1790, 962, 954), (1790, 905, 952))], 'lamp_lens', Vector((-1, 0, 0)))      # the repeater's lens slot in the housing's front
    car.add('mirror', m, 'door', 'pair'); car.parts['mirror']['tint'] = {'lamp_lens': AMBER}; car.parts['mirror']['sharp'] = 50.0; lamp_slot('repeater', 'mirror'); car.meta['sockets'].append(dict(id='SOCKET_mirror', kind='mirror', stock='mirror'))
    # the flap handle (blueprint side view: its surround x 2615-2810, z 778-850; the flap in it)
    h = bmesh.new(); patch(h, 'left', rounded(rect(2615, 2810, 778, 850, 30), 3), 1.5, 'trim_black'); patch(h, 'left', rounded(rect(2642, 2792, 800, 842, 10), 1), 6.0, 'paint', edge='paint')
    car.add('doorHandle', h, 'door', 'pair')
    # the wing's side repeater behind the front arch (blueprint side view: x 1412-1492, z 605-645)
    r = bmesh.new(); patch(r, 'left', rounded(rect(1412, 1492, 605, 645, 12), 2), 4.0, 'lamp_lens', edge='lamp_house'); car.add('sideRepeater', r, '', 'pair'); car.parts['sideRepeater']['tint'] = {'lamp_lens': AMBER}; lamp_slot('repeater', 'sideRepeater')
    # the fuel lid on the right rear quarter: its line (place from the blue car's photograph: approximate, no square-on drawing of that side)
    ol = [on('right', a, b, 1.0)[0] for a, b in rounded(rect(3850, 4010, 770, 905, 22), 3)]; car.lines.append(dict(kind='panel', part='fuelLid', mirror='none', pts=[tuple(round(c, 1) for c in p) for p in ol if p is not None], closed=True))
small_parts()
