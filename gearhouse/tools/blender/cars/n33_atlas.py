# The N33 block's picture (docs/decisions.md 2026-11-30: detail is painted, flat, after the straight-on photographs; no
# photograph's pixels): where each face lies on it (charts: one projection a view, a part's faces laid by the way they
# face) and the painting itself. All numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up); the
# front plate's heights + 48 and the rear plate's + 15, as in n33_block.py.
#   python tools/blender/cars/n33_atlas.py [out.png]        (n33_block.py --export paints it too)
import math, os, sys
N = 2048
# ---- charts: (left, top, px a mm) on the picture, and what they hold
SIDE = (10, 10, 0.43)        # u = x, v = z from 1390 down: both sides of the car
TOP = (10, 540, 0.43)        # u = x, v = |y|
FRONT = (10, 940, 1.1)       # u = |y|, v = z from 770 down: the nose ahead of the wheel
REAR = (1020, 940, 1.1)      # u = |y|, v = z from 1190 down: the tail behind x 4380, the wing
LAMP = (10, 1595, 1.35)      # the head lamp unrolled: u = the way along its face in plan, v = z from 775 down
FUEL = (10, 1800, 0.6)       # the car's right rear wing (the fuel lid, across the shoulder's roll): u = x from 3600, v = 660 - (z - |y| / 2)
HANDLE = (510, 1800, 1.1)    # the door's cell with the handle: u = x from 2600, v = z from 910 down
BLANK = (900, 1850)          # a white place: every face with nothing painted on it
REAR_LOW = 680               # rear-facing paint below this height has nothing painted on it: laid on BLANK, which frees the rear chart's foot
WHEEL_RECT = (1528, 1528, 512)          # left, top, size: the wheel library's picture (wheels.paint()) in that freed corner (about 0.34 px a mm)
LAMP_PATH = [(100, 307), (156, 520), (238, 658), (292, 775), (382, 815), (455, 838)]          # (x, y): the lamp's face in plan
def _cum():
    s = [0.0]
    for a, b in zip(LAMP_PATH, LAMP_PATH[1:]): s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return s
LAMP_S = _cum()
def unroll(x, y):
    """how far along the lamp's face in plan the point is (mm from its inner end)"""
    best = (1e9, 0.0)
    for k, (a, b) in enumerate(zip(LAMP_PATH, LAMP_PATH[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy; t = ((x - a[0]) * dx + (y - a[1]) * dy) / L2
        if k > 0: t = max(t, 0.0)
        if k < len(LAMP_PATH) - 2: t = min(t, 1.0)
        d = math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)
        if d < best[0]: best = (d, LAMP_S[k] + t * math.sqrt(L2))
    return best[1]
def s_of_y(y):
    """the same for a width read off the front plate (the lamp's front part)"""
    for k, (a, b) in enumerate(zip(LAMP_PATH, LAMP_PATH[1:])):
        if y <= b[1] or k == len(LAMP_PATH) - 2: return LAMP_S[k] + (y - a[1]) / (b[1] - a[1]) * (LAMP_S[k + 1] - LAMP_S[k])
HCELL = (2600, 2890, 775, 910)
def px(chart, a, b): return (chart[0] + a * chart[2], chart[1] + b * chart[2])
def place(part, mat, n, c, co):
    """where a point `co` of a face (its part, material, normal n and middle c) lies on the picture, in px from the top left"""
    if mat not in ('paint', 'painted') or part in ('wheels', 'trim', 'mirror_L', 'mirror_R'): return BLANK
    x, y, z = co; ay = abs(y)
    if part in ('door_L', 'door_R') and mat == 'paint' and HCELL[0] - 1 <= c[0] <= HCELL[1] + 1 and HCELL[2] - 1 <= c[2] <= HCELL[3] + 1 and abs(c[1]) > 700: return px(HANDLE, x - HCELL[0], HCELL[3] - z)
    if mat == 'painted' and c[0] < 520 and c[2] > 632 and abs(c[1]) > 300: return px(LAMP, unroll(x, ay), 775 - z)
    if mat == 'painted' and c[0] > 4380: return px(REAR, ay, 1190 - z)           # a tail lamp's bowl: the rear view's picture whichever way its wall faces
    if part == 'body' and mat == 'paint' and c[1] < -690 and 3700 < c[0] < 4250 and c[2] > 700 and n[2] > -0.3 and n[1] < 0.2: return px(FUEL, x - 3600, 660 - (z - ay / 2))
    if n[2] > 0.55: return px(TOP, x, ay)
    if n[2] < -0.6: return BLANK
    if abs(n[0]) >= abs(n[1]):
        if n[0] < 0: return px(FRONT, ay, 770 - z) if c[0] < 560 else BLANK
        return px(REAR, ay, 1190 - z) if ((c[0] > 4380 and c[2] >= REAR_LOW) or part == 'wing') else BLANK
    if abs(c[1]) < 560 or n[1] * c[1] < 0: return BLANK
    return px(SIDE, x, 1390 - z)
def uv(part, mat, n, c, co):
    p = place(part, mat, n, c, co); return (p[0] / N, 1 - p[1] / N)

# ------------------------------------------------------------------------------------------------ the painting
def paint(out):
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    K = 2; W = N * K; im = Image.new('RGB', (W, W), (255, 255, 255))
    P = lambda ch, a, b: tuple(v * K for v in px(ch, a, b))
    def layer(): return Image.new('RGB', (W, W), (0, 0, 0)), Image.new('L', (W, W), 0)
    def poly(ch, pts, fill, target=None): ImageDraw.Draw(target or im).polygon([P(ch, a, b) for a, b in pts], fill=fill)
    def line(ch, pts, fill, w, target=None): ImageDraw.Draw(target or im).line([P(ch, a, b) for a, b in pts], fill=fill, width=max(1, round(w * ch[2] * K)), joint='curve')
    def disc(ch, a, b, r, fill, target=None, ry=None):
        c = P(ch, a, b); rx = r * ch[2] * K; ry = (ry or r) * ch[2] * K; ImageDraw.Draw(target or im).ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=fill)
    def section(ch, pts, base, masses, blur):
        """one section of a lamp: its crisp outline filled, soft masses inside it (each (a, b, rx, ry, colour)), blurred, kept inside the outline"""
        mask = Image.new('L', (W, W), 0); ImageDraw.Draw(mask).polygon([P(ch, a, b) for a, b in pts], fill=255)
        xs = [P(ch, a, b)[0] for a, b in pts]; ys = [P(ch, a, b)[1] for a, b in pts]; pad = int(blur * ch[2] * K * 3) + 4
        box = (max(int(min(xs)) - pad, 0), max(int(min(ys)) - pad, 0), min(int(max(xs)) + pad, W), min(int(max(ys)) + pad, W))
        lay = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), base); d = ImageDraw.Draw(lay)
        for a, b, rx, ry, col in masses:
            c = P(ch, a, b); d.ellipse([c[0] - box[0] - rx * ch[2] * K, c[1] - box[1] - ry * ch[2] * K, c[0] - box[0] + rx * ch[2] * K, c[1] - box[1] + ry * ch[2] * K], fill=col)
        lay = lay.filter(ImageFilter.GaussianBlur(blur * ch[2] * K)); im.paste(lay, box[:2], mask.crop(box))
    def mesh(ch, pts, base, wire, pitch, w):
        """a diamond mesh inside an outline"""
        mask = Image.new('L', (W, W), 0); ImageDraw.Draw(mask).polygon([P(ch, a, b) for a, b in pts], fill=255)
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; lay = Image.new('RGB', (W, W), base); d = ImageDraw.Draw(lay); span = (max(xs) - min(xs)) + (max(ys) - min(ys))
        for k in range(int(span / pitch) + 2):
            t = k * pitch
            d.line([P(ch, min(xs) + t, min(ys)), P(ch, min(xs) + t - (max(ys) - min(ys)) * 1.6, max(ys))], fill=wire, width=max(1, round(w * ch[2] * K)))
            d.line([P(ch, min(xs) - (max(ys) - min(ys)) * 1.6 + t, min(ys)), P(ch, min(xs) + t, max(ys))], fill=wire, width=max(1, round(w * ch[2] * K)))
        im.paste(lay, (0, 0), mask)
    TONE = (176, 178, 182)          # a panel line the geometry does not carry: a quiet darker tone on the paint

    # ---- head lamp (LAMP chart: s along the face, z from 775 down): the housing's dark, then each section
    Z = lambda z: 775 - z; S = s_of_y; s1 = LAMP_S[-1] + 6
    poly(LAMP, [(-8, Z(775)), (s1, Z(775)), (s1, Z(625)), (-8, Z(625))], (30, 32, 36))
    zt, zb = 760, 640
    up = lambda c: tuple(round(v + (255 - v) * 0.32) for v in c)          # a bowl's floor and inner walls one step brighter than before (docs/systems/141: a bowl reads as a pale disc in a dark rim)
    def bowl(pts, base, masses, blur): section(LAMP, pts, up(base), [m[:4] + (up(m[4]),) for m in masses], blur)
    bowl([(-8, Z(zt)), (S(362), Z(zt)), (S(362), Z(zb)), (-8, Z(zb))], (52, 56, 62), [(S(335), Z(705), 22, 30, (74, 80, 88)), (S(345), Z(668), 26, 12, (40, 43, 48))], 9)          # smoked inner end
    bowl([(S(366), Z(zt)), (S(512), Z(zt)), (S(512), Z(zb)), (S(366), Z(zb))], (150, 158, 166),
         [(S(440), Z(712), 62, 36, (198, 206, 214)), (S(436), Z(666), 70, 14, (112, 120, 130)), (S(470), Z(738), 44, 10, (120, 128, 138)), (S(430), Z(708), 20, 16, (236, 240, 244)), (S(398), Z(700), 12, 26, (172, 182, 192))], 7)          # main beam: a pale reflector, its bulb's glow
    section(LAMP, [(S(516), Z(zt)), (S(558), Z(zt)), (S(558), Z(zb)), (S(516), Z(zb))], (40, 43, 48), [(S(537), Z(715), 10, 30, (58, 62, 70))], 6)          # the dark wall between the beams (stays dark)
    bowl([(S(562), Z(zt)), (S(698), Z(zt)), (S(698), Z(zb)), (S(562), Z(zb))], (78, 86, 98),
         [(S(628), Z(702), 46, 44, (62, 70, 82)), (S(628), Z(702), 28, 28, (116, 130, 150)), (S(620), Z(712), 10, 9, (214, 226, 240)), (S(672), Z(742), 24, 8, (112, 120, 132)), (S(590), Z(662), 22, 8, (56, 62, 72))], 5)          # projector: its bowl, the lens a soft blue-grey mass, one glint
    bowl([(S(702), Z(zt)), (s1, Z(zt)), (s1, Z(zb)), (S(702), Z(zb))], (128, 134, 140),
         [(S(760), Z(706), 30, 30, (176, 182, 188)), (S(800), Z(690), 34, 24, (222, 150, 46)), (S(805), Z(694), 14, 11, (246, 196, 96)), (LAMP_S[-1] - 40, Z(700), 40, 36, (104, 110, 118))], 8)          # corner lamp: clear, an amber bulb in it
    # ---- grille (FRONT chart): mesh, the emblem's place left blank
    F = lambda y, z: (y, 770 - z)
    mesh(FRONT, [F(-5, 650), F(300, 650), F(305, 745), F(-5, 745)], (14, 15, 17), (50, 53, 58), 15, 2.0)
    poly(FRONT, [F(-5, 666), F(44, 666), F(50, 672), F(50, 708), F(44, 714), F(-5, 714)], (26, 27, 30))
    # ---- intake: a finer mesh; the fog pocket: black, the lamp an amber mass in a crisp round rim
    mesh(FRONT, [F(-5, 316), F(352, 316), F(352, 494), F(-5, 494)], (12, 13, 15), (44, 46, 50), 11, 1.5)
    poly(FRONT, [F(520, 360), F(720, 360), F(720, 462), F(520, 462)], (16, 17, 19))
    disc(FRONT, *F(655, 409), 34, (60, 46, 20)); disc_pts = [F(655 + 31 * math.cos(a), 409 + 31 * math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]]
    section(FRONT, disc_pts, (206, 146, 28), [F(650, 418) + (18, 14, (242, 196, 84)), F(662, 394) + (22, 9, (150, 98, 16)), F(646, 421) + (6, 5, (255, 236, 170))], 3.5)
    # ---- tail lamps (REAR chart): two round lamps, the strip under them (turn, reverse, a dark inner end), the high stop lamp.
    # docs/systems/141 "등화류 만드는 법": a flat red lens tone, the interior soft (a gentle darkening toward the housing, one
    # soft lighter area), crisp edges only where sections meet; no grid, bulbs, icons or rings. The strip's sections are plain.
    R = lambda y, z: (y, 1190 - z)
    for yc in (436, 598):
        disc(REAR, *R(yc, 835), 74, (40, 8, 10)); lens = [R(yc + 62 * math.cos(a), 835 + 62 * math.sin(a)) for a in [2 * math.pi * k / 64 for k in range(64)]]
        section(REAR, lens, (120, 14, 18), [R(yc, 835) + (50, 50, (156, 22, 26)), R(yc + 14, 852) + (24, 18, (184, 44, 42))], 14)
    poly(REAR, [R(295, 706), R(745, 706), R(745, 760), R(295, 760)], (28, 29, 32))
    poly(REAR, [R(503, 712), R(745, 712), R(745, 755), R(503, 755)], (166, 112, 62))          # turn: smoked amber, plain
    poly(REAR, [R(402, 712), R(498, 712), R(498, 755), R(402, 755)], (190, 192, 196))          # reverse: clear, plain
    poly(REAR, [R(303, 712), R(397, 712), R(397, 755), R(303, 755)], (52, 54, 58))             # the dark inner end
    poly(REAR, [R(-5, 944), R(192, 944), R(192, 958), R(-5, 958)], (60, 10, 12)); poly(REAR, [R(-5, 946), R(189, 946), R(189, 956), R(-5, 956)], (150, 22, 24))          # high stop lamp
    # ---- the side: repeater, skirt seam; the roof's drip line
    Sd = lambda x, z: (x, 1390 - z)
    rp = [Sd(1418, 682), Sd(1470, 682), Sd(1474, 678), Sd(1474, 658), Sd(1470, 654), Sd(1418, 654), Sd(1414, 658), Sd(1414, 678)]
    poly(SIDE, [Sd(1410, 686), Sd(1478, 686), Sd(1478, 650), Sd(1410, 650)], (120, 122, 126)); section(SIDE, rp, (222, 140, 36), [Sd(1440, 672) + (18, 5, (250, 196, 96))], 2.5)
    line(SIDE, [Sd(1345, 338), Sd(3300, 338)], TONE, 4)
    line(TOP, [(2100, 519), (2200, 516), (2500, 508), (2790, 507), (3100, 517), (3215, 533)], TONE, 5)
    # ---- the fuel lid (the car's right): its outline
    Fu = lambda x, q: (x - 3600, 660 - q); a0, a1, b0, b1, c = 3908, 4092, 420, 560, 24          # plan: x 3908..4092, y 758..850, so z 845..939 on the body
    line(FUEL, [Fu(a0 + c, b1), Fu(a1 - c, b1), Fu(a1, b1 - c), Fu(a1, b0 + c), Fu(a1 - c, b0), Fu(a0 + c, b0), Fu(a0, b0 + c), Fu(a0, b1 - c), Fu(a0 + c, b1)], TONE, 4.5)
    # ---- the door handle: the gap under the flap, the flap's upper edge, the key
    H = lambda x, z: (x - HCELL[0], HCELL[3] - z)
    section(HANDLE, [H(2646, 820), H(2789, 820), H(2789, 803), H(2646, 803)], (26, 27, 30), [H(2717, 806) + (60, 3, (70, 72, 76))], 1.5)
    line(HANDLE, [H(2651, 861), H(2784, 861)], TONE, 2.5); line(HANDLE, [H(2652, 824), H(2783, 824)], (150, 152, 156), 2)
    disc(HANDLE, *H(2806, 836), 9.5, (70, 72, 76)); disc(HANDLE, *H(2806, 836), 7, (168, 171, 176)); line(HANDLE, [H(2806, 840), H(2806, 832)], (40, 41, 44), 1.6)
    im = im.resize((N, N), Image.LANCZOS).convert('RGBA')          # RGBA: the wheel windows' alpha 0, the rest 255
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    im.save(out, optimize=True); return out

if __name__ == '__main__':
    print(paint(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'render', 'car', 'n33', 'pkg2', 'atlas.png')))
