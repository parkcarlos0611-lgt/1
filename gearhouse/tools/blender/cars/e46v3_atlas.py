# The E46 v3 block's picture (docs/systems/147 §3, §8, §12 step 3): the block stage is flat colours only, so the picture is
# a set of flat swatch cells, one white place for the paint (paint x the car's colour), the wheel library's square and the
# interior kit's square. Every face's place is chosen from its material and swatch (one cell each), so the UVs fit any
# geometry the block script makes in the same run (147 §8-3: the picture follows the final shapes; no older chart is
# reused). Detail painting (lamps, mesh, handles) is the next stage, after the user's block check.
#   python tools/blender/cars/e46v3_atlas.py [out.png]
import os, sys
N = 2048
BLANK = (950, 1500)                      # a white place: the paint and every face with nothing painted on it
WHEEL_RECT = (1024, 1024, 1024)          # left, top, size: the wheel library's picture (wheels.paint()), as it is
# flat swatches: (name, rgb). Block colours only, the lamps after the recipe (147 §8-2) in big flat tones: a black bezel, a
# smoked case, light bowl walls, the reflector's floor brighter than the paint's middle tone, the projector a darker lens
# blob (not a black hole), the corner lamp clear round a soft amber blob; the openings dark
SW = [('mesh', (30, 31, 34)), ('duct', (40, 41, 44)), ('bowlwall', (168, 172, 178)), ('bowl', (234, 236, 240)), ('corner', (228, 226, 218)),
      ('red', (168, 22, 26)), ('clear', (214, 214, 218)), ('slats', (24, 24, 26)), ('amber', (226, 152, 66)), ('silver', (206, 208, 212)),
      ('hlcase', (64, 67, 74)), ('mirror', (120, 130, 142)), ('liner', (118, 120, 124)), ('alu', (150, 153, 158)), ('core', (34, 36, 40)),
      ('plastic', (44, 45, 48)), ('carpet', (36, 36, 38)), ('scuff', (52, 53, 56)), ('seal', (22, 22, 24)), ('tip', (196, 198, 202)), ('fog', (200, 204, 210)),
      ('bezel', (26, 27, 30)), ('proj', (122, 130, 142))]
SWATCHES = [n for n, _ in SW]; RGB = dict(SW)
CELL = 26; PITCH = 34
def cell_px(name): k = SWATCHES.index(name); return (60 + PITCH * (k % 12), 60 + PITCH * (k // 12))

def uv(part, mat, swatch, n, c, co):
    """block.export's uv hook: a painted face takes its swatch's cell, every other face the white place"""
    p = cell_px(swatch) if (mat == 'painted' and swatch in RGB) else BLANK
    return (p[0] / N, 1 - p[1] / N)

def paint(out):
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (N, N), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    for k in SWATCHES: x, y = cell_px(k); d.rectangle([x - CELL // 2, y - CELL // 2, x + CELL // 2, y + CELL // 2], fill=RGB[k] + (255,))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from carlib import wheels as WH
    l, t, s = WHEEL_RECT; w = WH.paint(); im.paste(w if w.size == (s, s) else w.resize((s, s), Image.LANCZOS), (l, t))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); im.save(out, optimize=True); return out

if __name__ == '__main__':
    print(paint(sys.argv[1] if len(sys.argv) > 1 else 'atlas.png'))
