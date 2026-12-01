# The E46 M3 coupe's cabin (stock, left-hand drive) from the shared interior kit (carlib/interior.py, docs/systems/139 §2-2c):
# the car's anchors and its own parts' numbers (dash, door trims, floor and tunnel, console, rear seat and parcel shelf),
# the stock choice of shared parts, and the hook e46_block.py's export calls (block.export `interior`).
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up) at the real proportions; the export puts the
# body's stylize transform on them. Where they come from:
#   - docs/reference/e46/measured.json: windscreen base (x 1259..1465 along its foot: centre 1260/968, y 556 1350/954,
#     y 662 1426/966) and head (1939..1973, z 1305), belt (910 at x 1550 .. 940 at 2700), roof 1379 outside, sill top 293,
#     door shut lines (front edge x ~1400..1462, rear ~2600..2728), B-pillar x 2800, rear axle 3485 (arch radius 366),
#     rear window foot (x 3961, z 1044); the body's door inner skin lies ~110 mm inside its outer skin
#   - docs/reference/e46/interior_*.jpg (same-angle reading, no pixels): the dash top a broad flat shelf from the glass to
#     a rounded leading edge, a hooded twin-cowl binnacle in front of the driver rising above it (two big dials, a small one
#     outboard of each), the centre stack standing out of the dash face with its two square vents high (level with the
#     binnacle), the radio and the climate knobs under them and running down into the console at the gear lever, the
#     handbrake behind it between the seats, a square vent at each end of the dash face, the glovebox lid on the passenger
#     side's lower face; the dash ends wrap round into the doors; door cards with a long silver pull swept from the front
#     top down along the armrest, the release handle high at the front, a round speaker low at the front, a pocket
#   - the seat, wheel and pedal points are the class's (the H-point ~1.16 m behind the windscreen foot, 260 above the
#     floor, the wheel 410 ahead of it and 303 up, tilted 24 degrees: 30 lower than first set so the driver's eye sees the dials over the rim's top, as in the photos)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from carlib import interior as IN

FLOOR = 245.0
CAB = {
    'drive': 'L',
    'hipL': (2420.0, 365.0, 505.0), 'hipR': (2420.0, -365.0, 505.0), 'eye': (2330.0, 365.0, 1135.0),
    'wheel': (2010.0, 365.0, 808.0), 'wheel_tilt': 24.0,
    'shifter': (2075.0, 0.0, 510.0), 'handbrake': (2290.0, 0.0, 497.0),
    'pillar': [(1480.0, 640.0, 990.0), (1945.0, 515.0, 1262.0)], 'dash_top': (1520.0, 120.0, 975.0),
    'floor_z': FLOOR, 'roof_z': 1318.0, 'half_w_floor': 690.0, 'half_w_roof': 520.0, 'b_x': 2800.0, 'a_foot_x': 1560.0,
    'dash_z': 960.0, 'a_top': (1935.0, 1285.0), 'stay': (3580.0, 520.0, 830.0), 'belt_z': 915.0, 'harness_z': 1020.0,
    'dash': {
        # sections (y, [top under the glass, top, top's rear, leading edge, upper face, lower face, bottom's rear, bottom's front]):
        # the front point follows the windscreen's foot (it curves back toward the pillars), ~5 mm under the glass (lower, a slot
        # under the glass showed the bonnet's rear edge from the seat); the full face to y 530, then
        # the end turns into the door (its face 1600 at y 565, 1560 at the end), clear of the door card (x0 1610)
        'rows': [(0.0, [(1272, 969), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)]),
                 (300.0, [(1295, 962), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)]),
                 (450.0, [(1322, 960), (1482, 971), (1640, 975), (1707, 947), (1736, 870), (1728, 655), (1670, 565), (1450, 565)]),
                 (530.0, [(1350, 959), (1488, 969), (1638, 971), (1702, 944), (1730, 870), (1720, 665), (1662, 580), (1450, 580)]),
                 (565.0, [(1372, 957), (1495, 967), (1562, 965), (1592, 944), (1602, 880), (1598, 700), (1585, 612), (1450, 612)]),
                 (640.0, [(1425, 962), (1490, 961), (1530, 959), (1552, 941), (1560, 880), (1556, 720), (1545, 650), (1455, 650)])],
        'profile': [(1272, 969), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)],
        'upper': 3,
        # the twin hoods' two live dials (the game's faces and needles: speedometer at the left, rev counter at the right,
        # each under its hood at a quarter of the plate's width from the middle; R 58 fills the hood's opening)
        'cluster': {'y': 365.0, 'w': 400.0, 'x': 1745.0, 'z': 838.0, 'h': 125.0, 'cowls': 2, 'dip': 14.0, 'dials': [(0.25, 56.0, 8.0), (-0.25, 56.0, 8.0)]},
        # the defroster's slot along the dash top under the windscreen (photos: a black grille strip each side of the middle)
        'defrost': (60.0, 470.0), 'defrost_at': 0.3,
        'stack': {'x0': 1744.0, 'z0': 940.0, 'x1': 1895.0, 'z1': 520.0, 'w': 280.0},
        'vent_y': 465.0, 'vent_z': 880.0,
        'glovebox': {'y': (150.0, 470.0), 'z': (680.0, 800.0)}},
    'door': {'x0': 1610.0, 'x1': 2585.0, 'z0': 320.0, 'zm': 600.0, 'z1': 908.0, 'y': 712.0, 'lean': 9.0, 'arm': (2000.0, 2480.0), 'handle': (1700.0, 840.0),
             'pull': [(1700.0, 815.0), (1800.0, 770.0), (1960.0, 712.0), (2200.0, 698.0), (2380.0, 698.0)], 'speaker': (1760.0, 430.0, 72.0)},
    'floor': {'half_w': 700.0, 'stations': [(1450.0, 520.0, 0.0, 0.0, 0.0), (1640.0, 250.0, 235.0, 170.0, 105.0), (2300.0, FLOOR, 215.0, 150.0, 100.0),
                                            (2900.0, FLOOR, 150.0, 130.0, 90.0), (3170.0, FLOOR, 110.0, 120.0, 80.0)]},
    'console': {'x0': 1880.0, 'x1': 2560.0, 'w': 110.0, 'z_front': 520.0, 'z_rear': 485.0, 'z_base': 400.0},
    # the rear bench: its cushion ahead of the rear wheel tubs (their front x 3161), its back upright to the tubs' top
    # (z 705) and laid back above it to the parcel shelf under the rear window's foot
    'rear': {'half_w': 610.0, 'seat_y': 330.0, 'cushion': [(2880.0, FLOOR), (2885.0, 425.0), (2935.0, 458.0), (3120.0, 452.0), (3140.0, FLOOR)],
             'back': [(3105.0, 452.0), (3128.0, 475.0), (3136.0, 700.0), (3290.0, 958.0), (3350.0, 982.0), (3585.0, 995.0), (3585.0, 720.0), (3300.0, 600.0), (3160.0, 445.0)],
             'shelf': (3585.0, 3935.0, 995.0, 1030.0, 560.0)},
    'hinges': {'L': 'doorL', 'R': 'doorR'},
}
# stock M3: sport seats, the period's 3-spoke airbag sport wheel (thick rim, split lower spoke: interior.py AIR), the short lever and the lever handbrake; no gauges, no cage; the shared centre
# stack without gauges (two vents high, the hazard button row, the radio, the climate panel: the photos' order)
CHOICE = {'seatL': 'sport', 'seatR': 'sport', 'wheel': 'air3', 'shifter': 'stock', 'handbrake': 'stock', 'gauges': None, 'cage': None, 'console': 'stack'}
# the red leather of the reference photos (plain: one colour, no cloth pleats), a charcoal dash and black lower trim
COL = {'seat': 'red', 'plain': True, 'trim': 'charcoal', 'trim2': 'black', 'liner': 'lightgrey', 'carpet': 'carpet', 'knob': 'black', 'accent': 'charcoal'}
RECT = (8, 1576, 464)          # left, top, size: the kit's picture on the car's (free bottom-left corner of the 2048 picture)

def paste(atlas_path):
    """the kit's picture into RECT of the car's picture (kept RGBA: the wheel spokes' alpha)"""
    from PIL import Image
    im = Image.open(atlas_path).convert('RGBA'); l, t, s = RECT; k = IN.paint().resize((s, s), Image.LANCZOS); im.paste(k, (l, t)); im.save(atlas_path, optimize=True)

def parts(out_dir, xf, atlas=2048):
    """block.export's `interior` hook: the part files and their rows, the points through the body's stylize transform"""
    rows = IN.car_parts(out_dir, CAB, CHOICE, RECT, atlas, COL, xf)
    A = {k: (list(xf(CAB[k])) if isinstance(CAB[k], tuple) and len(CAB[k]) == 3 else CAB[k]) for k in ('hipL', 'hipR', 'eye', 'wheel', 'wheel_tilt', 'shifter', 'handbrake')}
    A['floor_z'] = xf((CAB['hipL'][0], 0.0, CAB['floor_z']))[2]
    A['dials'] = IN.dial_places(CAB, xf)          # the live cluster (render/car/pkg.ts lays the faces and needles; gauges.ts 'twin')
    return rows, {'choice': CHOICE, 'anchors': A, 'rect': list(RECT), 'gauges': GAUGES, 'wheel_lock': 540}          # the stock wheel's lock to lock (deg; the player may pick 720 or 1080)
# the cluster's data (render/car/interior/gauges.ts GaugeCar): the stock M3's red line 7900, its limited 250 km/h
GAUGES = {'set': 'twin', 'redline': 7900, 'topKmh': 250, 'glow': '#ff8a3c'}
