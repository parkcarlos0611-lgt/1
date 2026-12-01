# The AE86's cabin (stock GT-Apex, right-hand drive) from the shared interior kit (carlib/interior.py, docs/systems/139 §2-2c):
# the car's anchors and its own parts' numbers (dash, door trims, floor and tunnel, console, rear seat and the luggage
# cover), the stock choice of shared parts, and the hook ae86_block.py's export calls (block.export `interior`).
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up) at the real proportions; the export puts the
# body's stylize transform on them. Where they come from:
#   - ae86_block.py's cage (BP): windscreen foot x 1390 / z 957 at the centre, its head x 1995, z 1295; belt ~938; roof
#     1335 outside; door x 1400..2770 at its foot, its bottom z 258; rear axle 3225 (arch r 345: the tubs' front x ~2880),
#     the hatch glass's top x 2780
#   - docs/reference/ae86/user/dash.jpg, steering_3spoke.jpg, seats.jpg (same-angle reading, no pixels): a flat-topped dash
#     with a hood over two large dials in front of the driver (right), the centre stack under the dash with the climate and
#     radio, a short lever on the tunnel, a three-spoke wheel (the kit's 'sport3'), sport seats with side bolsters
#   - the seat, wheel and pedal points are the class's (the BCNR33 cabin's, moved with the windscreen's foot and lowered
#     to this car's floor), checked against the cage: the H-point ~0.94 m behind the windscreen foot, 230 above the floor
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from carlib import interior as IN

FLOOR = 240.0
def _d(rows):
    # the E46 cabin's dash sections moved with the windscreen's foot (BCNR33's, then 210 forward, 30 down); v2: a point added
    # on the face at z 780 (the two-tone's line: mauve over it, maroon under, PH dash.jpg)
    rows = list(rows); a, b = rows[4], rows[5]; t = (a[1] - 780.0) / (a[1] - b[1]); rows.insert(5, (a[0] + (b[0] - a[0]) * t, 780.0))
    return [(x + 160.0 - 210.0, z + 22.0 - 30.0) for x, z in rows]          # the E46 cabin's dash sections moved with the windscreen's foot (BCNR33's, then 210 forward, 30 down)
CAB = {
    'drive': 'R',
    'hipL': (2300.0, 360.0, 470.0), 'hipR': (2300.0, -360.0, 470.0), 'eye': (2215.0, -360.0, 1085.0),
    'wheel': (1890.0, -360.0, 800.0), 'wheel_tilt': 26.0,
    'shifter': (1960.0, 0.0, 505.0), 'handbrake': (2150.0, 0.0, 490.0),
    'pillar': [(1450.0, -660.0, 965.0), (1990.0, -515.0, 1275.0)], 'dash_top': (1748.0, -15.0, 748.0),
    'floor_z': FLOOR, 'roof_z': 1300.0, 'half_w_floor': 690.0, 'half_w_roof': 500.0, 'b_x': 2770.0, 'a_foot_x': 1510.0,
    'dash_z': 950.0, 'a_top': (1990.0, 1278.0), 'stay': (3200.0, 520.0, 860.0), 'belt_z': 938.0, 'harness_z': 1010.0,
    'dash': {
        'rows': [(0.0, _d([(1272, 940), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)])),
                 (300.0, _d([(1295, 946), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)])),
                 (450.0, _d([(1322, 946), (1482, 971), (1640, 975), (1707, 947), (1736, 870), (1728, 655), (1670, 565), (1450, 565)])),
                 (530.0, _d([(1350, 946), (1488, 969), (1638, 971), (1702, 944), (1730, 870), (1720, 665), (1662, 580), (1450, 580)])),
                 (565.0, _d([(1372, 948), (1495, 967), (1562, 965), (1592, 944), (1602, 880), (1598, 700), (1585, 612), (1450, 612)])),
                 (640.0, _d([(1425, 952), (1490, 961), (1530, 959), (1552, 941), (1560, 880), (1556, 720), (1545, 650), (1455, 650)]))],
        'profile': _d([(1272, 940), (1480, 972), (1640, 976), (1708, 948), (1738, 870), (1730, 650), (1672, 560), (1450, 560)]),
        'upper': 5,          # v2: the top, its nose and the face down to the two-tone line in the upper tone
        # one wide hood over five live dials (the game's faces and needles, gauges.ts 'coupe': from the driver's left the oil
        # pressure over the water, the rev counter and the speedometer large and alike, the fuel at the right)
        # v2 (PH dash.jpg): one squared hood (the 80s binnacle, charcoal) with a switch pod each side (a round vent over a
        # round knob), not the two round cowls
        'cluster': {'y': 360.0, 'w': 380.0, 'x': 1695.0, 'z': 830.0, 'h': 115.0, 'cowls': 1, 'tone': 'charcoal', 'pods': {'w': 84.0, 'x0': -64.0, 'x1': 30.0},
                    'dials': [(0.25, 54.0, 6.0), (-0.25, 54.0, 6.0)]},
        # the face's vents (PH: two side by side left of the centre, one at the far left; the driver's side has the pod's round
        # vent) and the clock over the centre pair; the column shroud black
        'vents': [(125.0, 822.0, 42.0, 24.0), (35.0, 822.0, 42.0, 24.0), (640.0, 822.0, 48.0, 24.0)], 'clock': (80.0, 868.0, 44.0, 10.0), 'shroud': 'black',
        'defrost': (60.0, 470.0), 'defrost_at': 0.3,
        'stack': {'x0': 1700.0, 'z0': 770.0, 'x1': 1850.0, 'z1': 515.0, 'w': 270.0},          # v2: under the two-tone line (PH: the face's vents over it)
        'vent_y': 470.0, 'vent_z': 865.0,
        'glovebox': {'y': (165.0, 540.0), 'z': (640.0, 755.0)}},
    'door': {'x0': 1470.0, 'x1': 2720.0, 'z0': 275.0, 'zm': 590.0, 'z1': 930.0, 'y': 695.0, 'lean': 9.0, 'arm': (1950.0, 2450.0), 'handle': (1570.0, 830.0),
             'pull': [(1570.0, 805.0), (1670.0, 760.0), (1830.0, 702.0), (2080.0, 688.0), (2280.0, 688.0)], 'speaker': (1620.0, 420.0, 70.0)},
    'floor': {'half_w': 690.0, 'stations': [(1420.0, 520.0, 0.0, 0.0, 0.0), (1600.0, 245.0, 230.0, 165.0, 105.0), (2250.0, FLOOR, 210.0, 150.0, 100.0),
                                            (2700.0, FLOOR, 160.0, 130.0, 90.0), (2900.0, FLOOR, 120.0, 120.0, 80.0)]},
    'console': {'x0': 1850.0, 'x1': 2480.0, 'w': 105.0, 'z_front': 515.0, 'z_rear': 480.0, 'z_base': 390.0},
    # the rear bench: its cushion ahead of the rear wheel tubs (their front x ~3300), its back up to the tubs' top and laid
    # back above it to the parcel shelf under the rear window's foot
    'rear': {'half_w': 580.0, 'seat_y': 320.0, 'cushion': [(2640.0, FLOOR), (2645.0, 420.0), (2695.0, 452.0), (2860.0, 446.0), (2885.0, FLOOR)],
             'back': [(2850.0, 446.0), (2872.0, 470.0), (2880.0, 690.0), (3010.0, 905.0), (3060.0, 930.0), (3300.0, 945.0), (3300.0, 700.0), (3030.0, 600.0), (2905.0, 440.0)],
             'shelf': (3300.0, 3790.0, 945.0, 962.0, 560.0)},
    'hinges': {'L': 'doorL', 'R': 'doorR'},
}
# stock: sport seats in charcoal and grey cloth, the period's three-spoke sport wheel ('sport3'), the short lever and the lever
# handbrake, no cage; the centre stack the shared console's 'stack' (vents, radio, climate)
CHOICE = {'seatL': 'sport', 'seatR': 'sport', 'wheel': 'sport3', 'shifter': 'stock', 'handbrake': 'stock', 'gauges': None, 'cage': None, 'console': 'stack'}
# v2: the two-tone trim of the period (PH dash.jpg: a light mauve-grey top over a maroon-brown lower dash and door cards)
COL = {'seat': 'charcoal', 'seat2': 'grey', 'trim': 'mauve', 'trim2': 'maroon', 'liner': 'grey', 'carpet': 'carpet', 'knob': 'black', 'accent': 'charcoal'}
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
    return rows, {'choice': CHOICE, 'anchors': A, 'rect': list(RECT), 'gauges': GAUGES, 'wheel_lock': 720}          # the period's unassisted rack: 720 lock to lock          # the stock wheel's lock to lock (deg; the player may pick 720 or 1080)
# the cluster's data (render/car/interior/gauges.ts GaugeCar 'twin': the two large dials, tachometer and speedometer): red line 7600, the home market's 180 km/h scale
GAUGES = {'set': 'twin', 'redline': 7600, 'topKmh': 180, 'glow': '#9fd36a'}
