# The N33's cabin (stock GT-R, right-hand drive) from the shared interior kit (carlib/interior.py, docs/systems/139 §2-2c):
# the car's anchors and its own parts' numbers (dash, door trims, floor and tunnel, console, rear seat and parcel shelf),
# the stock choice of shared parts, and the hook n33v2_block.py's export calls (block.export `interior`).
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up) at the real proportions; the export puts the
# body's stylize transform on them. Where they come from:
#   - n33v2_block.py's cage (side plate): windscreen foot x 1420 / z 985 at the centre, 1620 / 960 at its side; its head
#     x 2075, z 1313; belt ~940; roof 1362 outside; door x 1560..2740 at its foot, its bottom z 336; B-pillar x 2790;
#     rear axle 3670 (arch radius 373: the tubs' front x ~3300), rear window foot x 4034, z 1026
#   - docs/reference/bnr33/interior/ (same-angle reading, no pixels): a dash with a hooded cluster in front of the driver,
#     the centre stack standing out of the dash face with its vents high, the three auxiliary gauges in a row on the
#     stack between its vents and the radio, turned to the driver (the kit's dash3 pod set into the stack), sport seats,
#     a four-spoke wheel, short lever, lever handbrake
#   - the seat, wheel and pedal points are the class's (the E46 cabin's, moved with the windscreen's foot), checked
#     against the cage: the H-point ~1.06 m behind the windscreen foot, 230 above the floor
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from carlib import interior as IN

FLOOR = 270.0
def _d(rows): return [(x + 160.0, z + 22.0) for x, z in rows]          # the E46 cabin's dash sections moved with the windscreen's foot
CAB = {
    'drive': 'R',
    'hipL': (2480.0, 370.0, 500.0), 'hipR': (2480.0, -370.0, 500.0), 'eye': (2395.0, -370.0, 1112.0),
    'wheel': (2085.0, -370.0, 826.0), 'wheel_tilt': 24.0,
    'shifter': (2145.0, 0.0, 535.0), 'handbrake': (2345.0, 0.0, 520.0),
    'pillar': [(1640.0, -640.0, 985.0), (2075.0, -515.0, 1290.0)], 'dash_top': (1958.0, -15.0, 778.0),
    'floor_z': FLOOR, 'roof_z': 1330.0, 'half_w_floor': 700.0, 'half_w_roof': 520.0, 'b_x': 2790.0, 'a_foot_x': 1720.0,
    'dash_z': 980.0, 'a_top': (2070.0, 1295.0), 'stay': (3420.0, 520.0, 880.0), 'belt_z': 940.0, 'harness_z': 1040.0,
    'dash': {
        'rows': [(0.0, _d([(1272, 940), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)])),
                 (300.0, _d([(1295, 946), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)])),
                 (450.0, _d([(1322, 946), (1482, 971), (1640, 975), (1707, 947), (1736, 870), (1728, 655), (1670, 565), (1450, 565)])),
                 (530.0, _d([(1350, 946), (1488, 969), (1638, 971), (1702, 944), (1730, 870), (1720, 665), (1662, 580), (1450, 580)])),
                 (565.0, _d([(1372, 948), (1495, 967), (1562, 965), (1592, 944), (1602, 880), (1598, 700), (1585, 612), (1450, 612)])),
                 (640.0, _d([(1425, 952), (1490, 961), (1530, 959), (1552, 941), (1560, 880), (1556, 720), (1545, 650), (1455, 650)]))],
        'profile': _d([(1272, 940), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)]),
        'upper': 3,
        # one wide hood over five live dials (the game's faces and needles, gauges.ts 'coupe': from the driver's left the oil
        # pressure over the water, the rev counter and the speedometer large and alike, the fuel at the right)
        'cluster': {'y': 370.0, 'w': 400.0, 'x': 1905.0, 'z': 860.0, 'h': 125.0, 'cowls': 1,
                    'dials': [(0.405, 24.0, 28.0), (0.405, 24.0, -28.0), (0.14, 54.0, 0.0), (-0.15, 54.0, 0.0), (-0.405, 28.0, -4.0)]},
        'defrost': (60.0, 470.0), 'defrost_at': 0.3,
        'stack': {'x0': 1904.0, 'z0': 962.0, 'x1': 2055.0, 'z1': 545.0, 'w': 280.0},
        'vent_y': 465.0, 'vent_z': 902.0,
        'glovebox': {'y': (150.0, 470.0), 'z': (700.0, 820.0)}},
    'door': {'x0': 1665.0, 'x1': 2700.0, 'z0': 345.0, 'zm': 620.0, 'z1': 935.0, 'y': 705.0, 'lean': 9.0, 'arm': (2120.0, 2600.0), 'handle': (1765.0, 860.0),
             'pull': [(1765.0, 835.0), (1865.0, 790.0), (2020.0, 732.0), (2260.0, 718.0), (2440.0, 718.0)], 'speaker': (1825.0, 460.0, 72.0)},
    'floor': {'half_w': 700.0, 'stations': [(1610.0, 540.0, 0.0, 0.0, 0.0), (1800.0, 275.0, 235.0, 170.0, 105.0), (2450.0, FLOOR, 215.0, 150.0, 100.0),
                                            (2950.0, FLOOR, 150.0, 130.0, 90.0), (3260.0, FLOOR, 110.0, 120.0, 80.0)]},
    'console': {'x0': 2040.0, 'x1': 2700.0, 'w': 110.0, 'z_front': 545.0, 'z_rear': 510.0, 'z_base': 420.0},
    # the rear bench: its cushion ahead of the rear wheel tubs (their front x ~3300), its back up to the tubs' top and laid
    # back above it to the parcel shelf under the rear window's foot
    'rear': {'half_w': 600.0, 'seat_y': 330.0, 'cushion': [(2960.0, FLOOR), (2965.0, 450.0), (3015.0, 482.0), (3200.0, 476.0), (3225.0, FLOOR)],
             'back': [(3190.0, 476.0), (3212.0, 500.0), (3220.0, 715.0), (3372.0, 965.0), (3432.0, 990.0), (3700.0, 1004.0), (3700.0, 730.0), (3385.0, 620.0), (3245.0, 470.0)],
             'shelf': (3700.0, 4010.0, 1004.0, 1026.0, 560.0)},
    'hinges': {'L': 'doorL', 'R': 'doorR'},
}
# stock: sport seats in dark grey cloth, the period's four-spoke airbag wheel with its big square pad (interior.py AIR), the short lever and the lever handbrake, no cage; the centre
# stack the shared console's 'stack3' (vents, switches, the three auxiliary gauges: the car's signature, climate, radio), so
# no separate gauge set
CHOICE = {'seatL': 'sport', 'seatR': 'sport', 'wheel': 'air4', 'shifter': 'stock', 'handbrake': 'stock', 'gauges': None, 'cage': None, 'console': 'stack3'}
COL = {'seat': 'charcoal', 'trim': 'charcoal', 'trim2': 'black', 'liner': 'grey', 'carpet': 'carpet', 'knob': 'black', 'accent': 'charcoal'}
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
    A['dials'] = IN.dial_places(CAB, xf)          # the live cluster (render/car/pkg.ts lays the faces and needles; gauges.ts 'coupe', the old cabin's)
    return rows, {'choice': CHOICE, 'anchors': A, 'rect': list(RECT), 'gauges': GAUGES, 'wheel_lock': 540}          # the stock wheel's lock to lock (deg; the player may pick 720 or 1080)
# the cluster's data (render/car/interior/gauges.ts GaugeCar, the old TS cabin's set): red line 8000, the home market's 180 km/h scale
GAUGES = {'set': 'coupe', 'redline': 8000, 'topKmh': 170, 'odoKm': 3300, 'tripKm': 33.3}
