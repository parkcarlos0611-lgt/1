# The E46 block's picture, stage 2 only (docs/decisions.md 2026-11-30: block first, user check, then flat painting): flat
# colour swatches for the `painted` faces (lamp bowls, grille slats, intake mesh, duct, tail lamp bands) and the wheel
# library's picture in one square. The paint faces all sit on one white place (the car's colour as it is). The detailed
# painting after the straight photographs (panel lines, handles, lamp interiors) is stage 4 and replaces `paint` here.
#   python tools/blender/cars/e46_atlas.py [out.png]        (e46_block.py --export paints it too)
import os, sys
N = 2048
SWATCHES = ['mesh', 'duct', 'bowlwall', 'bowl', 'corner', 'red', 'clear', 'slats', 'amber', 'lens', 'silver']
# the bowls one step brighter than the paint's middle tone (docs/systems/141 lamp rule): a bright disc in a dark rim at phone size
RGB = {'mesh': (34, 35, 38), 'duct': (44, 45, 48), 'bowlwall': (206, 209, 214), 'bowl': (232, 234, 238), 'corner': (214, 214, 208), 'red': (168, 22, 26),
       'clear': (214, 214, 218), 'slats': (22, 22, 24), 'amber': (214, 132, 36), 'lens': (200, 205, 210), 'silver': (206, 209, 214)}
CELL = 64; PITCH = 80
def cell_px(name): k = SWATCHES.index(name); return (40 + PITCH * (k % 12), 40 + PITCH * (k // 12))
BLANK = (40 + PITCH * 11, 40 + PITCH * 3)          # a white place: every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)                     # left, top, size: the wheel library's picture (wheels.paint()), as it is
def uv(part, mat, swatch, n, c, co):
    p = cell_px(swatch) if (mat == 'painted' and swatch in RGB) else BLANK
    return (p[0] / N, 1 - p[1] / N)

def paint(out):
    """the picture (RGBA: the wheel windows' alpha 0, the rest 255)"""
    from PIL import Image
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from carlib import wheels as WH
    im = Image.new('RGBA', (N, N), (255, 255, 255, 255))
    for k in SWATCHES: x, y = cell_px(k); im.paste(RGB[k] + (255,), (x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2))
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

if __name__ == '__main__':
    print(paint(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'render', 'car', 'e46', 'pkg2', 'atlas.png')))
