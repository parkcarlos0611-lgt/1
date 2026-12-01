# The N33 (v2) picture (docs/decisions.md 2026-11-30: flat painting after the straight photographs, no photograph's pixels;
# docs/systems/141 lamp recipe: bright bowls, crisp section edges, soft masses only inside a lamp's sections, no rings or
# grids): where each face lies on it (charts: one projection a view, chosen by the face's part, swatch and the way it
# faces) and the painting itself. Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up) at the real
# proportions, the face's heights the front plate's + 48 (as n33v2_block.py).
#   python tools/blender/cars/n33v2_atlas.py [out.png]        (n33v2_block.py --export paints it too)
import math, os, sys
N = 2048
# ---- charts: (left, top, px a mm)
SIDE = (8, 8, 0.42)          # u = x, v = 1400 - z: the door handle, shut line accents, the corner duct's mesh
FRONT = (8, 560, 1.0)        # u = |y|, v = 790 - z: the grille's mesh, the intake's and the fog pocket's mesh, the upper ducts
LAMP = (800, 560, 1.4)       # u = the way along the lamp's face in plan (lamp_s), v = 790 - z: the head lamp
EMB = (1720, 560, 2.0)       # u = |y|, v = 740 - z: the grille's emblem
REAR = (8, 1100, 0.9)        # u = |y|, v = 1000 - z: the tail lamps, the strip, the boot lid's roundel
BLANK = (960, 960)           # a white place: every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)          # left, top, size: the wheel library's picture (wheels.paint()), as it is
SWATCHES = ['duct', 'mesh', 'fogpocket', 'fogwall', 'fog', 'grille', 'emblem', 'bowlwall', 'bowl', 'proj', 'hlcase', 'corner', 'tlwall', 'tlred', 'strip', 'silver', 'mirror', 'badge', 'marker', 'liner', 'tone', 'shade', 'hstop']
RGB = {'duct': (30, 31, 34), 'mesh': (34, 35, 38), 'fogpocket': (26, 27, 30), 'fogwall': (200, 170, 90), 'fog': (236, 178, 52), 'grille': (24, 25, 28), 'emblem': (200, 204, 210),
       'bowlwall': (190, 194, 200), 'bowl': (228, 231, 235), 'proj': (214, 218, 224), 'hlcase': (44, 46, 51), 'corner': (214, 214, 208), 'tlwall': (150, 24, 28), 'tlred': (176, 26, 30),
       'strip': (70, 34, 34), 'silver': (214, 216, 220), 'mirror': (120, 130, 142), 'badge': (196, 200, 206), 'marker': (230, 140, 36), 'liner': (112, 114, 118),
       'tone': (150, 153, 160), 'shade': (196, 198, 204), 'hstop': (196, 30, 34)}          # tone, shade: on paint faces (the paint times these): the wing stays' oval recess, the fuel lid's line; the plate recess's floor
CELL = 26; PITCH = 34
def cell_px(name): k = SWATCHES.index(name); return (735 + PITCH * (k % 4), 1110 + PITCH * (k // 4))          # beside REAR

# ---- the head lamp's path in plan (set by n33v2_block.py: its outline and its face's line X(y))
HL = {'out': None, 'X': None, 's': None}
HL_BOWLS = {'reflector': (445.0, 700.0, 68.0, 42.0, 66.0), 'projector': (592.0, 700.0, 42.0, 42.0, 84.0)}          # (y, z, half width, half height, the floor's depth behind the glass)
HL_SPLIT = 650.0          # the corner lamp's section begins here
HL_SMOKE = 368.0          # the smoked inner end ends here; the divider between the bowls y 522..548
def set_lamp(out, X):
    HL['out'] = out; HL['X'] = X; ys = [307 + k * 0.5 for k in range(0, 1040)]; s = [0.0]
    for a, b in zip(ys, ys[1:]): s.append(s[-1] + math.hypot(b - a, X(b) - X(a)))
    HL['s'] = (ys, s)
def lamp_s(y):
    """how far along the lamp's face in plan, mm from its inner end"""
    ys, s = HL['s']; y = min(max(y, ys[0]), ys[-1]); k = min(int((y - ys[0]) / 0.5), len(ys) - 2); return s[k] + (s[k + 1] - s[k]) * (y - ys[k]) / 0.5
def hl_din(y):
    X = HL['X']; e = 3.0; dx, dy = X(y + e) - X(y - e), 2 * e; l = math.hypot(dx, dy); return dy / l, -dx / l          # into the car (x, y)

def place(part, mat, swatch, n, c, co):
    """where a point `co` of a face (its part, material, swatch, normal n and middle c) lies on the picture, px from the top left"""
    x, y, z = co; ay = abs(y); P = lambda ch, a, b: (ch[0] + a * ch[2], ch[1] + b * ch[2])
    if mat == 'painted':
        if part.startswith('headlamp') and swatch in ('bowl', 'bowlwall', 'proj', 'hlcase', 'corner'): return P(LAMP, lamp_s(ay), 790 - z)
        if swatch == 'emblem': return P(EMB, ay, 740 - z)
        if part == 'grille' or (part == 'bumperF' and swatch in ('duct', 'fogpocket')): return P(FRONT, ay, 790 - z)
        if part == 'bumperF' and swatch == 'mesh': return P(SIDE, x, 1400 - z) if abs(n[1]) > 0.6 else P(FRONT, ay, 790 - z)
        if part.startswith('taillamp') and swatch in ('tlred', 'tlwall', 'strip'): return P(REAR, ay, 1000 - z)
        if swatch == 'badge' and part == 'boot': return P(REAR, ay, 1000 - z)
        return cell_px(swatch) if swatch in RGB else BLANK
    if mat == 'paint' and swatch in ('tone', 'shade'): return cell_px(swatch)
    if mat != 'paint' or part.startswith(('mirror', 'headlamp', 'wing', 'wheel', 'grille', 'taillamp')): return BLANK
    if part.startswith(('body', 'door', 'fender', 'skirt', 'bumper')) and abs(n[1]) > 0.55 and n[1] * c[1] > 0 and abs(c[1]) > 600: return P(SIDE, x, 1400 - z)
    return BLANK
def uv(part, mat, swatch, n, c, co):
    p = place(part, mat, swatch, n, c, co); return (p[0] / N, 1 - p[1] / N)

def _inset2(loop, w):
    n = len(loop); area = sum(loop[i][0] * loop[(i + 1) % n][1] - loop[(i + 1) % n][0] * loop[i][1] for i in range(n)); sg = 1.0 if area > 0 else -1.0; out = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        d1 = (p1[0] - p0[0], p1[1] - p0[1]); d2 = (p2[0] - p1[0], p2[1] - p1[1]); l1 = math.hypot(*d1) or 1; l2 = math.hypot(*d2) or 1
        n1 = (-d1[1] / l1 * sg, d1[0] / l1 * sg); n2 = (-d2[1] / l2 * sg, d2[0] / l2 * sg); m = (n1[0] + n2[0], n1[1] + n2[1]); ml = math.hypot(*m)
        k = min(1.0 / max(ml / 2, 0.45), 2.2) if ml > 1e-6 else 1.0; m = (m[0] / (ml or 1) * k, m[1] / (ml or 1) * k); out.append((p1[0] + m[0] * w, p1[1] + m[1] * w))
    return out

# ------------------------------------------------------------------------------------------------ the painting
def paint(out):
    from PIL import Image, ImageDraw, ImageFilter
    if HL['out'] is None: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import n33v2_block          # the lamp's path
    K = 2; W = N * K; im = Image.new('RGB', (W, W), (255, 255, 255))
    P = lambda ch, a, b: ((ch[0] + a * ch[2]) * K, (ch[1] + b * ch[2]) * K); S = lambda ch, mm: mm * ch[2] * K
    def poly(ch, pts, fill): ImageDraw.Draw(im).polygon([P(ch, a, b) for a, b in pts], fill=fill)
    def line(ch, pts, fill, w): ImageDraw.Draw(im).line([P(ch, a, b) for a, b in pts], fill=fill, width=max(1, round(S(ch, w))), joint='curve')
    def ell(ch, a, b, rx, ry, fill): c = P(ch, a, b); ImageDraw.Draw(im).ellipse([c[0] - S(ch, rx), c[1] - S(ch, ry), c[0] + S(ch, rx), c[1] + S(ch, ry)], fill=fill)
    def rrect(ch, a0, b0, a1, b1, r, fill=None, outline=None, width=0):
        A, B = P(ch, a0, b0), P(ch, a1, b1); ImageDraw.Draw(im).rounded_rectangle([min(A[0], B[0]), min(A[1], B[1]), max(A[0], B[0]), max(A[1], B[1])], radius=S(ch, r), fill=fill, outline=outline, width=max(0, round(S(ch, width))))
    def mask_of(ch, pts): m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).polygon([P(ch, a, b) for a, b in pts], fill=255); return m
    def soft(ch, pts, base, masses, blur):
        """one section: its crisp outline filled with base, soft masses ((a, b, rx, ry, colour)) inside it, blurred, kept inside the outline"""
        mk = mask_of(ch, pts); box = mk.getbbox(); pad = int(S(ch, blur) * 3) + 4
        box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, W), min(box[3] + pad, W)); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        for a, b, rx, ry, col in masses: q = P(ch, a, b); d.ellipse([q[0] - box[0] - S(ch, rx), q[1] - box[1] - S(ch, ry), q[0] - box[0] + S(ch, rx), q[1] - box[1] + S(ch, ry)], fill=col)
        lay = lay.filter(ImageFilter.GaussianBlur(S(ch, blur))); im.paste(lay, box[:2], mk.crop(box))
    def mesh(ch, pts, base, wire, pitch, w, hexa=False):
        """a diamond mesh inside an outline (lines at +-45 degrees; hexa: a flatter diamond, like the stock grille's honeycomb)"""
        mk = mask_of(ch, pts); box = mk.getbbox(); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        st = S(ch, pitch); L = box[2] - box[0] + box[3] - box[1]; ww = max(1, round(S(ch, w))); k = -L; f = 0.55 if hexa else 1.0
        while k < 2 * L: d.line([(k, 0), (k + L / f, L)], fill=wire, width=ww); d.line([(k, L), (k + L / f, 0)], fill=wire, width=ww); k += st
        im.paste(lay, box[:2], mk.crop(box))
    def shade_band(ch, pts, top, dark):
        """darken an outline's top `top` mm toward its edge (the depth's soft shadow under a lip), by up to `dark`"""
        mk = mask_of(ch, pts); box = mk.getbbox(); g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0); d = ImageDraw.Draw(g); h = max(1, int(S(ch, top)))
        for r in range(h): d.line([(0, r), (g.width, r)], fill=int(255 * dark * (1 - r / h) ** 1.6))
        region = im.crop(box); region = Image.composite(Image.new('RGB', g.size, (0, 0, 0)), region, g); im.paste(region, box[:2], mk.crop(box))
    F = lambda y, z: (y, 790 - z)
    # ---- the grille (FRONT): a dark honeycomb-like diamond mesh, wide enough to read at phone size, its top shaded under the bonnet's lip
    G = [F(-10, 752), F(300, 752), F(287, 720), F(274, 690), F(264, 673), F(250, 662), F(232, 658), F(-10, 658)]
    mesh(FRONT, G, (14, 15, 17), (88, 92, 98), 20, 4.5, hexa=True); shade_band(FRONT, G, 30, 0.7)
    # ---- the main intake, the fog pocket's inner half and the upper ducts (FRONT): the same mesh; the pocket's outer half black
    intake = [F(-10, 494), F(352, 494), F(360, 338), F(-10, 338)]; mesh(FRONT, intake, (16, 17, 19), (98, 102, 108), 24, 5.5); shade_band(FRONT, intake, 40, 0.6)
    pocket = [F(548, 466), F(728, 466), F(740, 352), F(548, 352)]; poly(FRONT, pocket, (16, 17, 19))
    inner = [F(548, 466), F(626, 466), F(626, 352), F(548, 352)]; mesh(FRONT, inner, (16, 17, 19), (98, 102, 108), 24, 5.5); shade_band(FRONT, pocket, 30, 0.6)
    duct = [F(200, 575), F(390, 575), F(390, 518), F(200, 518)]; poly(FRONT, duct, (22, 23, 26)); shade_band(FRONT, duct, 20, 0.7)
    for k in range(3): line(FRONT, [F(220, 528 + 12 * k), F(372, 528 + 12 * k)], (52, 54, 58), 3.0)          # the duct's inner vanes, as dark bars
    # ---- the emblem (EMB): a plain shield, no lettering: a silver rim, a dark upper field, a red lower field
    Eo = [(0, 725), (20, 725), (32, 718), (35, 700), (33, 672), (26, 658), (14, 653), (0, 652)]; Eo = Eo + [(-a, b) for a, b in reversed(Eo[1:-1])]
    Em = lambda pts: [(a, 740 - b) for a, b in pts]
    poly(EMB, Em(Eo), (206, 210, 216)); Ei = [(a, b) for a, b in _inset2([(a, b) for a, b in Eo], 4.5)]; poly(EMB, Em(Ei), (40, 42, 47))
    poly(EMB, Em([(a, min(b, 684)) for a, b in Ei]), (178, 30, 36)); line(EMB, Em([(-30, 684), (30, 684)]), (206, 210, 216), 2.5)
    # ---- the head lamp (LAMP, unrolled): the case dark smoke, a bright eyebrow under its top edge, the smoked inner end, the two
    # bowls by the recipe (walls dim at the rim to bright at the floor, the floors brighter than the paint's middle tone; the
    # reflector a plain bright floor with a soft lighter streak, the projector a darker lens boss with a small bright spot), the
    # corner lamp clear with a soft amber mass and a crisp divide. No rings, bulbs or prisms
    hout = HL['out']; Ls = lambda y, z: (lamp_s(y), 790 - z); OUT = [Ls(q[1], q[2]) for q in hout]
    # (photo_front_straight_white_stock: a smoked dark case, the bowls mid grey chrome with one bright streak each, the corner
    # a dim amber; nothing in it near white but the streaks)
    big = _inset2(OUT, -10.0); soft(LAMP, big, (30, 31, 35), [(*Ls(560, 650), 200, 22, (42, 44, 50))], 9)
    top = [(q[1], q[2]) for q in hout[2:8]]
    brow = [Ls(a, b - 4) for a, b in top] + [Ls(a, b - 12) for a, b in reversed(top)]; poly(LAMP, brow, (92, 96, 102)); line(LAMP, [Ls(a, b - 12) for a, b in top], (14, 15, 17), 2.0)
    poly(LAMP, [Ls(300, 780), Ls(HL_SMOKE, 780), Ls(HL_SMOKE, 600), Ls(300, 600)], (62, 58, 52))          # the smoked inner end (warm dark tint)
    poly(LAMP, [Ls(522, 780), Ls(548, 780), Ls(548, 600), Ls(522, 600)], (24, 25, 28))          # the divider between the bowls (under them: a deep bowl's floor reaches over its y)
    for kind, (yc, zc, ry, rz, deep) in HL_BOWLS.items():
        dx, dy = hl_din(yc); sq = kind == 'reflector'
        for k in range(16):          # the wall: the hole (30 back, full size) to the floor (deep, 0.58), dim to bright
            t = k / 15.0; off = 30 + (deep - 30) * t; sc = 1 - 0.42 * t; col = tuple(round(a + (b - a) * t ** 0.8) for a, b in zip((52, 55, 60), (150, 155, 162) if sq else (120, 125, 132)))
            cy = yc + dy * off; a0, b0 = Ls(cy, zc); rx = S(LAMP, ry * sc) / LAMP[2] / K + (2.5 if k == 0 else 0); rz_ = rz * sc + (2.5 if k == 0 else 0)
            if sq: rrect(LAMP, a0 - rx, b0 - rz_, a0 + rx, b0 + rz_, min(rx, rz_) * 0.55, col)
            else: ell(LAMP, a0, b0, rx, rz_, col)
        fy = yc + dy * deep; fa, fb = Ls(fy, zc); fr, fz = ry * 0.58, rz * 0.58
        floor = [(fa + (fr + 1.5) * math.cos(a), fb + (fz + 1.5) * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
        if sq:
            floor = [(fa - fr - 1.5, fb - fz - 1.5), (fa + fr + 1.5, fb - fz - 1.5), (fa + fr + 1.5, fb + fz + 1.5), (fa - fr - 1.5, fb + fz + 1.5)]
            soft(LAMP, floor, (176, 180, 186), [(fa + 10, fb + 8, 18, 8, (150, 154, 160)), (fa, fb, 7, 7, (70, 74, 80))], 3.5)
            line(LAMP, [(fa - fr * 0.8, fb - 3), (fa + fr * 0.8, fb - 3)], (238, 240, 242), 3.0)          # the bright streak across it
        else:
            soft(LAMP, floor, (150, 155, 162), [(fa, fb + 8, 20, 10, (128, 132, 140))], 4)
            boss = [(fa + 19 * math.cos(a), fb + 19 * math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]]
            soft(LAMP, boss, (52, 58, 68), [(fa - 6, fb - 7, 6, 5, (214, 220, 228)), (fa + 4, fb + 8, 14, 6, (38, 42, 50))], 2.0)
    corner = [Ls(HL_SPLIT - 4, 790), Ls(830, 790), Ls(830, 620), Ls(HL_SPLIT - 4, 620)]
    soft(LAMP, corner, (96, 90, 76), [(*Ls(700, 690), 28, 30, (196, 128, 48)), (*Ls(702, 694), 10, 14, (226, 168, 84)), (*Ls(780, 700), 40, 22, (110, 108, 102))], 7)
    line(LAMP, [Ls(HL_SPLIT, 790), Ls(HL_SPLIT, 620)], (50, 52, 56), 2.5)
    # ---- the tail lamps (REAR): each round cup red, its floor a lighter red middle fading to a darker rim (soft, no rings); the
    # smoked strip a dark red-brown, its outer part (from y 540) a warmer amber-brown, a crisp line between
    R = lambda y, z: (y, 1000 - z)
    for yc, zc in ((432.0, 817.0), (600.0, 817.0)):
        disc = [R(yc + 74 * math.cos(a), zc + 74 * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
        ell(REAR, *R(yc, zc), 76, 76, (30, 22, 24))          # the dark rim: the wall's outer part (radius 70 .. 64)
        disc = [R(yc + 64 * math.cos(a), zc + 64 * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
        soft(REAR, disc, (128, 14, 18), [(*R(yc, zc), 44, 44, (196, 34, 36)), (*R(yc - 6, zc + 8), 22, 18, (222, 62, 58))], 9)
    strip = [R(290, 745), R(750, 745), R(750, 690), R(290, 690)]; soft(REAR, strip, (66, 30, 30), [(*R(420, 720), 80, 10, (84, 40, 38))], 6)
    soft(REAR, [R(560, 745), R(750, 745), R(750, 690), R(560, 690)], (96, 52, 30), [(*R(650, 720), 50, 10, (120, 70, 36))], 6); line(REAR, [R(560, 745), R(560, 690)], (40, 20, 20), 1.6)
    for rr_, col in ((33, (34, 36, 40)), (29, (196, 200, 206)), (23, (232, 234, 238))): ell(REAR, *R(0, 812), rr_, rr_, col)          # the boot lid's roundel: a plain disc
    # ---- the sides (SIDE): the door handle (its dish and pull flap), the key, the corner duct's mesh, shut line accents
    Sd = lambda x, z: (x, 1400 - z)
    rrect(SIDE, 2610, 1400 - 870, 2805, 1400 - 800, 14, None, outline=(66, 68, 72), width=2.4)          # the dish round the pull
    rrect(SIDE, 2640, 1400 - 852, 2775, 1400 - 818, 8, (84, 86, 90)); line(SIDE, [Sd(2648, 850), Sd(2768, 850)], (206, 208, 212), 1.4)
    ell(SIDE, *Sd(2790, 835), 7, 7, (64, 66, 70)); ell(SIDE, *Sd(2790, 835), 4.5, 4.5, (168, 171, 176))
    mesh(SIDE, [Sd(420, 475), Sd(560, 475), Sd(560, 305), Sd(420, 305)], (13, 14, 16), (66, 69, 75), 24, 4.5)
    TONE = (150, 153, 160)
    door_f = [(1575, 336), (1540, 440), (1531, 520), (1531, 625), (1545, 780), (1585, 900), (1601, 936)]
    door_r = [(2715, 336), (2797, 440), (2835, 520), (2870, 625), (2893, 780), (2880, 900), (2860, 953)]
    for L_ in (door_f, door_r): line(SIDE, [Sd(a, b) for a, b in L_], TONE, 3.0)
    im = im.resize((N, N), Image.LANCZOS).convert('RGBA')
    dd = ImageDraw.Draw(im)
    for k in SWATCHES: x, y = cell_px(k); dd.rectangle([x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2], fill=RGB[k] + (255,))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

if __name__ == '__main__':
    print(paint(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'render', 'car', 'n33', 'pkg2', 'atlas.png')))
