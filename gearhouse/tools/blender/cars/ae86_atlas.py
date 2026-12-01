# The AE86 picture (docs/systems/147 §8): where each face lies on it and the painting. FR Legends' flat painting: flat
# colours, crisp section edges (soft masses only inside a lamp's sections in the old look, none in the FRL picture), no
# photograph's pixels, no brand marks or letters (the hatch's garnish plain black, no badges).
# 147 §0-2 #4: the UV islands follow the colour borders: the body colour and the two-tone's black are materials on grid rows
# (no painted line); only the door (its handle) has a painted side chart, every other paint face the white place.
# 147 §8-3: every painted place is computed from the block's own numbers (the module is handed in: ae86_block's G_SLOT,
# SLOT_U, TURN, INTAKE, HL_BOWLS, TL_OUT), so the picture follows the final shapes.
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up) at the real proportions.
#   python tools/blender/cars/ae86_atlas.py [out.png]  |  --frl <atlas.png> [out]        (ae86_block.py --export paints both)
import math, os, sys
N = 2048
# ---- charts: (left, top, px a mm) on the picture
SIDE = (8, 8, 0.42)          # u = x, v = 1400 - z: the door's handle and lock
FRONT = (8, 604, 0.6)        # u = |y| + 20, v = 790 - z: the centre garnish and its slot, the bumper's slot, turn lamps and intake
LAMP = (640, 604, 1.2)       # u = |y| - 290, v = 790 - z: the head lamps' bowl floors
REAR = (8, 1030, 0.75)       # u = |y| + 20, v = 1000 - z: the tail lamps' floors
BLANK = (940, 1300)          # a white place: the paint and every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)          # the wheel library's picture
SW = [('lower', (26, 27, 30)), ('seal', (22, 22, 24)), ('garnish', (30, 31, 34)), ('slot', (20, 21, 24)), ('bslot', (18, 19, 21)), ('turn', (224, 138, 52)), ('mesh', (22, 23, 26)),
      ('bowlwall', (176, 180, 186)), ('bowl', (226, 229, 233)), ('bowl2', (214, 218, 224)), ('hlcase', (128, 134, 142)), ('corner', (214, 212, 204)), ('amber', (226, 146, 52)),
      ('bezel', (24, 25, 28)), ('tlwall', (110, 18, 22)), ('tlfloor', (170, 28, 32)), ('mirror', (120, 130, 142)), ('tone', (150, 153, 160)), ('shade', (196, 198, 204)),
      ('alu', (150, 153, 158)), ('core', (34, 36, 40)), ('plastic', (44, 45, 48)), ('carpet', (36, 36, 38)), ('scuff', (52, 53, 56)), ('tip', (196, 198, 202)),
      ('block', (72, 74, 78)), ('camcover', (40, 41, 44)), ('plugs', (172, 174, 178)), ('hose', (30, 30, 32)), ('shield', (124, 126, 130)), ('battery', (50, 52, 56)), ('tank', (200, 200, 192))]
SWATCHES = [n for n, _ in SW]; RGB = dict(SW)
CELL = 26; PITCH = 34
def cell_px(name): k = SWATCHES.index(name); return (640 + PITCH * (k % 10), 1060 + PITCH * (k // 10))
HANDLE = (2440, 852, 2590, 882)              # the door's handle recess (x0, z0, x1, z1; BP side)

def place(part, mat, swatch, n, c, co):
    """where a point `co` of a face (its part, material, swatch, normal n and middle c) lies on the picture, px from the top left"""
    x, y, z = co; ay = abs(y); P = lambda ch, a, b: (ch[0] + a * ch[2], ch[1] + b * ch[2])
    if mat == 'painted':
        if part == 'grille' and swatch in ('garnish', 'slot'): return P(FRONT, ay + 20, 790 - z)
        if part == 'bumperF' and swatch in ('bslot', 'turn', 'mesh'): return P(FRONT, ay + 20, 790 - z)
        if part.startswith('headlamp') and swatch in ('bowl', 'bowl2'): return P(LAMP, ay - 290, 790 - z)
        if part.startswith('taillamp') and swatch == 'tlfloor': return P(REAR, ay + 20, 1000 - z)
        return cell_px(swatch) if swatch in RGB else BLANK
    if mat == 'paint' and swatch in ('tone', 'shade'): return cell_px(swatch)
    if mat == 'paint' and part.startswith('door') and abs(n[1]) > 0.55 and n[1] * c[1] > 0 and abs(c[1]) > 600 and 780 < z < 960: return P(SIDE, x, 1400 - z)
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
    """the picture for the block module M's shapes. frl: the FRL picture (147 §8-2: the lamps' masses crisp flat shapes)"""
    if M is None:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ae86_block as M
    from PIL import Image, ImageDraw, ImageFilter
    K = 2; W = N * K; im = Image.new('RGB', (W, W), (255, 255, 255))
    P = lambda ch, a, b: ((ch[0] + a * ch[2]) * K, (ch[1] + b * ch[2]) * K); S = lambda ch, mm: mm * ch[2] * K
    def poly(ch, pts, fill): ImageDraw.Draw(im).polygon([P(ch, a, b) for a, b in pts], fill=fill)
    def line(ch, pts, fill, w): ImageDraw.Draw(im).line([P(ch, a, b) for a, b in pts], fill=fill, width=max(1, round(S(ch, w))))
    def ell(ch, a, b, rx, ry, fill): c = P(ch, a, b); ImageDraw.Draw(im).ellipse([c[0] - S(ch, rx), c[1] - S(ch, ry), c[0] + S(ch, rx), c[1] + S(ch, ry)], fill=fill)
    def rect(ch, a0, b0, a1, b1, fill): A, B = P(ch, a0, b0), P(ch, a1, b1); ImageDraw.Draw(im).rectangle([min(A[0], B[0]), min(A[1], B[1]), max(A[0], B[0]), max(A[1], B[1])], fill=fill)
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
    def bars(ch, pts, base, bar, pitch, w, vertical, shade=0.0):
        """flat bars inside an outline (147 §8-1: ~5 mm at ~24 mm, readable on a phone), the outline's top shaded under its lip"""
        mk = mask_of(ch, pts); box = mk.getbbox(); lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay); st = S(ch, pitch); ww = max(1, round(S(ch, w)))
        k = st / 2
        while k < (lay.width if vertical else lay.height):
            d.line([(k, 0), (k, lay.height)] if vertical else [(0, k), (lay.width, k)], fill=bar, width=ww); k += st
        if shade:
            h = max(1, int(S(ch, 18)))
            for r in range(h): c = tuple(round(v * (1 - shade * (1 - r / h) ** 1.6)) for v in base); d.line([(0, r), (lay.width, r)], fill=c)
        im.paste(lay, box[:2], mk.crop(box))
    F = lambda y, z: (y + 20, 790 - z)
    sym = lambda L: [(-a, b) for a, b in L[::-1]]
    # ---- the grille (FRONT; ae86_block.grille, PH front_straight_white): a black panel, fine horizontal slats across its
    # opening's floor, a small clear lamp at each end (M.G_LAMP: a clear block, a darker inner square, a light top edge);
    # painted a little past the centre and the outline (no white seam)
    gy = M.G_BAND[1][0]; gz0 = M.G_BAND[2][1]; gz1 = M.G_BAND[0][1]
    poly(FRONT, [F(-20, gz1 + 9), F(gy + 9, gz1 + 9), F(gy + 9, gz0 - 9), F(-20, gz0 - 9)], (30, 31, 34))
    sl = [F(-20, M.G_SLOT[0][1] + 6), F(M.G_SLOT[2][0] + 6, M.G_SLOT[0][1] + 6), F(M.G_SLOT[2][0] + 6, M.G_SLOT[-1][1] - 6), F(-20, M.G_SLOT[-1][1] - 6)]
    bars(FRONT, sl, (14, 15, 17), (52, 54, 58), 11, 3, False, 0.4)
    ly0, ly1, lz0, lz1 = M.G_LAMP
    rect(FRONT, *F(ly0, lz1), *F(ly1, lz0), (176, 180, 186)); rect(FRONT, *F(ly0 + 12, lz1 - 14), *F(ly1 - 12, lz0 + 12), (132, 136, 142))
    line(FRONT, [F(ly0 + 4, lz1 - 5), F(ly1 - 4, lz1 - 5)], (222, 224, 228), 3.0); line(FRONT, [F((ly0 + ly1) / 2, lz1 - 14), F((ly0 + ly1) / 2, lz0 + 12)], (100, 104, 110), 2.0)
    line(FRONT, [F(-20, gz0 + 22), F(gy + 9, gz0 + 22)], (44, 46, 50), 3.0)          # the lower bar's edge
    # ---- the bumper's upper slot (vertical dividers, PH), the turn lamps (amber, a lighter band), the lower intake (horizontal slats)
    su = M.SLOT_U; z0u = min(q[1] for q in su); z1u = max(q[1] for q in su); y1u = max(q[0] for q in su)
    bars(FRONT, [F(-20, z1u + 8), F(y1u + 8, z1u + 8), F(y1u + 8, z0u - 8), F(-20, z0u - 8)], (16, 17, 19), (50, 52, 56), 52, 6, True, 0.5)
    tu = M.TURN; ty0 = min(q[0] for q in tu); ty1 = max(q[0] for q in tu); tz0 = min(q[1] for q in tu); tz1 = max(q[1] for q in tu)
    poly(FRONT, [F(ty0 - 8, tz1 + 8), F(ty1 + 8, tz1 + 8), F(ty1 + 8, tz0 - 8), F(ty0 - 8, tz0 - 8)], (204, 92, 34))
    poly(FRONT, [F(ty0 + 8, tz1 - 8), F(ty1 - 8, tz1 - 8), F(ty1 - 8, tz0 + 8), F(ty0 + 8, tz0 + 8)], (228, 112, 44)); line(FRONT, [F(ty0 + 8, tz1 - 14), F(ty1 - 8, tz1 - 14)], (246, 166, 104), 3.0)
    it = M.INTAKE; iy1 = max(q[0] for q in it); iz0 = min(q[1] for q in it); iz1 = max(q[1] for q in it)
    bars(FRONT, [F(-20, iz1 + 8), F(iy1 + 8, iz1 + 8), F(iy1 + 8, iz0 - 8), F(-20, iz0 - 8)], (16, 17, 19), (46, 48, 52), 14, 4, False, 0.6)
    # ---- the head lamps' bowl floors (LAMP; ae86_block.head_lamp: centre hp(y, z) + d * deep, 0.62 of the bowl's size)
    Lp = lambda y, z: (y - 290, 790 - z)
    for bi, (yb, zb, ry, rz, deep, sq) in enumerate(M.HL_BOWLS):
        dv = M.hl_din(yb); cy = yb + dv.y * deep; fr = ry * 0.62 * abs(dv.x) + 4; fz = rz * 0.62 + 4
        sqr = [Lp(cy - fr, zb + fz), Lp(cy + fr, zb + fz), Lp(cy + fr, zb - fz), Lp(cy - fr, zb - fz)]
        if bi == 0:
            soft(LAMP, sqr, (226, 229, 233), [(*Lp(cy - 8, zb + 8), 26, 9, (244, 246, 248)), (*Lp(cy + 10, zb - 10), 30, 7, (200, 204, 210)), (*Lp(cy - 30, zb), 9, 9, (160, 164, 170))], 3)
            line(LAMP, [Lp(cy - fr * 0.85, zb + 3), Lp(cy + fr * 0.85, zb + 3)], (248, 249, 251), 3.0)
        else:
            soft(LAMP, sqr, (214, 218, 224), [(*Lp(cy, zb), 12, 11, (172, 178, 186)), (*Lp(cy - 4, zb + 6), 5, 4, (246, 248, 250))], 2.5)
    # ---- the tail lamps (REAR; ae86_block.tail_lamp's floor, PH rear34_red): from the outer end amber, red, a clear bar,
    # red; thin dark ribs across; the floor painted past its outline
    R = lambda y, z: (y + 20, 1000 - z)
    (y0, z0), _, _, (y1, _) = M.TL_OUT; z1 = M.TL_OUT[1][1]
    secs = [(y0 - 10, 433, (170, 28, 32)), (433, 488, (232, 232, 228)), (488, 613, (176, 30, 34)), (613, y1 + 12, (226, 140, 44))]
    for a, b, col in secs: rect(REAR, *R(a, z0 - 10), *R(b, z1 + 10), col)
    for k in range(1, 6): zz = z0 + (z1 - z0) * k / 6; line(REAR, [R(y0 - 10, zz), R(y1 + 12, zz)], (120, 20, 24), 2.2)
    line(REAR, [R(433, z0 - 10), R(433, z1 + 10)], (90, 14, 18), 2.0); line(REAR, [R(488, z0 - 10), R(488, z1 + 10)], (90, 14, 18), 2.0); line(REAR, [R(613, z0 - 10), R(613, z1 + 10)], (90, 14, 18), 2.0)
    # ---- the door (SIDE): its handle's recess and pull, the lock under it
    Sd = lambda x, z: (x, 1400 - z); x0, z0, x1, z1 = HANDLE
    rrect(SIDE, x0, 1400 - z1, x1, 1400 - z0, 8, (40, 41, 44)); rrect(SIDE, x0 + 12, 1400 - (z1 - 8), x1 - 12, 1400 - (z0 + 10), 5, (70, 72, 76))
    line(SIDE, [Sd(x0 + 14, z1 - 9), Sd(x1 - 14, z1 - 9)], (150, 152, 156), 1.6)
    ell(SIDE, *Sd(x1 - 30, z0 - 26), 9, 9, (64, 66, 70)); ell(SIDE, *Sd(x1 - 30, z0 - 26), 5, 5, (168, 171, 176))
    im = im.resize((N, N), Image.LANCZOS).convert('RGBA')
    dd = ImageDraw.Draw(im)
    for k in SWATCHES: x, y = cell_px(k); dd.rectangle([x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2], fill=RGB[k] + (255,))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

# the interior kit's flat swatches in the FRL picture (its RECT, ae86_interior.RECT): the near-black trim lifted to a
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
