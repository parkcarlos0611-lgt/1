# The BCNR33 v4 picture (docs/systems/147 §8): where each face lies on it (charts: one projection a view, chosen by the
# face's part, swatch and the way it faces; the rest flat swatch cells) and the painting. FR Legends' flat painting: flat
# colours, crisp section edges, soft masses only inside a lamp's sections (none at all in the FRL picture), no
# photograph's pixels, no icons, bulbs, prisms, brand marks or letters (the emblem a plain shield, the roundel a plain disc).
# 147 §8-3: every painted place is computed from the block's own numbers (the module is handed in: n33v4_block's G_OPEN,
# DUCT, INTAKE, FOG_OP, FOG_C, HL_BOWLS, HL_OUT, TL_LAMPS, the rows), so the picture follows the final shapes.
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up) at the real proportions.
#   python tools/blender/cars/n33v4_atlas.py [out.png]  |  --frl <atlas.png> [out]        (n33v4_block.py --export paints both)
import math, os, sys
N = 2048
# ---- charts: (left, top, px a mm) on the picture
SIDE = (8, 8, 0.42)          # u = x, v = 1400 - z: the door handle and lock, the bumper's corner duct
FRONT = (8, 604, 0.7)        # u = |y| + 20, v = 790 - z: the grille's mesh, the intake's mesh, the upper ducts, the fog pockets
LAMP = (640, 604, 1.2)       # u = |y| - 290, v = 790 - z: the head lamps' bowl floors
EMB = (1300, 604, 2.0)       # u = |y| + 40, v = 740 - z: the grille's plain shield
FOG = (1470, 604, 1.6)       # u = |y| - 600, v = 480 - z: the fog lamp's bowl
REAR = (8, 1030, 0.75)       # u = |y| + 20, v = 1000 - z: the tail lamps' cups and strip, the boot lid's roundel
BLANK = (940, 1300)          # a white place: the paint and every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)          # the wheel library's picture
SW = [('duct', (30, 31, 34)), ('mesh', (34, 35, 38)), ('fogpocket', (26, 27, 30)), ('fogwall', (200, 170, 90)), ('fog', (236, 178, 52)), ('grille', (24, 25, 28)),
      ('emblem', (200, 204, 210)), ('bowlwall', (176, 180, 186)), ('bowl', (226, 229, 233)), ('proj', (110, 116, 126)), ('hlcase', (58, 61, 68)), ('corner', (214, 212, 204)),
      ('amber', (214, 146, 64)), ('bezel', (24, 25, 28)), ('tlwall', (120, 18, 22)), ('tlred', (176, 26, 30)), ('strip', (70, 34, 34)), ('silver', (206, 208, 212)),
      ('mirror', (120, 130, 142)), ('badge', (196, 200, 206)), ('marker', (230, 140, 36)), ('tone', (150, 153, 160)), ('shade', (196, 198, 204)), ('alu', (150, 153, 158)),
      ('core', (34, 36, 40)), ('plastic', (44, 45, 48)), ('carpet', (36, 36, 38)), ('scuff', (52, 53, 56)), ('seal', (22, 22, 24)), ('tip', (196, 198, 202))]
SWATCHES = [n for n, _ in SW]; RGB = dict(SW)          # tone, shade: on paint faces (the paint times these)
CELL = 26; PITCH = 34
def cell_px(name): k = SWATCHES.index(name); return (640 + PITCH * (k % 10), 1060 + PITCH * (k // 10))
# painted things the block also uses (decal plates)
MARKER = (1422.0, 690.0, 24.0, 9.0)          # the amber side marker on the wing (x, z, half length, half height; side plate)
BOOT_ROUNDEL = (812.0, 32.0)                 # the boot lid's roundel: z of its middle, radius
HANDLE = (2620, 800, 2800, 866)              # the door's pull (x0, z0, x1, z1; side plate, part_door_handle_white)
SIDE_DUCT = (432, 315, 545, 465)             # the bumper's corner duct (x0, z0, x1, z1; side plate)
def _fuel():
    """the fuel lid (the car's right, photo_rear34_blue): a rounded square over the rear arch's front half"""
    out = []; c = (3460.0, 868.0); h = 66.0; r = 22.0
    for (cx, cz, a0) in ((c[0] + h - r, c[1] + h - r, 0), (c[0] - h + r, c[1] + h - r, 90), (c[0] - h + r, c[1] - h + r, 180), (c[0] + h - r, c[1] - h + r, 270)):
        for k in range(3): a = math.radians(a0 + 45 * k); out.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return out
FUEL_LID = _fuel()

def place(part, mat, swatch, n, c, co):
    """where a point `co` of a face (its part, material, swatch, normal n and middle c) lies on the picture, px from the top left"""
    x, y, z = co; ay = abs(y); P = lambda ch, a, b: (ch[0] + a * ch[2], ch[1] + b * ch[2])
    if mat == 'painted':
        if swatch == 'grille' or (part == 'bumperF' and swatch in ('mesh', 'duct', 'fogpocket')): return P(FRONT, ay + 20, 790 - z)
        if part == 'bumperF' and swatch in ('fog', 'fogwall'): return P(FOG, ay - 600, 480 - z)
        if part.startswith('headlamp') and swatch in ('bowl', 'proj'): return P(LAMP, ay - 290, 790 - z)
        if swatch == 'emblem': return P(EMB, ay + 40, 740 - z)
        if part.startswith('taillamp') and swatch in ('tlred', 'strip'): return P(REAR, ay + 20, 1000 - z)
        if swatch == 'badge' and part == 'boot': return P(REAR, ay + 20, 1000 - z)
        return cell_px(swatch) if swatch in RGB else BLANK
    if mat == 'paint' and swatch in ('tone', 'shade'): return cell_px(swatch)
    if mat != 'paint' or part.startswith(('mirror', 'headlamp', 'wing', 'wheel', 'grille', 'taillamp', 'exhaust')): return BLANK
    if part.startswith(('body', 'door', 'fender', 'skirt', 'bumper')) and abs(n[1]) > 0.55 and n[1] * c[1] > 0 and abs(c[1]) > 600: return P(SIDE, x, 1400 - z)
    return BLANK
def uv(part, mat, swatch, n, c, co):
    p = place(part, mat, swatch, n, c, co); return (p[0] / N, 1 - p[1] / N)

def _inset2(loop, w):
    """a closed (a, b) loop moved in by w (out for w < 0)"""
    n = len(loop); area = sum(loop[i][0] * loop[(i + 1) % n][1] - loop[(i + 1) % n][0] * loop[i][1] for i in range(n)); sg = 1.0 if area > 0 else -1.0; out = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        d1 = (p1[0] - p0[0], p1[1] - p0[1]); d2 = (p2[0] - p1[0], p2[1] - p1[1]); l1 = math.hypot(*d1) or 1; l2 = math.hypot(*d2) or 1
        n1 = (-d1[1] / l1 * sg, d1[0] / l1 * sg); n2 = (-d2[1] / l2 * sg, d2[0] / l2 * sg); m = (n1[0] + n2[0], n1[1] + n2[1]); ml = math.hypot(*m)
        k = min(1.0 / max(ml / 2, 0.45), 2.2) if ml > 1e-6 else 1.0; m = (m[0] / (ml or 1) * k, m[1] / (ml or 1) * k); out.append((p1[0] + m[0] * w, p1[1] + m[1] * w))
    return out

# ------------------------------------------------------------------------------------------------ the painting
def paint(out, M=None, frl=False):
    """the picture for the block module M's shapes. frl: the FRL picture (147 §8-2: the lamps' masses crisp flat shapes, no
    blur; no painted shut lines: the game draws those)"""
    if M is None:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import n33v4_block as M
    from PIL import Image, ImageDraw, ImageFilter
    K = 2; W = N * K; im = Image.new('RGB', (W, W), (255, 255, 255))
    P = lambda ch, a, b: ((ch[0] + a * ch[2]) * K, (ch[1] + b * ch[2]) * K); S = lambda ch, mm: mm * ch[2] * K
    def poly(ch, pts, fill): ImageDraw.Draw(im).polygon([P(ch, a, b) for a, b in pts], fill=fill)
    def line(ch, pts, fill, w): ImageDraw.Draw(im).line([P(ch, a, b) for a, b in pts], fill=fill, width=max(1, round(S(ch, w))), joint='curve')
    def ell(ch, a, b, rx, ry, fill): c = P(ch, a, b); ImageDraw.Draw(im).ellipse([c[0] - S(ch, rx), c[1] - S(ch, ry), c[0] + S(ch, rx), c[1] + S(ch, ry)], fill=fill)
    def rrect(ch, a0, b0, a1, b1, r, fill=None, outline=None, width=0):
        A, B = P(ch, a0, b0), P(ch, a1, b1); ImageDraw.Draw(im).rounded_rectangle([min(A[0], B[0]), min(A[1], B[1]), max(A[0], B[0]), max(A[1], B[1])], radius=S(ch, r), fill=fill, outline=outline, width=max(0, round(S(ch, width))))
    def mask_of(ch, pts): m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).polygon([P(ch, a, b) for a, b in pts], fill=255); return m
    def soft(ch, pts, base, masses, blur):
        """one section: its crisp outline filled with base, masses ((a, b, rx, ry, colour)) inside it, blurred (not in the FRL picture)"""
        blur = 0 if frl else blur
        mk = mask_of(ch, pts); box = mk.getbbox(); pad = int(S(ch, blur) * 3) + 4
        box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, W), min(box[3] + pad, W)); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        for a, b, rx, ry, col in masses: q = P(ch, a, b); d.ellipse([q[0] - box[0] - S(ch, rx), q[1] - box[1] - S(ch, ry), q[0] - box[0] + S(ch, rx), q[1] - box[1] + S(ch, ry)], fill=col)
        if blur > 0: lay = lay.filter(ImageFilter.GaussianBlur(S(ch, blur)))
        im.paste(lay, box[:2], mk.crop(box))
    def mesh(ch, pts, base, wire, pitch, w, flat=1.0):
        """a diamond mesh inside an outline (lines at +-45 degrees; flat < 1: a flatter diamond); wires ~5 mm at ~24 mm (147 §8-1)"""
        mk = mask_of(ch, pts); box = mk.getbbox(); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        st = S(ch, pitch); L = box[2] - box[0] + box[3] - box[1]; ww = max(1, round(S(ch, w))); k = -L
        while k < 2 * L: d.line([(k, 0), (k + L / flat, L)], fill=wire, width=ww); d.line([(k, L), (k + L / flat, 0)], fill=wire, width=ww); k += st
        im.paste(lay, box[:2], mk.crop(box))
    def shade_band(ch, pts, top, dark):
        """darken an outline's top `top` mm toward its edge (the depth's shadow under a lip), by up to `dark`"""
        mk = mask_of(ch, pts); box = mk.getbbox(); g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0); d = ImageDraw.Draw(g); h = max(1, int(S(ch, top)))
        for r in range(h): d.line([(0, r), (g.width, r)], fill=int(255 * dark * (1 - r / h) ** 1.6))
        region = im.crop(box); region = Image.composite(Image.new('RGB', g.size, (0, 0, 0)), region, g); im.paste(region, box[:2], mk.crop(box))
    F = lambda y, z: (y + 20, 790 - z)
    MESH_BASE, MESH_WIRE = (14, 15, 17), (90, 94, 100)
    # ---- the grille (FRONT, its floor: n33v4_block.grille, the opening G_OPEN sunk 42, pulled in 3 %): a flat dark honeycomb-like
    # mesh, its top shaded under the bonnet's lip; painted a little past the centre and the outline (no white seam)
    g = [F(-20.0, M.G_OPEN[0][1])] + [F(a * 0.97, b) for a, b in M.G_OPEN[1:-1]] + [F(-20.0, M.G_OPEN[-1][1])]
    g = _inset2(g, -8.0)
    mesh(FRONT, g, MESH_BASE, MESH_WIRE, 20, 4.5, flat=0.55); shade_band(FRONT, g, 26, 0.7)
    # ---- the intake (half outline round the centre), the ducts' floors, the fog pockets (the inner half mesh, the outer black)
    IN = [(a, b) for a, b in M.INTAKE if a > 0.5]; half = [(-20.0, IN[0][1])] + IN + [(-20.0, IN[-1][1])]
    intake = [F(a, b) for a, b in _inset2(half, -14.0)]; mesh(FRONT, intake, MESH_BASE, MESH_WIRE, 24, 5.5); shade_band(FRONT, intake, 36, 0.6)
    duct = [F(a, b) for a, b in _inset2(M.DUCT, -12.0)]; poly(FRONT, duct, (22, 23, 26)); shade_band(FRONT, duct, 18, 0.7)
    for k in range(3): line(FRONT, [F(214, 520 + 16 * k), F(372, 520 + 16 * k)], (52, 54, 58), 4.0)          # the duct's vanes as dark bars
    fo = [F(a, b) for a, b in _inset2(M.FOG_OP, -14.0)]; poly(FRONT, fo, (16, 17, 19))
    fi = [F(a, b) for a, b in _inset2([(540.0, 470.0), (620.0, 470.0), (620.0, 350.0), (540.0, 350.0)], 0.0)]; mesh(FRONT, fi, MESH_BASE, MESH_WIRE, 24, 5.5); shade_band(FRONT, fo, 26, 0.6)
    # ---- the emblem (EMB): a plain shield, no lettering: a silver rim, a dark upper field, a red lower field
    Eo = [(0, 725), (20, 725), (32, 718), (35, 700), (33, 672), (26, 658), (14, 653), (0, 652)]; Eo = Eo + [(-a, b) for a, b in reversed(Eo[1:-1])]
    Em = lambda pts: [(a + 40, 740 - b) for a, b in pts]
    poly(EMB, Em(Eo), (206, 210, 216)); Ei = _inset2(Eo, 4.5); poly(EMB, Em(Ei), (40, 42, 47))
    poly(EMB, Em([(a, min(b, 684)) for a, b in Ei]), (178, 30, 36)); line(EMB, Em([(-30, 684), (30, 684)]), (206, 210, 216), 2.5)
    # ---- the fog lamp's bowl (FOG; n33v4_block.front_bumper: its centre on the pocket's floor, the bowl r 36 -> 22, 14 deep)
    d = (1.0, -0.45); l = math.hypot(*d); d = (d[0] / l, d[1] / l); Fo = lambda y, z: (y - 600, 480 - z)
    fy, fz = M.FOG_C[0] + d[1] * 34, M.FOG_C[1]
    for k in range(10):
        t = k / 9.0; yy = fy + d[1] * 14 * t; r = (38 - 16 * t) * d[0]; rz = 38 - 16 * t; col = tuple(round(a + (b - a) * t) for a, b in zip((190, 150, 60), (246, 196, 80)))
        ell(FOG, *Fo(yy, fz), r + 3, rz + 3, col)
    ell(FOG, *Fo(fy + d[1] * 14, fz + 6), 8, 10, (252, 224, 140))
    # ---- the head lamps' bowl floors (LAMP; n33v4_block.head_lamp: centre hp(y, z) + d * deep, 0.62 of the bowl's size)
    Lp = lambda y, z: (y - 290, 790 - z)
    for bi, (yb, zb, ry, rz, deep, sq) in enumerate(M.HL_BOWLS):
        dv = M.hl_din(yb); cy = yb + dv.y * deep; fr = ry * 0.62 * abs(dv.x) + 3; fz = rz * 0.62 + 3
        if bi == 0:
            sqr = [Lp(cy - fr, zb + fz), Lp(cy + fr, zb + fz), Lp(cy + fr, zb - fz), Lp(cy - fr, zb - fz)]
            soft(LAMP, sqr, (226, 229, 233), [(*Lp(cy - 6, zb + 10), 18, 10, (244, 246, 248)), (*Lp(cy + 8, zb - 12), 22, 8, (200, 204, 210)), (*Lp(cy, zb), 6, 6, (150, 154, 160))], 3)
            line(LAMP, [Lp(cy - fr * 0.8, zb + 4), Lp(cy + fr * 0.8, zb + 4)], (248, 249, 251), 3.0)          # the bright streak across it
        else:
            ring = [Lp(cy + fr * math.cos(a), zb + fz * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
            soft(LAMP, ring, (110, 116, 126), [(*Lp(cy, zb), 17, 17, (62, 68, 80)), (*Lp(cy - 6, zb + 7), 5, 4, (232, 236, 242)), (*Lp(cy + 6, zb - 10), 12, 5, (88, 94, 106))], 2.5)
    # ---- the tail lamps (REAR; n33v4_block.tail_lamp: each cup's floor r 0.70 x 70 at the lamp's centre): red, a lighter
    # middle, a pale ring of the inner lens; the smoked strip under them, warmer toward the corner
    R = lambda y, z: (y + 20, 1000 - z)
    for yc, zc in M.TL_LAMPS:
        disc = [R(yc + 52 * math.cos(a), zc + 52 * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
        soft(REAR, disc, (150, 18, 22), [(*R(yc, zc), 34, 34, (196, 34, 36)), (*R(yc, zc), 14, 14, (226, 70, 64)), (*R(yc - 8, zc + 12), 10, 8, (236, 110, 100))], 6)
    strip = [R(290, 745), R(750, 745), R(750, 690), R(290, 690)]; soft(REAR, strip, (64, 30, 30), [(*R(420, 720), 80, 10, (84, 40, 38))], 6)
    soft(REAR, [R(600, 745), R(750, 745), R(750, 690), R(600, 690)], (110, 62, 34), [(*R(680, 720), 50, 10, (136, 82, 40))], 6); line(REAR, [R(600, 745), R(600, 690)], (40, 20, 20), 2.0)
    zb, rb = BOOT_ROUNDEL
    for rr_, col in ((rb + 2, (34, 36, 40)), (rb - 4, (196, 200, 206)), (rb - 9, (232, 234, 238))): ell(REAR, *R(0, zb), rr_, rr_, col)
    # ---- the sides (SIDE): the door handle (its dish and pull), the lock, the bumper's corner duct mesh
    Sd = lambda x, z: (x, 1400 - z); x0, z0, x1, z1 = HANDLE
    rrect(SIDE, x0, 1400 - z1, x1, 1400 - z0, 14, None, outline=(66, 68, 72), width=2.6)
    rrect(SIDE, x0 + 24, 1400 - (z1 - 16), x1 - 32, 1400 - (z0 + 16), 8, (84, 86, 90)); line(SIDE, [Sd(x0 + 30, z1 - 18), Sd(x1 - 38, z1 - 18)], (206, 208, 212), 1.6)
    ell(SIDE, *Sd(x1 - 14, (z0 + z1) / 2), 8, 8, (64, 66, 70)); ell(SIDE, *Sd(x1 - 14, (z0 + z1) / 2), 5, 5, (168, 171, 176))
    a0, b0, a1, b1 = SIDE_DUCT; dq = [Sd(a0, b1), Sd(a1, b1), Sd(a1, b0), Sd(a0, b0)]; mesh(SIDE, dq, (13, 14, 16), (66, 69, 75), 24, 4.5); shade_band(SIDE, dq, 30, 0.6)
    if not frl:          # the old look's quiet shut-line tones (the FRL look draws the seams as lines: 147 §9)
        TONE = (150, 153, 160)
        for c in ('sf', 'dr'): line(SIDE, [Sd(*M.colpt(c, r)[::2]) for r in range(5, 12)], TONE, 3.0)
    im = im.resize((N, N), Image.LANCZOS).convert('RGBA')
    dd = ImageDraw.Draw(im)
    for k in SWATCHES: x, y = cell_px(k); dd.rectangle([x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2], fill=RGB[k] + (255,))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

# the interior kit's flat swatches in the FRL picture (its RECT, n33v4_interior.RECT): the near-black trim lifted to a
# charcoal so the cabin's tones read (as the E46's, docs/systems/143 §8)
KIT_RECT = (8, 1576, 464)
KIT_LIFT = [((22, 22, 24), (44, 45, 49)), ((46, 47, 50), (70, 72, 77)), ((86, 88, 92), (104, 106, 111))]
def paint_frl(src, out, M=None):
    """the FRL picture from the finished one at `src` (its interior kit already pasted): the body's charts painted again with
    frl=True, the kit's region kept from `src` with its swatches lifted"""
    from PIL import Image
    tmp = out + '.tmp.png'; paint(tmp, M, frl=True)
    im = Image.open(tmp).convert('RGBA'); os.remove(tmp); base = Image.open(src).convert('RGBA')
    l, t, s = KIT_RECT; kit = base.crop((l, t, l + s, t + s)); px = kit.load()
    for y in range(s):
        for x in range(s):
            r, g, b, a = px[x, y]
            for (fr, to) in KIT_LIFT:
                if abs(r - fr[0]) <= 3 and abs(g - fr[1]) <= 3 and abs(b - fr[2]) <= 3: px[x, y] = to + (a,); break
    im.paste(kit, (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--frl': print(paint_frl(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'atlas_frl.png'))
    else: print(paint(sys.argv[1] if len(sys.argv) > 1 else 'atlas.png'))
