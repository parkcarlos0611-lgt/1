// Where an interior goes (docs/systems/109 section 4): a cabin is described by a few anchor points, and every part of
// the interior is placed by them, so the same seats, wheel, dash and cage go into any car's cabin box. The first set is
// the 959's (read off render/car/p959: the screen's foot and top, the doors, the sills, the roof). The trim's colours
// are data as well: black, brown and tan, as the cars of the time were trimmed.
// The car's axes: x from the nose back, y to the car's left, z up; mm.
import type { V } from '../mesh';

export interface CabinAnchors {
  /** the driver's side: 1 the car's left (y > 0), -1 its right */ side: 1 | -1;
  /** the floor's top */ floorZ: number;
  /** the dash's front plane (the face toward the seats) and its top's height; the dash runs forward from it to the screen's foot */ dashX: number; dashTopZ: number;
  /** the screen's foot (the cowl) and its top (the roof's front edge): x and z, and the cabin's half width there */ screenFoot: [number, number]; screenTop: [number, number]; screenHalf: [number, number];
  /** the steering wheel's centre and its column's rake (degrees from level) */ wheel: V; rake: number;
  /** the driver's hip point (the seat's socket); the passenger's is its mirror */ hip: V; /** the seat back's lean (degrees from upright) */ recline: number;
  /** the cabin's half width at the door cards (the elbow's height), the doors' front and rear edges, the sill's top and the belt line */ half: number; doorX: [number, number]; sillZ: number; beltZ: number;
  /** the tunnel between the seats: its half width and its top */ tunnelHalf: number; tunnelZ: number;
  /** the tunnel's cover where it is not that plain box (docs/systems/117 §26): [x, half width at the floor, half width at its top, its top] by x; between the stations it runs straight, before the first and after the last it keeps their shape */ tunnelAt?: [number, number, number, number][];
  /** the rear wall behind the seats (the back seats' foot) and the shelf's height */ rearX: number; shelfZ: number;
  /** the roof lining's height over the seats and the roof's half width inside */ roofZ: number; roofHalf: number;
  /** the door skin's inside as the card follows it: [z, half width] from the sill up to the belt (none: a card standing
   *  straight at `half`) */ doorIn?: [number, number][];
  /** the screen's foot as it bows across the car: [half width, x] from the centre line out (none: straight at screenFoot's x); the dash's front edge follows it */ cowl?: [number, number][];
  /** how far back the door card's front edge leans at the belt (the door's top starting behind its foot; default 290, the 959's) */ doorLean?: number;
  /** a 2+2's rear seats: the cushions' front and rear (x), the seat backs' top (x, z), the shelf's rear end under the rear screen's foot (x, z) and its half width there */ rear?: { seatX: [number, number]; backTop: [number, number]; shelf: [number, number, number] };
  /** where the rear wheels' wells begin (x) and the cabin's half width between them behind that (none: the cabin keeps `half` to its back) */ wellX?: number; rearHalf?: number }

/** the 959's cabin, fitted to its shell (render/car/p959, docs/systems/109 S5): the screen's foot at x 1440, z 890, its
 *  top at 1983, 1249; the doors 1441..2608 with their skin's inside at 820 mm from the middle up to z 700 and 783 at the
 *  belt (876), the A pillar's foot at x 1660; the sill's top at 427; the floor closed at 118 under the carpet; the rear wells'
 *  inner walls 554 mm from the middle from x 2871; the roof 1281 outside */
export const P959_CABIN: CabinAnchors = { side: 1, floorZ: 175, dashX: 1800, dashTopZ: 852, screenFoot: [1470, 884], screenTop: [1990, 1205], screenHalf: [640, 520], wheel: [2035, 365, 772], rake: 22,
  hip: [2440, 365, 430], recline: 23, half: 790, doorX: [1460, 2590], sillZ: 420, beltZ: 868, tunnelHalf: 100, tunnelZ: 318, rearX: 2960, shelfZ: 640, roofZ: 1232, roofHalf: 560,
  doorIn: [[420, 796], [560, 795], [700, 786], [800, 772], [868, 756]], wellX: 2850, rearHalf: 530,
  // the tunnel (docs/systems/117 §26): the plain one to behind the seats, then the step of the rear bulkhead over the transaxle's nose up to the rear wall
  tunnelAt: [[1800, 100, 82, 318], [2770, 100, 82, 318], [2830, 132, 118, 512], [2960, 132, 118, 512]] };

/** the trim's colours by role */
export interface Trim { name: string; /** the seats' leather and the seats' second tone (bolsters, piping) */ seat: string; seat2: string; /** the dash's pad (top and knee roll) and its face band */ dash: string; face: string; /** door cards, carpet, the tunnel's cover */ door: string; carpet: string; tunnel: string;
  /** the wheel's rim and pad, hard plastics (column, stalks, the binnacle's panel), bright metal (levers, rails) */ wheel: string; plastic: string; metal: string }
export const TRIMS = {
  black: { name: '검정', seat: '#3d3e44', seat2: '#2c2d32', dash: '#35363b', face: '#19191b', door: '#393a40', carpet: '#44454b', tunnel: '#313237', wheel: '#27282c', plastic: '#1e1f22', metal: '#9a9ca0' },
  brown: { name: '갈색', seat: '#7a3b27', seat2: '#63301f', dash: '#6b3322', face: '#222224', door: '#733826', carpet: '#52291d', tunnel: '#5c2d1f', wheel: '#6b3322', plastic: '#1f1f22', metal: '#9a9ca0' },
  tan: { name: '황갈색', seat: '#c08a50', seat2: '#a87540', dash: '#b47e47', face: '#232325', door: '#bb854c', carpet: '#8a6642', tunnel: '#a87540', wheel: '#b47e47', plastic: '#222224', metal: '#9a9ca0' },
} as const satisfies Record<string, Trim>;
export type TrimName = keyof typeof TRIMS;

/** the tunnel's section at x: half its width at the floor, at its top, and its top (the profile's, or the plain box's) */
export function tunnelAt(A: CabinAnchors, x: number): { base: number; top: number; z: number } { const P = A.tunnelAt; if (!P || !P.length) return { base: A.tunnelHalf, top: A.tunnelHalf - 18, z: A.tunnelZ };
  let i = 0; while (i < P.length - 1 && x > P[i + 1]![0]) i++; const a = P[i]!, b = P[Math.min(i + 1, P.length - 1)]!, t = b[0] > a[0] ? Math.min(1, Math.max(0, (x - a[0]) / (b[0] - a[0]))) : 0, l = (k: 1 | 2 | 3) => a[k] + (b[k] - a[k]) * t;
  return { base: l(1), top: l(2), z: l(3) }; }
/** a point lies under the tunnel's cover (within `m` mm of it) */
export function underTunnel(A: CabinAnchors, x: number, y: number, z: number, m = 0): boolean { const T = tunnelAt(A, x); if (z > T.z + m) return false;
  const k = Math.min(1, Math.max(0, (z - A.floorZ) / Math.max(1, T.z - A.floorZ))); return Math.abs(y) < T.base + (T.top - T.base) * k + m; }
