# The E46 block's picture, stage 4 (docs/decisions.md 2026-11-30: block first, user check, then flat painting after the
# straight photographs, no photograph's pixels; docs/systems/141 lamp recipe): where each face lies on it (charts: one
# projection a view, chosen by the face's part, swatch and the way it faces) and the painting itself. Flat colours,
# crisp section edges, soft masses only inside a lamp's sections; no icons, bulbs, prisms or brand marks.
# All numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up), at the real proportions (the export
# stylizes positions only; the picture follows the faces).
#   python tools/blender/cars/e46_atlas.py [out.png]        (e46_block.py --export paints it too)
import math, os, sys
N = 2048
# ---- charts: (left, top, px a mm) on the picture
SIDE = (8, 8, 0.42)          # u = x, v = 1400 - z: the paint's sides (door handle, gill, side strip, belt seal, shut line accents)
FRONT = (8, 552, 0.95)       # u = |y|, v = 790 - z: the kidneys' slats, the intake's and the side openings' mesh
LAMP = (860, 552, 1.55)      # u = |y| - 290, v = 720 - z: the head lamp's case, bowls and corner lamp
NOSE = (1670, 552, 1.6)      # u = |y|, v = x - 100: the bonnet's nose (the roundel, a plain disc)
FOG = (1240, 830, 1.6)       # u = |y| - 560, v = 400 - z: the fog lamp's bowl
REAR = (8, 1180, 0.95)       # u = |y|, v = 1090 - z: the tail lamps, the boot lid's roundel
BLANK = (950, 1500)          # a white place: every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)          # left, top, size: the wheel library's picture (wheels.paint()), as it is
# flat swatches (a face's whole colour)
SWATCHES = ['mesh', 'duct', 'bowlwall', 'bowl', 'corner', 'red', 'clear', 'slats', 'amber', 'lens', 'silver', 'hlcase', 'mirror', 'badge', 'gill', 'strip', 'liner']
RGB = {'mesh': (34, 35, 38), 'duct': (44, 45, 48), 'bowlwall': (190, 194, 200), 'bowl': (226, 229, 233), 'corner': (214, 214, 208), 'red': (168, 22, 26),
       'clear': (214, 214, 218), 'slats': (22, 22, 24), 'amber': (214, 132, 36), 'lens': (200, 205, 210), 'silver': (222, 224, 228), 'hlcase': (38, 40, 45), 'mirror': (120, 130, 142), 'badge': (196, 200, 206), 'gill': (40, 42, 46), 'strip': (196, 200, 206),
       'liner': (118, 120, 124)}          # the headliner: the interior photos' mid grey (anthracite cloth), lighter than the dark slot
CELL = 26; PITCH = 34
def cell_px(name): k = SWATCHES.index(name); return (895 + PITCH * (k % 3), 1200 + PITCH * (k // 3))          # in the free column beside REAR

# ---- the lamps' numbers (e46_block.py builds the shapes from these too). The inner end (the first two points) is read off
# photo_front_m3_straight (scaled by the kidneys' outer edge, y 281): its foot at y 335 and its middle at y 366, z 672 hug the
# inner bowl (measured.json's 311 / 355 left a dark wedge twice the photo's between the bowl and the nose)
HL_OUT = [(120, 335, 594), (138, 366, 672), (148, 386, 695), (169, 432, 701), (230, 572, 703), (286, 686, 701), (320, 726, 689), (337, 745, 666), (356, 769, 602), (357, 771, 584), (344, 764, 573),
          (226, 625, 574), (199, 564, 571), (189, 540, 579), (183, 526, 591), (166, 476, 591), (159, 458, 577), (148, 424, 571), (139, 400, 577), (132, 378, 591)]
HL_BOWLS = [(431, 638, 62.0, 78.0), (580, 637, 62.0, 92.0)]          # photo_crosscheck: centres y 431 / 580, z 638, diameter ~133; the floors' depth behind the glass (inner: reflector, outer: projector)
HL_SPLIT = 640.0          # the corner lamp's lens begins here
HL_BACK = 30.0            # the case's back plate behind the outline
def hl_din(y):
    """into the car, square to the head lamp's face in plan (y, x components of the unit vector): it turns with the corner"""
    t = min(max((y - 560) / 200.0, 0), 1); vx, vy = 1.0, -0.22 - 0.55 * t; l = math.hypot(vx, vy); return vx / l, vy / l
TL_BODY = [(552, 897), (535, 880), (503, 780), (467, 700), (738, 699), (747, 714), (743, 744), (715, 824), (691, 870), (666, 891)]
TL_LID = [(518, 829), (410, 825), (398, 821), (385, 808), (363, 764), (351, 732), (353, 712), (368, 701), (462, 699)]
# the bands the tail lamps' plates are cut into (z from, z to, swatch): rear photo (body part: clear above, red below;
# lid part: red with the clear reverse strip high in it)
TL_BODY_BANDS = [(None, 815, 'red'), (815, None, 'clear')]
TL_LID_BANDS = [(None, 768, 'red'), (768, 807, 'clear'), (807, None, 'red')]
KIDNEY = [(103, 236, 703), (95, 114, 709), (92, 52, 707), (84, 24, 697), (81, 13, 684), (67, 5, 602), (64, 12, 562), (68, 62, 541), (72, 122, 541), (77, 192, 545), (84, 245, 565), (91, 275, 626), (95, 281, 666), (98, 273, 686)]
# the surround's width (photo_front_m3_straight, scaled by the outer edge: about 23 mm at the sides, 16 at the top, 19 below): the
# outline moved in KIDNEY_RIM mm, then pulled in across the car by KIDNEY_RIM_Y about its middle
KIDNEY_RIM = 18.0; KIDNEY_RIM_Y = 0.96
def kidney_open(loop, rim=KIDNEY_RIM, inset=None):
    """the opening inside the surround of a kidney outline (points whose numbers 1, 2 are y, z; `inset` the polygon inset to use)"""
    I = inset(loop, rim); ys = [q[-2] for q in loop]; yc = (min(ys) + max(ys)) / 2
    return [tuple(q[:-2]) + (yc + (q[-2] - yc) * KIDNEY_RIM_Y, q[-1]) for q in I]
FOG_C = (170.0, 628.0, 349.0); FOG_D = (1.0, -0.6)          # the fog lamp's centre and its axis in plan (into the car)

def place(part, mat, swatch, n, c, co):
    """where a point `co` of a face (its part, material, swatch, normal n and middle c) lies on the picture, px from the top left"""
    x, y, z = co; ay = abs(y); P = lambda ch, a, b: (ch[0] + a * ch[2], ch[1] + b * ch[2])
    if mat == 'painted':
        if swatch == 'slats': return P(FRONT, ay, 790 - z)
        if part == 'bumperF' and swatch in ('mesh', 'duct'): return P(FRONT, ay, 790 - z)
        if part == 'bumperF' and swatch in ('bowl', 'bowlwall'): return P(FOG, ay - 560, 400 - z)
        if part.startswith('headlamp') and swatch in ('bowl', 'bowlwall', 'corner', 'hlcase'): return P(LAMP, ay - 290, 720 - z)
        if part.startswith('taillamp') and swatch in ('red', 'clear', 'amber'): return P(REAR, ay, 1090 - z)
        if swatch == 'badge': return P(NOSE, ay, x - 100) if part == 'bonnet' else P(REAR, ay, 1090 - z)
        if swatch in ('gill', 'strip'): return P(SIDE, x, 1400 - z)
        return cell_px(swatch) if swatch in RGB else BLANK
    if mat != 'paint' or part.startswith(('mirror', 'headlamp', 'wing', 'wheel', 'grille', 'taillamp')): return BLANK
    if part == 'bonnet' and c[0] < 300 and abs(c[1]) < 160 and n[2] > 0.3: return P(NOSE, ay, x - 100)
    if part == 'boot' and n[0] > 0.5 and c[0] > 4150: return P(REAR, ay, 1090 - z)
    if part.startswith(('body', 'door', 'fender', 'skirt', 'bumper')) and abs(n[1]) > 0.55 and n[1] * c[1] > 0 and abs(c[1]) > 600: return P(SIDE, x, 1400 - z)
    return BLANK
def uv(part, mat, swatch, n, c, co):
    p = place(part, mat, swatch, n, c, co); return (p[0] / N, 1 - p[1] / N)

def _inset2(loop, w):
    """a closed (a, b) loop moved in by w"""
    n = len(loop); area = sum(loop[i][0] * loop[(i + 1) % n][1] - loop[(i + 1) % n][0] * loop[i][1] for i in range(n)); sg = 1.0 if area > 0 else -1.0; out = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        d1 = (p1[0] - p0[0], p1[1] - p0[1]); d2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1 = math.hypot(*d1) or 1; l2 = math.hypot(*d2) or 1; n1 = (-d1[1] / l1 * sg, d1[0] / l1 * sg); n2 = (-d2[1] / l2 * sg, d2[0] / l2 * sg)
        m = (n1[0] + n2[0], n1[1] + n2[1]); ml = math.hypot(*m)
        k = min(1.0 / max(ml / 2, 0.45), 2.2) if ml > 1e-6 else 1.0; m = (m[0] / (ml or 1) * k, m[1] / (ml or 1) * k)
        out.append((p1[0] + m[0] * w, p1[1] + m[1] * w))
    return out

# ------------------------------------------------------------------------------------------------ the painting
def paint(out):
    from PIL import Image, ImageDraw, ImageFilter
    K = 2; W = N * K; im = Image.new('RGB', (W, W), (255, 255, 255))
    P = lambda ch, a, b: ((ch[0] + a * ch[2]) * K, (ch[1] + b * ch[2]) * K)
    S = lambda ch, mm: mm * ch[2] * K
    def poly(ch, pts, fill, target=None): ImageDraw.Draw(target or im).polygon([P(ch, a, b) for a, b in pts], fill=fill)
    def line(ch, pts, fill, w, target=None): ImageDraw.Draw(target or im).line([P(ch, a, b) for a, b in pts], fill=fill, width=max(1, round(S(ch, w))), joint='curve')
    def ell(ch, a, b, rx, ry, fill, target=None):
        c = P(ch, a, b); ImageDraw.Draw(target or im).ellipse([c[0] - S(ch, rx), c[1] - S(ch, ry), c[0] + S(ch, rx), c[1] + S(ch, ry)], fill=fill)
    def rrect(ch, a0, b0, a1, b1, r, fill, target=None, outline=None, width=0):
        A, B = P(ch, a0, b0), P(ch, a1, b1); ImageDraw.Draw(target or im).rounded_rectangle([min(A[0], B[0]), min(A[1], B[1]), max(A[0], B[0]), max(A[1], B[1])], radius=S(ch, r), fill=fill,
                                                                                         outline=outline, width=max(0, round(S(ch, width))))
    def mask_of(ch, pts):
        m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).polygon([P(ch, a, b) for a, b in pts], fill=255); return m
    def soft(ch, pts, base, masses, blur):
        """one section: its crisp outline filled with base, soft masses ((a, b, rx, ry, colour)) inside it, blurred, kept inside the outline"""
        mk = mask_of(ch, pts); box = mk.getbbox(); pad = int(S(ch, blur) * 3) + 4
        box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, W), min(box[3] + pad, W))
        lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        for a, b, rx, ry, col in masses:
            q = P(ch, a, b); d.ellipse([q[0] - box[0] - S(ch, rx), q[1] - box[1] - S(ch, ry), q[0] - box[0] + S(ch, rx), q[1] - box[1] + S(ch, ry)], fill=col)
        lay = lay.filter(ImageFilter.GaussianBlur(S(ch, blur))); im.paste(lay, box[:2], mk.crop(box))
    def mesh(ch, pts, base, wire, pitch, w):
        """a diamond mesh inside an outline (lines at +-45 degrees on the chart)"""
        mk = mask_of(ch, pts); box = mk.getbbox(); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        st = S(ch, pitch); L = box[2] - box[0] + box[3] - box[1]; ww = max(1, round(S(ch, w))); k = -L
        while k < L:
            d.line([(k, 0), (k + L, L)], fill=wire, width=ww); d.line([(k, L), (k + L, 0)], fill=wire, width=ww); k += st
        im.paste(lay, box[:2], mk.crop(box))
    def shade_band(ch, pts, a0, a1, top, dark):
        """darken an outline's top `top` mm toward its edge (the depth's soft shadow under a lip), by up to `dark`"""
        mk = mask_of(ch, pts); box = mk.getbbox(); g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0); d = ImageDraw.Draw(g); h = max(1, int(S(ch, top)))
        for r in range(h): d.line([(0, r), (g.width, r)], fill=int(255 * dark * (1 - r / h) ** 1.6))
        blackl = Image.new('RGB', g.size, (0, 0, 0)); region = im.crop(box); region = Image.composite(blackl, region, g); im.paste(region, box[:2], mk.crop(box))
    TONE = (150, 153, 160)          # a shut line the geometry's 4 mm gap does not carry at phone size: a quiet darker tone on the paint
    SEAL = (38, 39, 42)             # rubber

    # ---- the kidneys (FRONT): the opening's floor black, eleven vertical slats painted silver-grey with a lit and a shaded side,
    # the top under the surround's lip shaded (depth); the surround itself is the flat bright silver swatch
    KO = [(q[1], q[2]) for q in KIDNEY]; KF = kidney_open(KO, KIDNEY_RIM - 1, _inset2); F = lambda y, z: (y, 790 - z)
    kf = [F(a, b) for a, b in KF]; poly(FRONT, kf, (12, 12, 14))
    ys = [a for a, b in KF]; y0, y1 = min(ys) + 6, max(ys) - 6; nb = 11; pitch = (y1 - y0) / (nb - 1)
    lay = Image.new('RGB', (W, W), (12, 12, 14)); d = ImageDraw.Draw(lay)
    for k in range(nb):
        yc = y0 + pitch * k; top, bot = 760, 520
        rr = lambda a0, a1, col: d.rectangle([P(FRONT, a0, 790 - top)[0], P(FRONT, a0, 790 - top)[1], P(FRONT, a1, 790 - bot)[0], P(FRONT, a1, 790 - bot)[1]], fill=col)
        rr(yc - 5.0, yc + 5.0, (150, 154, 160)); rr(yc - 5.0, yc - 2.5, (196, 200, 206)); rr(yc + 2.5, yc + 5.0, (82, 85, 90))
    im.paste(lay, (0, 0), mask_of(FRONT, kf)); shade_band(FRONT, kf, 0, 0, 34, 0.75)
    # ---- the centre intake and the side openings (FRONT): a dark diamond mesh, wide enough to read at phone size, shaded at the top
    intake = [F(-8, 418), F(352, 418), F(352, 236), F(-8, 236)];          # past y 0 into the margin: the centre seam samples mesh, not the white beside the chart
    mesh(FRONT, intake, (13, 14, 16), (66, 69, 75), 22, 4.5); shade_band(FRONT, intake, 0, 0, 40, 0.6)
    duct = [F(420, 420), F(705, 420), F(705, 285), F(420, 285)]; mesh(FRONT, duct, (13, 14, 16), (66, 69, 75), 22, 4.5); shade_band(FRONT, duct, 0, 0, 40, 0.6)
    # ---- the fog lamp (FOG): the wall from a dim rim to a bright floor, the floor pale with a soft lighter streak, a small grey centre
    dx, dy = FOG_D; l = math.hypot(dx, dy); dx, dy = dx / l, dy / l; uy = dx          # the across-axis's y share
    Fo = lambda y, z: (y - 560, 400 - z)
    def at(off): return FOG_C[1] + dy * off
    for k in range(12):          # the wall: rings from the rim (4 mm back) to the floor (26 mm back), dark to bright
        t = k / 11.0; off = 4 + 22 * t; rx = (48 - 18 * t) * uy; rz = 38 - 14 * t; col = tuple(round(a + (b - a) * t) for a, b in zip((118, 122, 128), (214, 217, 222)))
        ell(FOG, *Fo(at(off), FOG_C[2]), rx + 3, rz + 3, col)
    soft(FOG, [Fo(at(26) + 30 * uy * math.cos(a), FOG_C[2] + 24 * math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]], (226, 229, 233),
         [(*Fo(at(26) - 6, FOG_C[2] + 6), 10, 16, (244, 246, 248)), (*Fo(at(26), FOG_C[2] - 2), 6, 6, (170, 174, 180))], 3)
    # ---- the head lamp (LAMP): the case dark (a little lighter low down), the eyebrow along its top edge, two bowls by the
    # recipe (walls from a dim rim to a bright floor, the floors one step brighter than the paint's middle tone; the outer one
    # a projector: a darker lens boss in its floor, the inner one a reflector: a plain bright floor, a small grey cap), the
    # corner lamp clear with a soft amber mass and a crisp divide. Section edges crisp; no rings, bulbs or prisms
    Lp = lambda y, z: (y - 290, 720 - z); OUT = [Lp(q[1], q[2]) for q in HL_OUT]
    big = [Lp(a, b) for a, b in _inset2([(q[1], q[2]) for q in HL_OUT], -10.0)]
    soft(LAMP, big, (36, 38, 43), [(*Lp(520, 585), 160, 22, (52, 55, 61)), (*Lp(400, 590), 80, 16, (48, 50, 56))], 9)
    top = [(q[1], q[2]) for q in HL_OUT[1:9]]          # the top edge, inner to outer
    brow = [Lp(a, b + 12) for a, b in top] + [Lp(a, b - 6) for a, b in reversed(top)]; poly(LAMP, brow, (150, 154, 160))
    line(LAMP, [Lp(a, b - 6) for a, b in top], (18, 19, 21), 2.2)
    for (yc, zc, r, deep), kind in zip(HL_BOWLS, ('reflector', 'projector')):
        ux, vy = hl_din(yc)          # into the car: y share vy; the bowl's across axis (square to it in plan) has a y share ux
        for k in range(16):          # the wall: from the hole (30 mm back, radius r) to the floor (deep, 0.55 r), dim to bright
            t = k / 15.0; off = HL_BACK + (deep - HL_BACK) * t; rr_ = r * (1 - 0.45 * t)
            col = tuple(round(a + (b - a) * t ** 0.8) for a, b in zip((104, 108, 114), (206, 210, 216)))
            ell(LAMP, *Lp(yc + vy * off, zc), rr_ * ux + (2.5 if k == 0 else 0), rr_ + (2.5 if k == 0 else 0), col)
        fy = yc + vy * deep; fr = r * 0.55
        floor = [Lp(fy + (fr + 1.5) * ux * math.cos(a), zc + (fr + 1.5) * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
        if kind == 'reflector':
            soft(LAMP, floor, (228, 231, 235), [(*Lp(fy - 10, zc + 8), 12, 20, (244, 246, 248)), (*Lp(fy + 12, zc - 12), 16, 10, (208, 212, 218)), (*Lp(fy, zc), 5, 5, (150, 154, 160))], 3.5)
        else:
            soft(LAMP, floor, (218, 222, 226), [(*Lp(fy + 4, zc - 10), 22, 12, (200, 204, 210))], 4)
            boss = [Lp(fy + 21 * ux * math.cos(a), zc + 21 * math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]]
            soft(LAMP, boss, (86, 94, 106), [(*Lp(fy - 6, zc + 7), 8, 7, (168, 178, 192)), (*Lp(fy + 4, zc - 10), 16, 7, (60, 66, 76))], 2.5)
    corner = [Lp(HL_SPLIT, 720), Lp(800, 720), Lp(800, 550), Lp(HL_SPLIT, 550)]
    soft(LAMP, corner, (216, 216, 212), [(*Lp(690, 625), 24, 34, (230, 150, 48)), (*Lp(692, 630), 10, 16, (246, 190, 96)), (*Lp(740, 660), 30, 20, (198, 200, 202))], 7)
    line(LAMP, [Lp(HL_SPLIT, 720), Lp(HL_SPLIT, 550)], (58, 60, 64), 2.5)
    brow2 = [Lp(a, b + 12) for a, b in top if a >= HL_SPLIT - 5] + [Lp(a, b - 6) for a, b in reversed(top) if a >= HL_SPLIT - 5]
    if len(brow2) >= 3: poly(LAMP, brow2, (150, 154, 160))
    # ---- the bonnet's roundel (NOSE): a plain disc, no mark
    No = lambda y, x: (y, x - 100)
    for rr_, col in ((42, (34, 36, 40)), (37, (196, 200, 206)), (30, (232, 234, 238))): ell(NOSE, *No(0, 190), rr_, rr_, col)
    # ---- the tail lamps (REAR): flat sections by the rear photograph. Body part: clear above (a pale tone, a faint warm mass),
    # red below (a soft lighter middle, darker toward the case); lid part: red with the clear reverse strip high in it,
    # red margins at its ends. Crisp edges only where the sections meet; no grid, bulbs or rings
    R = lambda y, z: (y, 1090 - z)
    def lamp_mask(O, z0, z1, grow=8.0):
        pts = _inset2(O, -grow); return [R(a, min(max(b, z0), z1)) for a, b in pts]
    soft(REAR, lamp_mask(TL_BODY, 600, 815), (166, 22, 26), [(*R(610, 760), 110, 40, (194, 40, 40)), (*R(620, 700), 160, 14, (132, 14, 18)), (*R(730, 760), 30, 60, (140, 16, 20))], 10)
    soft(REAR, lamp_mask(TL_BODY, 815, 960), (218, 218, 222), [(*R(600, 860), 70, 22, (232, 226, 216)), (*R(610, 820), 140, 6, (196, 198, 204))], 6)
    line(REAR, [R(440, 815), R(780, 815)], (96, 18, 20), 2.0)
    soft(REAR, lamp_mask(TL_LID, 600, 960), (166, 22, 26), [(*R(440, 750), 70, 34, (194, 40, 40)), (*R(430, 705), 100, 10, (132, 14, 18))], 10)
    soft(REAR, [R(372, 768), R(500, 768), R(500, 807), R(372, 807)], (214, 214, 218), [(*R(436, 790), 50, 10, (232, 232, 236)), (*R(436, 770), 60, 4, (192, 194, 200))], 3)
    line(REAR, [R(372, 768), R(500, 768), R(500, 807), R(372, 807), R(372, 768)], (96, 18, 20), 1.6)
    for rr_, col in ((37, (34, 36, 40)), (33, (196, 200, 206)), (26, (232, 234, 238))): ell(REAR, *R(0, 935), rr_, rr_, col)          # the boot lid's roundel: a plain disc
    # ---- the sides (SIDE): door handle and key, the gill behind the front wheel, the side strip, the belt's rubber seal, shut line accents
    Sd = lambda x, z: (x, 1400 - z)
    rrect(SIDE, 2500, 1400 - 846, 2668, 1400 - 812, 11, None, outline=(60, 62, 66), width=2.6)          # the pull handle: body colour, its outline
    rrect(SIDE, 2506, 1400 - 813, 2662, 1400 - 805, 4, (52, 54, 58))                                     # the dark pocket under it
    line(SIDE, [Sd(2512, 840), Sd(2650, 840)], (206, 208, 212), 1.6)                                       # the lit top of the grip (a lighter paint tone)
    ell(SIDE, *Sd(2652, 829), 8, 8, (64, 66, 70)); ell(SIDE, *Sd(2652, 829), 5.5, 5.5, (168, 171, 176)); line(SIDE, [Sd(2652, 833), Sd(2652, 825)], (44, 45, 48), 1.4)          # the key's lock
    gill = [Sd(1150, 734), Sd(1372, 738), Sd(1386, 724), Sd(1378, 694), Sd(1150, 688), Sd(1134, 698), Sd(1130, 712), Sd(1134, 726)]
    poly(SIDE, gill, (200, 204, 210))          # the gill's bright surround
    inner = [Sd(1156, 728), Sd(1366, 732), Sd(1376, 723), Sd(1370, 699), Sd(1156, 694), Sd(1142, 701), Sd(1139, 712), Sd(1142, 722)]
    poly(SIDE, inner, (24, 25, 28))
    for zz in (703.5, 712, 720.5):
        line(SIDE, [Sd(1146, zz), Sd(1370, zz + 2)], (176, 180, 186), 3.0)
    rrect(SIDE, 1222, 1400 - 533, 1338, 1400 - 521, 6, (196, 200, 206), outline=(70, 72, 76), width=1.4)           # the side strip on the wing's low line
    seal = lambda x0, x1: line(SIDE, [Sd(x, z - 3.5) for x, z in [(x, _R6z(x)) for x in range(int(x0), int(x1) + 1, 20)]], SEAL, 7)
    seal(1515, 2828); seal(2850, 3385)
    # shut line accents along the measured door gap (front, bottom, rear) and the rear bumper's side seam
    door_f = [(1416, 320), (1408, 360), (1396, 480), (1392, 520), (1390, 560), (1392, 640), (1396, 680), (1400, 720), (1406, 760), (1418, 800), (1434, 840), (1452, 880), (1462, 906)]
    door_r = [(2610, 290), (2632, 360), (2648, 400), (2662, 440), (2672, 480), (2684, 520), (2694, 560), (2704, 600), (2712, 640), (2720, 680), (2724, 720), (2728, 760), (2728, 800), (2724, 840), (2712, 880), (2700, 930)]
    door_b = [(1416, 288), (1550, 286), (1750, 288), (2050, 282), (2250, 296), (2450, 300), (2610, 302)]
    for L_ in (door_f, door_r, door_b): line(SIDE, [Sd(a, b) for a, b in L_], TONE, 3.2)
    line(SIDE, [Sd(x, z) for x, z in [(3718, 613), (3840, 616), (4100, 622), (4289, 628)]], TONE, 3.2)
    im = im.resize((N, N), Image.LANCZOS).convert('RGBA')          # RGBA: the wheel windows' alpha 0, the rest 255
    dd = ImageDraw.Draw(im)
    for k in SWATCHES: x, y = cell_px(k); dd.rectangle([x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2], fill=RGB[k] + (255,))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

# the belt line's height along the car (the body's row 6, e46_block.py _R6), for the seal under it
_R6 = [(1510, 908), (1600, 910), (1760, 913), (2000, 920), (2400, 930), (2700, 940), (2834, 973), (3100, 973), (3390, 974)]
def _R6z(x):
    for (a, za), (b, zb) in zip(_R6, _R6[1:]):
        if a <= x <= b: return za + (zb - za) * (x - a) / (b - a)
    return _R6[0][1] if x < _R6[0][0] else _R6[-1][1]

if __name__ == '__main__':
    print(paint(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'render', 'car', 'e46', 'pkg2_v2', 'atlas.png')))          # the older build's picture (the game's E46 is e46v3's)
