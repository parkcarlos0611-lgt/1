# The E46 v3 picture, stage 4 (docs/systems/147 §8; the user approved the block 2026-11-30): where each face lies on it
# (charts: one projection a view, chosen by the face's part, swatch and the way it faces; the rest flat swatch cells) and
# the painting itself. FR Legends' flat painting: flat colours, crisp section edges, soft masses only inside a lamp's
# sections, no photograph's pixels, no icons, bulbs, prisms, brand marks or letters (the roundels are plain discs).
# 147 §8-3: every painted place is computed from the block's own numbers (the module is handed in: e46v3_block's
# KIDNEY, INTAKE, SIDE_OP, HL_BOWLS, TL_BODY, TL_LID, the rows and columns), so the picture follows the final shapes.
# All numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up), at the real proportions (the export
# stylizes positions only; the picture follows the faces).
#   python tools/blender/cars/e46v3_atlas.py [out.png]        (e46v3_block.py --export paints it too)
import math, os, sys
N = 2048
# ---- charts: (left, top, px a mm) on the picture
SIDE = (8, 8, 0.42)          # u = x, v = 1400 - z: the paint's sides (door handle and lock, gill, side strip, belt seal, shut line tones)
FRONT = (8, 552, 0.95)       # u = |y| + 20, v = 790 - z: the kidneys' slats, the intake's and the side openings' mesh
LAMP = (860, 552, 1.55)      # u = |y| - 290, v = 720 - z: the head lamps' bowl floors
NOSE = (1670, 552, 1.6)      # u = |y| + 45, v = x - 100: the bonnet's roundel (a plain disc)
FOG = (1240, 830, 1.6)       # u = |y| - 560, v = 400 - z: the fog lamp's bowl
REAR = (8, 1180, 0.95)       # u = |y| + 20, v = 1090 - z: the tail lamps, the boot lid's roundel
BLANK = (950, 1500)          # a white place: the paint and every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)          # left, top, size: the wheel library's picture (wheels.paint()), as it is
# flat swatches: (name, rgb). The lamps after the recipe (147 §8-2) in big flat tones: a black bezel, a smoked case, light
# bowl walls, the reflector's floor brighter than the paint's middle tone, the projector a darker lens blob (not a black
# hole), the corner lamp clear round a soft amber blob; the openings dark
SW = [('mesh', (30, 31, 34)), ('duct', (40, 41, 44)), ('bowlwall', (168, 172, 178)), ('bowl', (234, 236, 240)), ('corner', (228, 226, 218)),
      ('red', (168, 22, 26)), ('clear', (214, 214, 218)), ('slats', (24, 24, 26)), ('amber', (226, 152, 66)), ('silver', (206, 208, 212)),
      ('hlcase', (64, 67, 74)), ('mirror', (120, 130, 142)), ('liner', (118, 120, 124)), ('alu', (150, 153, 158)), ('core', (34, 36, 40)),
      ('plastic', (44, 45, 48)), ('carpet', (36, 36, 38)), ('scuff', (52, 53, 56)), ('seal', (22, 22, 24)), ('tip', (196, 198, 202)), ('fog', (200, 204, 210)),
      ('bezel', (26, 27, 30)), ('proj', (122, 130, 142)), ('badge', (196, 200, 206)), ('gill', (40, 42, 46)), ('strip', (196, 200, 206))]
SWATCHES = [n for n, _ in SW]; RGB = dict(SW)
CELL = 26; PITCH = 34
def cell_px(name): k = SWATCHES.index(name); return (540 + PITCH * (k % 12), 1600 + PITCH * (k // 12))          # between the interior kit's square and the wheels'

def place(part, mat, swatch, n, c, co):
    """where a point `co` of a face (its part, material, swatch, normal n and middle c) lies on the picture, px from the top left"""
    x, y, z = co; ay = abs(y); P = lambda ch, a, b: (ch[0] + a * ch[2], ch[1] + b * ch[2])
    if mat == 'painted':
        if swatch == 'slats': return P(FRONT, ay + 20, 790 - z)
        if part == 'bumperF' and swatch in ('mesh', 'duct'): return P(FRONT, ay + 20, 790 - z)
        if part == 'bumperF' and swatch in ('bowl', 'bowlwall'): return P(FOG, ay - 560, 400 - z)
        if part.startswith('headlamp') and swatch in ('bowl', 'proj'): return P(LAMP, ay - 290, 720 - z)
        if part.startswith('taillamp') and swatch in ('red', 'clear'): return P(REAR, ay + 20, 1090 - z)
        if swatch == 'badge': return P(NOSE, ay + 45, x - 100) if part == 'bonnet' else P(REAR, ay + 20, 1090 - z)
        if swatch in ('gill', 'strip'): return P(SIDE, x, 1400 - z)
        return cell_px(swatch) if swatch in RGB else BLANK
    if mat != 'paint' or part.startswith(('mirror', 'headlamp', 'wing', 'wheel', 'grille', 'taillamp', 'exhaust')): return BLANK
    if part.startswith(('body', 'door', 'fender', 'skirt', 'bumper')) and abs(n[1]) > 0.55 and n[1] * c[1] > 0 and abs(c[1]) > 600: return P(SIDE, x, 1400 - z)
    return BLANK
def uv(part, mat, swatch, n, c, co):
    """block.export's uv hook"""
    p = place(part, mat, swatch, n, c, co); return (p[0] / N, 1 - p[1] / N)

def _inset2(loop, w):
    """a closed (a, b) loop moved in by w (out for w < 0)"""
    n = len(loop); area = sum(loop[i][0] * loop[(i + 1) % n][1] - loop[(i + 1) % n][0] * loop[i][1] for i in range(n)); sg = 1.0 if area > 0 else -1.0; out = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        d1 = (p1[0] - p0[0], p1[1] - p0[1]); d2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1 = math.hypot(*d1) or 1; l2 = math.hypot(*d2) or 1; n1 = (-d1[1] / l1 * sg, d1[0] / l1 * sg); n2 = (-d2[1] / l2 * sg, d2[0] / l2 * sg)
        m = (n1[0] + n2[0], n1[1] + n2[1]); ml = math.hypot(*m)
        k = min(1.0 / max(ml / 2, 0.45), 2.2) if ml > 1e-6 else 1.0; m = (m[0] / (ml or 1) * k, m[1] / (ml or 1) * k)
        out.append((p1[0] + m[0] * w, p1[1] + m[1] * w))
    return out

# the side's painted things (SIDE chart; e46v3_block makes the gill's and the strip's plates from the same numbers)
GILL = [(1150, 734), (1260, 736), (1372, 738), (1386, 724), (1378, 694), (1260, 691), (1150, 688), (1134, 698), (1130, 712), (1134, 726)]          # the M gill behind the front wheel (side photo)
STRIP = [(1222, 533), (1280, 533), (1338, 533), (1338, 521), (1280, 521), (1222, 521)]                                                       # the side strip under it
HANDLE = (2500, 812, 2668, 846)          # the door's pull handle (x0, z0, x1, z1; side photo), the lock at its rear end
NOSE_ROUNDEL = (190.0, 41.0)             # the bonnet's roundel: x of its middle on the centre line, radius
BOOT_ROUNDEL = (935.0, 36.0)             # the boot lid's: z of its middle, radius

# ------------------------------------------------------------------------------------------------ the painting
def paint(out, M=None, frl=False):
    """the picture for the block module M's shapes (e46v3_block; imported here when not given). frl: the look trial's
    picture (docs/systems/143 §8): the lamps' masses crisp flat shapes (no blur), the side's shut lines a darker line wide
    enough to hold one pixel at phone size (the trial car draws no panel ribbons; its picture carries the lines)"""
    if M is None:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import e46v3_block as M
    from PIL import Image, ImageDraw, ImageFilter
    K = 2; W = N * K; im = Image.new('RGB', (W, W), (255, 255, 255))
    P = lambda ch, a, b: ((ch[0] + a * ch[2]) * K, (ch[1] + b * ch[2]) * K)
    S = lambda ch, mm: mm * ch[2] * K
    def poly(ch, pts, fill, target=None): ImageDraw.Draw(target or im).polygon([P(ch, a, b) for a, b in pts], fill=fill)
    def line(ch, pts, fill, w, target=None): ImageDraw.Draw(target or im).line([P(ch, a, b) for a, b in pts], fill=fill, width=max(1, round(S(ch, w))), joint='curve')
    def ell(ch, a, b, rx, ry, fill, target=None):
        c = P(ch, a, b); ImageDraw.Draw(target or im).ellipse([c[0] - S(ch, rx), c[1] - S(ch, ry), c[0] + S(ch, rx), c[1] + S(ch, ry)], fill=fill)
    def rrect(ch, a0, b0, a1, b1, r, fill, outline=None, width=0):
        A, B = P(ch, a0, b0), P(ch, a1, b1); ImageDraw.Draw(im).rounded_rectangle([min(A[0], B[0]), min(A[1], B[1]), max(A[0], B[0]), max(A[1], B[1])], radius=S(ch, r), fill=fill,
                                                                                outline=outline, width=max(0, round(S(ch, width))))
    def mask_of(ch, pts):
        m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).polygon([P(ch, a, b) for a, b in pts], fill=255); return m
    def soft(ch, pts, base, masses, blur):
        """one section: its crisp outline filled with base, soft masses ((a, b, rx, ry, colour)) inside it, blurred, kept inside the outline"""
        blur = 0 if frl else blur          # the trial: flat painted shapes, edges as crisp as the supersampling makes them
        mk = mask_of(ch, pts); box = mk.getbbox(); pad = int(S(ch, blur) * 3) + 4
        box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, W), min(box[3] + pad, W))
        lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        for a, b, rx, ry, col in masses:
            q = P(ch, a, b); d.ellipse([q[0] - box[0] - S(ch, rx), q[1] - box[1] - S(ch, ry), q[0] - box[0] + S(ch, rx), q[1] - box[1] + S(ch, ry)], fill=col)
        if blur > 0: lay = lay.filter(ImageFilter.GaussianBlur(S(ch, blur)))
        im.paste(lay, box[:2], mk.crop(box))
    def mesh(ch, pts, base, wire, pitch, w):
        """a diamond mesh inside an outline (lines at +-45 degrees on the chart): wires ~5 mm at ~24 mm, light enough to read as mesh at phone size (147 §8-1)"""
        mk = mask_of(ch, pts); box = mk.getbbox(); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        st = S(ch, pitch); L = box[2] - box[0] + box[3] - box[1]; ww = max(1, round(S(ch, w))); k = -L
        while k < L:
            d.line([(k, 0), (k + L, L)], fill=wire, width=ww); d.line([(k, L), (k + L, 0)], fill=wire, width=ww); k += st
        im.paste(lay, box[:2], mk.crop(box))
    def shade_band(ch, pts, top, dark):
        """darken an outline's top `top` mm toward its edge (the depth's soft shadow under a lip), by up to `dark`"""
        mk = mask_of(ch, pts); box = mk.getbbox(); g = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0); d = ImageDraw.Draw(g); h = max(1, int(S(ch, top)))
        for r in range(h): d.line([(0, r), (g.width, r)], fill=int(255 * dark * (1 - r / h) ** 1.6))
        blackl = Image.new('RGB', g.size, (0, 0, 0)); region = im.crop(box); region = Image.composite(blackl, region, g); im.paste(region, box[:2], mk.crop(box))
    TONE, TW = ((88, 90, 96), 5.5) if frl else ((150, 153, 160), 3.2)          # the trial: a dark line ~one phone pixel wide (5.5 mm; it mips to a steady grey, not a shimmer). a shut line or a groove the geometry's gap does not carry at phone size: a quiet darker tone on the paint (times the car's colour)
    SEAL = (38, 39, 42)             # rubber

    # ---- the kidneys (FRONT): the opening's floor black, eleven vertical slats painted silver-grey with a lit and a shaded side,
    # the top under the surround's lip shaded (depth); the surround itself is the flat silver swatch. The floor is the
    # grille's own (e46v3_block.grille: the outline moved in 18 mm, pulled in 4 % across, moved in 2 mm more)
    F = lambda y, z: (y + 20, 790 - z)
    KO = [(q[1], q[2]) for q in M.KIDNEY]; KI = _inset2(KO, 17.0); ys = [a for a, b in KI]; yc = (min(ys) + max(ys)) / 2; KI = [(yc + (a - yc) * 0.96, b) for a, b in KI]
    kf = [F(a, b) for a, b in _inset2(KI, -3.0)]; poly(FRONT, kf, (12, 12, 14))
    ys = [a for a, b in KI]; y0, y1 = min(ys) + 6, max(ys) - 6; nb = 11; pitch = (y1 - y0) / (nb - 1)
    lay = Image.new('RGB', (W, W), (12, 12, 14)); d = ImageDraw.Draw(lay)
    for k in range(nb):
        yk = y0 + pitch * k
        rr = lambda a0, a1, col: d.rectangle([P(FRONT, a0 + 20, 790 - 760)[0], P(FRONT, a0 + 20, 790 - 760)[1], P(FRONT, a1 + 20, 790 - 520)[0], P(FRONT, a1 + 20, 790 - 520)[1]], fill=col)
        rr(yk - 5.0, yk + 5.0, (150, 154, 160)); rr(yk - 5.0, yk - 2.5, (196, 200, 206)); rr(yk + 2.5, yk + 5.0, (82, 85, 90))
    im.paste(lay, (0, 0), mask_of(FRONT, kf)); shade_band(FRONT, kf, 34, 0.75)
    # ---- the centre intake and the side openings' duct (u = |y| + 20: both halves on one picture, painted a little past the
    # centre so the seam samples mesh): a dark diamond mesh, shaded at the top
    IN = [(a, b) for a, b in M.INTAKE if a > 0.5]; half = [(-20.0, IN[0][1])] + IN + [(-20.0, IN[-1][1])]
    intake = [F(a, b) for a, b in _inset2(half, -14.0)]
    mesh(FRONT, intake, (13, 14, 16), (66, 69, 75), 24, 5.0); shade_band(FRONT, intake, 40, 0.6)
    duct = [F(a, b) for a, b in _inset2([(a - 16, b) for a, b in M.SIDE_OP], -14.0)]
    mesh(FRONT, duct, (13, 14, 16), (66, 69, 75), 24, 5.0); shade_band(FRONT, duct, 40, 0.6)
    # ---- the fog lamp (FOG; e46v3_block.front_bumper: centre y 628 z 349, its axis (1, -0.6) into the car, the bowl from the
    # rim 4 mm back to the floor 26 mm back): the wall from a dim rim to a bright floor, the floor pale with a soft lighter
    # streak and a small grey centre
    FC = (170.0, 628.0, 349.0); dx, dy = 1.0, -0.6; l = math.hypot(dx, dy); dx, dy = dx / l, dy / l; uy = dx
    Fo = lambda y, z: (y - 560, 400 - z)
    at = lambda off: FC[1] + dy * off
    for k in range(12):
        t = k / 11.0; off = 4 + 22 * t; rx = (48 - 18 * t) * uy; rz = 38 - 14 * t; col = tuple(round(a + (b - a) * t) for a, b in zip((118, 122, 128), (214, 217, 222)))
        ell(FOG, *Fo(at(off), FC[2]), rx + 3, rz + 3, col)
    soft(FOG, [Fo(at(26) + 30 * uy * math.cos(a), FC[2] + 24 * math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]], (226, 229, 233),
         [(*Fo(at(26) - 6, FC[2] + 6), 10, 16, (244, 246, 248)), (*Fo(at(26), FC[2] - 2), 6, 6, (170, 174, 180))], 3)
    # ---- the head lamps' bowl floors (LAMP; the rest of the lamp stays in its clean flat tones): the reflector's floor bright
    # with a soft lighter upper mass and a small grey cap; the projector's floor a darker lens blob with a small white glint
    # and a darker lower mass (147 §8-2). Floors: e46v3_block.head_lamp (radius 0.66 of the bowl's, HL_PLATE .. deep back)
    Lp = lambda y, z: (y - 290, 720 - z)
    for bi, (yb, zb, r, deep) in enumerate(M.HL_BOWLS):
        d_ = M.hl_din(yb); fy = yb + d_.y * (deep - M.HL_PLATE); fr = r * 0.66 + 3
        ring = [Lp(fy + fr * abs(d_.x) * math.cos(a), zb + fr * math.sin(a)) for a in [2 * math.pi * k / 48 for k in range(48)]]
        if bi == 0: soft(LAMP, ring, (234, 236, 240), [(*Lp(fy - 8, zb + 12), 14, 14, (248, 249, 251)), (*Lp(fy + 10, zb - 14), 18, 9, (214, 218, 224)), (*Lp(fy, zb), 6, 6, (150, 154, 160))], 3)
        else: soft(LAMP, ring, (122, 130, 142), [(*Lp(fy + 4, zb - 14), 22, 10, (96, 104, 116)), (*Lp(fy - 9, zb + 10), 6, 5, (236, 240, 246))], 2.5)
    # ---- the roundels: plain discs, no mark (NOSE: the bonnet; REAR: the boot lid)
    R = lambda y, z: (y + 20, 1090 - z)
    for (ch, at_), rad in (((NOSE, (45, NOSE_ROUNDEL[0] - 100)), NOSE_ROUNDEL[1]), ((REAR, R(0, BOOT_ROUNDEL[0])), BOOT_ROUNDEL[1])):          # a dark ring (7 mm), a silver ring, a pale plain middle: inside the plate's own edge
        for rr_, col in ((rad + 4, (30, 31, 34)), (rad - 7, (196, 200, 206)), (rad - 11, (226, 229, 234))): ell(ch, *at_, rr_, rr_, col)
    # ---- the tail lamps (REAR; e46v3_block's TL_BODY, TL_LID and their bands): flat sections by the rear photograph. The
    # quarter's lamp: clear above z 815 (a pale tone, a faint warm mass), red below (a soft lighter middle, darker toward
    # the case); the lid's: red with the clear reverse strip at z 768..807. Crisp edges only where the sections meet
    def lamp_mask(O, z0, z1, grow=2.0): return [R(a, min(max(b, z0), z1)) for a, b in _inset2(O, -grow)]          # the band plates sit 6 mm inside the outline: a 2 mm margin keeps the two lamps apart at the boot's shut line
    soft(REAR, lamp_mask(M.TL_BODY, 600, 815), (166, 22, 26), [(*R(610, 760), 110, 40, (194, 40, 40)), (*R(620, 704), 160, 14, (132, 14, 18)), (*R(730, 760), 30, 60, (140, 16, 20))], 10)
    soft(REAR, lamp_mask(M.TL_BODY, 815, 960), (218, 218, 222), [(*R(600, 860), 70, 22, (232, 226, 216)), (*R(610, 820), 140, 6, (196, 198, 204))], 6)
    soft(REAR, lamp_mask(M.TL_LID, 600, 768), (166, 22, 26), [(*R(440, 735), 70, 28, (194, 40, 40)), (*R(430, 706), 100, 8, (132, 14, 18))], 9)
    soft(REAR, lamp_mask(M.TL_LID, 768, 807), (214, 214, 218), [(*R(436, 790), 50, 10, (232, 232, 236)), (*R(436, 771), 60, 4, (192, 194, 200))], 3)
    soft(REAR, lamp_mask(M.TL_LID, 807, 960), (166, 22, 26), [(*R(430, 818), 60, 8, (186, 34, 34))], 5)
    # ---- the sides (SIDE): door handle and lock, the gill and the side strip (their plates: e46v3_block.decals), the belt's
    # rubber seal, the shut lines' and the rear bumper seam's quiet tone
    Sd = lambda x, z: (x, 1400 - z)
    x0, z0, x1, z1 = HANDLE
    rrect(SIDE, x0, 1400 - z1, x1, 1400 - z0, 11, None, outline=(60, 62, 66), width=2.6)          # the pull handle: body colour, its outline
    rrect(SIDE, x0 + 6, 1400 - (z0 + 1), x1 - 6, 1400 - (z0 - 7), 4, (52, 54, 58))                  # the dark pocket under it
    line(SIDE, [Sd(x0 + 12, z1 - 6), Sd(x1 - 18, z1 - 6)], (206, 208, 212), 1.6)                    # the lit top of the grip
    ell(SIDE, *Sd(x1 - 16, (z0 + z1) / 2), 8, 8, (64, 66, 70)); ell(SIDE, *Sd(x1 - 16, (z0 + z1) / 2), 5.5, 5.5, (168, 171, 176)); line(SIDE, [Sd(x1 - 16, (z0 + z1) / 2 + 4), Sd(x1 - 16, (z0 + z1) / 2 - 4)], (44, 45, 48), 1.4)          # the lock
    poly(SIDE, [Sd(x, z) for x, z in GILL], (200, 204, 210))                                         # the gill: its bright surround
    gi = _inset2(GILL, 6.0); poly(SIDE, [Sd(x, z) for x, z in gi], (24, 25, 28))
    for zz in (703.5, 712, 720.5): line(SIDE, [Sd(1146, zz), Sd(1370, zz + 2)], (176, 180, 186), 3.0)
    poly(SIDE, [Sd(x, z) for x, z in STRIP], (196, 200, 206)); line(SIDE, [Sd(x, z) for x, z in STRIP + STRIP[:1]], (70, 72, 76), 1.4)
    line(SIDE, [Sd(x, M.pt(6, x)[2] - 3.5) for x in range(1515, 2830, 20)], SEAL, 7)                 # the belt's seal under the door glass
    line(SIDE, [Sd(x, M.pt(6, x)[2] - 3.5) for x in range(2850, 3390, 20)], SEAL, 7)
    if not frl:     # the trial: the doors' and bumpers' seams are drawn lines, one steady pixel (render/car/edges.ts seamLines,
                    # docs/systems/147 선 규칙); a painted line under a pixel wide flickered as the car turned, and both together doubled
        for c in ('sb', 'dg'): line(SIDE, [Sd(*M.colpt(c, r)[::2]) for r in range(6, 14)], TONE, TW)   # the door's shut lines
        line(SIDE, [Sd(q[0], q[2]) for q in M.G_line(13, 'sb', 'dg')], TONE, TW)
        line(SIDE, [Sd(x, M.pt(8, x)[2]) for x in range(3718, 4290, 20)], TONE, TW)                       # the rear bumper's side seam
    im = im.resize((N, N), Image.LANCZOS).convert('RGBA')          # RGBA: the wheel windows' alpha 0, the rest 255
    dd = ImageDraw.Draw(im)
    for k in SWATCHES: x, y = cell_px(k); dd.rectangle([x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2], fill=RGB[k] + (255,))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

# the interior kit's flat swatches in the trial picture (its RECT, e46_interior.RECT): the near-black trim lifted to a
# charcoal so the cabin's tones read (the steering wheel's rim, spokes and pad, the dash top against its face), the
# second tone a step lighter (the cockpit review, docs/systems/143 §8)
KIT_RECT = (8, 1576, 464)
KIT_LIFT = [((22, 22, 24), (44, 45, 49)), ((46, 47, 50), (70, 72, 77)), ((86, 88, 92), (104, 106, 111))]
def paint_frl(src, out, M=None):
    """the trial's picture from the finished one at `src` (its interior kit already pasted): the body's charts painted
    again with frl=True, the kit's region kept from `src` with its swatches lifted"""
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
    if len(sys.argv) > 2 and sys.argv[1] == '--frl': print(paint_frl(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'atlas_frl.png'))   # --frl <atlas.png> [out]
    else: print(paint(sys.argv[1] if len(sys.argv) > 1 else 'atlas.png'))
