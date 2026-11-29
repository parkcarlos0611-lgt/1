// The N33's own stock parts (docs/systems/117 §18), made one at a time against the blueprint and the photographs
// (docs/reference/bnr33): each a mesh of its own on the fourth shell (render/car/n33/v4.ts), drawn when it is picked
// and left off when it is not. The shell under a part is finished (no hole is cut for it), so a car with a part taken
// off shows clean body colour there. The bumpers, the bonnet, the doors and the boot lid are the shell's own panels
// (taken off by name: render/car/n33/index.ts `off`).
//
//   headLamps  the slanted lamp between the bonnet's edge and the bumper's ledge, round the corner to its tip on the
//              wing: a dark rim, a lens of two facets, the lamp's inside as a picture (render/car/lampart.ts n33Head)
//   grille     the slot between the lamps: a body colour frame, the mesh set back
//   fogLamps   the round amber lamps in the front bumper's pockets
//   tailLamps  two round lamps a side on the tail panel (a bezel, a domed lens), the clear strip under them
//   wing       the stay wing: two swept stays on the deck's corners, the blade between their heads, the lip on the lid
//   mirrors    the door mirrors on the doors' front corners
//   wheels     the 17 inch five twin-spoke wheel
import { CHROME, type Build, type MeshLine, type V } from '../mesh';
import { lampUV } from '../lampart';
import { noseFoot, noseLead, tailX } from './v4';
import type { Frame } from './frame';

export const STOCK_PARTS = ['headLamps', 'grille', 'fogLamps', 'tailLamps', 'wing', 'mirrors', 'wheels'] as const;
export type StockPart = typeof STOCK_PARTS[number];
export type StockPick = StockPart | 'all';
export interface StockHub { o: V; tyreR: number; rimR: number; width: number }
export interface StockDrawn { tris: Record<string, number>; lines: MeshLine[] }

const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: V, b: V): V => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a: V, k: number): V => [a[0] * k, a[1] * k, a[2] * k];
const cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = (a: V) => Math.hypot(a[0], a[1], a[2]), unit = (a: V): V => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix = (a: V, b: V, t: number): V => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
/** a polyline's point at the part t (0..1) of its length */
function along(pts: V[], t: number): V { const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1]! + len(sub(pts[i]!, pts[i - 1]!))); const d = t * cum[cum.length - 1]!; let i = 1; while (i < pts.length - 1 && cum[i]! < d) i++; return mix(pts[i - 1]!, pts[i]!, (d - cum[i - 1]!) / ((cum[i]! - cum[i - 1]!) || 1)); }

/** one side's pen: points as designed (the left half), laid on the frame and mirrored; triangles wound to face out */
interface Pen { s: 1 | -1; tri(a: V, c: V, d: V, uv?: number[]): void; quad(a: V, c: V, d: V, e: V): void }
function pens(b: Build, at: (p: V) => V): Pen[] { return ([1, -1] as const).map(s => { const m = (p: V) => at([p[0], s * p[1], p[2]]);
  const tri = (a: V, c: V, d: V, uv?: number[]) => { if (s > 0) b.tri(m(a), m(c), m(d)); else b.tri(m(a), m(d), m(c)); if (uv) b.art(s > 0 ? uv : [...uv.slice(0, 3), ...uv.slice(6, 9), ...uv.slice(3, 6)]); };
  return { s, tri, quad: (a, c, d, e) => { tri(a, c, d); tri(a, d, e); } }; }); }

// ---------------------------------------------------------------- the head lamps
function headLamps(b: Build, at: (p: V) => V): void { const lead = noseLead(), foot = noseFoot();
  // the outline: its top is the bonnet's edge from the grille's corner and the wing's leading edge to the tip; its foot the bumper's ledge
  const topIn = mix(lead[3]!, lead[4]!, 0.24), up: V[] = [topIn, lead[4]!, ...lead.slice(5, 12)], tip = lead[13]!, footIn = mix(foot[2]!, foot[3]!, 0.34), lo: V[] = [footIn, ...foot.slice(3, 8), mix(foot[7]!, tip, 0.6)];
  const N = 9, U: V[] = [], L: V[] = [], M: V[] = [], U2: V[] = [], L2: V[] = [];
  for (let k = 0; k <= N; k++) { const t = k / N, u = along(up, t), l = along(lo, t); U.push(u); L.push(l); }
  for (let k = 0; k <= N; k++) { const u = U[k]!, l = L[k]!, tan = sub(U[Math.min(N, k + 1)]!, U[Math.max(0, k - 1)]!), out = unit(cross(sub(u, l), tan)), h = len(sub(u, l)), rim = Math.min(6, h * 0.12), bulge = 17 * Math.sin(Math.PI * Math.min(1, k / N * 1.15));
    M.push(add(mix(u, l, 0.5), mul(out, bulge + 3))); U2.push(add(mix(u, l, rim / h), mul(out, 3))); L2.push(add(mix(l, u, rim / h), mul(out, 3))); }
  for (const p of pens(b, at)) { b.name('headLampRim').mat('#232528', 0.3, 'plain');
    for (let k = 0; k < N; k++) { p.quad(U[k]!, U[k + 1]!, U2[k + 1]!, U2[k]!); p.quad(L2[k]!, L2[k + 1]!, L[k + 1]!, L[k]!); }
    p.quad(U[0]!, U2[0]!, L2[0]!, L[0]!); p.quad(U2[N]!, U[N]!, L[N]!, L2[N]!); p.tri(U[N]!, tip, L[N]!);
    // the unit behind the lens (the real lamp's layout, inner end to tip): a dark bucket, the main beam's square chrome
    // bowl, the dipped beam's projector in its square chrome frame, the corner lamp's bright ribbed back with its amber bulb
    const at2 = (t: number, a: number, v: number, d: number): V => { const u = along(U2, t), l = along(L2, t), tn = unit(sub(along(U2, Math.min(1, t + 0.02)), along(U2, Math.max(0, t - 0.02)))), upv = sub(u, l), o = unit(cross(upv, tn)); return add(add(add(mix(l, u, 0.5 + v), mul(tn, a)), mul(o, -d)), [0, 0, 0]); };
    b.name('headLampBucket').mat('#17181a', 0.1, 'plain'); for (let k = 0; k < N; k++) { const t0 = k / N, t1 = (k + 1) / N; p.quad(at2(t0, 0, 0.5, 25), at2(t1, 0, 0.5, k === N - 1 ? 12 : 25), at2(t1, 0, -0.5, k === N - 1 ? 12 : 25), at2(t0, 0, -0.5, 25)); }
    /** a square bowl: its mouth (half sizes a, v as a part of the lamp's height) at depth d0, its back smaller at d1 */
    const bowl = (t: number, a: number, v: number, d0: number, d1: number, k: number): [V[], V[]] => { const c = [[-1, 1], [1, 1], [1, -1], [-1, -1]] as const, F = c.map(([x, y]) => at2(t, x * a, y * v, d0)), B = c.map(([x, y]) => at2(t, x * a * k, y * v * k, d1)); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; p.quad(F[i]!, F[j]!, B[j]!, B[i]!); } return [F, B]; };
    b.name('headLampReflector').mat(...CHROME); const [, RB] = bowl(0.25, 62, 0.36, 4, 23, 0.42), [, PB] = bowl(0.57, 52, 0.36, 4, 20, 0.74);
    b.name('headLampBulb').mat('#fff3cf', 0.9, 'lens'); p.quad(RB[0]!, RB[1]!, RB[2]!, RB[3]!);
    b.name('headLampShroud').mat('#1b1c1e', 0.1, 'plain'); p.quad(PB[0]!, PB[1]!, PB[2]!, PB[3]!);
    b.name('headLampProjector').mat('#b9d3ea', 0.95, 'lens'); { const ctr = at2(0.57, 0, 0, 6), R8 = Array.from({ length: 8 }, (_, i) => { const q = i / 8 * Math.PI * 2; return at2(0.57, Math.cos(q) * 30, Math.sin(q) * 0.3, 16); }); for (let i = 0; i < 8; i++) p.tri(ctr, R8[(i + 1) % 8]!, R8[i]!); }
    b.name('headLampCorner').mat('#dfe3e6', 0.8, 'lens'); for (const [t0, t1] of [[0.72, 0.8], [0.8, 0.88], [0.88, 0.96]] as const) p.quad(at2(t0, 0, 0.4, 18), at2(t1, 0, 0.4, 14), at2(t1, 0, -0.4, 14), at2(t0, 0, -0.4, 18));
    b.name('turnF').mat('#d9861c', 0.6, 'lens'); p.quad(at2(0.8, -12, 0.16, 11), at2(0.8, 12, 0.16, 11), at2(0.8, 12, -0.16, 11), at2(0.8, -12, -0.16, 11));
    // the clear outer lens over it all (drawn see-through, as glass is)
    b.name('headLampLens').mat('#dfe8ee', 0.95, 'glass');
    for (let k = 0; k < N; k++) for (const [A, B] of [[U2, M], [M, L2]] as const) { p.tri(A[k]!, A[k + 1]!, B[k + 1]!); p.tri(A[k]!, B[k + 1]!, B[k]!); } } }

// ---------------------------------------------------------------- the grille
function grille(b: Build, at: (p: V) => V, paint: string): void { const lead = noseLead(), foot = noseFoot();
  // the slot's corners (the left half): on the centre line and at its slanted side, top under the bonnet's edge and foot on the ledge
  const topIn = mix(lead[3]!, lead[4]!, 0.2), T0: V = [lead[0]![0] + 4, 0, lead[0]![2] - 4], T1: V = [topIn[0] + 3, topIn[1] - 4, topIn[2] - 4], F0: V = [foot[0]![0], 0, 590], F1 = mix(foot[2]!, foot[3]!, 0.3);
  const w = 6, d = 42, T0i: V = [T0[0] + 3, 0, T0[2] - w], T1i: V = [T1[0] + 3, T1[1] - w * 2.2, T1[2] - w], F0i: V = [F0[0], 0, F0[2] + 3], F1i: V = [F1[0] - 2, F1[1] - w * 2.2, F1[2] + 3], back = (p: V): V => [p[0] + d, p[1], p[2]];
  for (const p of pens(b, at)) { b.name('grilleFrame').mat(paint, 0.6, 'paint');
    p.quad(T0, T1, T1i, T0i); p.quad(T1, F1, F1i, T1i); p.quad(F1, F0, F0i, F1i);
    p.quad(T0i, T1i, back(T1i), back(T0i)); p.quad(T1i, F1i, back(F1i), back(T1i)); p.quad(F1i, F0i, back(F0i), back(F1i));
    b.name('grille').mat('#17181a', 0.1, 'grille'); p.quad(back(T0i), back(T1i), back(F1i), back(F0i)); } }

// ---------------------------------------------------------------- round lamps
/** a round lamp standing on a face: a bezel and a domed lens with a picture; seg sides */
function roundLamp(b: Build, p: Pen, o: V, n0: V, r: number, o2: { bezel: [string, string]; lens: [string, string, 'tailRings' | 'fogAmber']; h?: number; seg?: number; dome?: number }): void { const n = unit(n0), u = unit(cross([0, 0, 1], n)), v = cross(n, u), SEG = o2.seg ?? 14, h = o2.h ?? 10;
  const ringAt = (rr: number, hh: number): V[] => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * Math.PI * 2; return add(add(add(o, mul(n, hh)), mul(u, Math.cos(a) * rr)), mul(v, Math.sin(a) * rr)); });
  const R0 = ringAt(r, -5), R1 = ringAt(r, h), R2 = ringAt(r * 0.84, h + 2), R3 = ringAt(r * 0.45, h + 2 + (o2.dome ?? 7)), top = add(o, mul(n, h + 2 + (o2.dome ?? 7) * 1.3)), uvAt = (rr: number, i: number) => { const a = i / SEG * Math.PI * 2; return lampUV(o2.lens[2], 0.5 + 0.5 * rr * Math.cos(a), 0.5 - 0.5 * rr * Math.sin(a)); };
  b.name(o2.bezel[0]).mat(o2.bezel[1], 0.4, 'plain'); for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; p.quad(R0[i]!, R0[j]!, R1[j]!, R1[i]!); p.quad(R1[i]!, R1[j]!, R2[j]!, R2[i]!); }
  b.name(o2.lens[0]).mat(o2.lens[1], 0.6, 'lens');
  for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; p.tri(R2[i]!, R2[j]!, R3[j]!, [...uvAt(1, i), ...uvAt(1, i + 1), ...uvAt(0.5, i + 1)]); p.tri(R2[i]!, R3[j]!, R3[i]!, [...uvAt(1, i), ...uvAt(0.5, i + 1), ...uvAt(0.5, i)]); p.tri(R3[i]!, R3[j]!, top, [...uvAt(0.5, i), ...uvAt(0.5, i + 1), ...uvAt(0, 0)]); } }
function fogLamps(b: Build, at: (p: V) => V): void { for (const p of pens(b, at)) roundLamp(b, p, [168, 648, 336], [-1, 0.28, 0], 37, { bezel: ['fogLampRim', '#1b1c1e'], lens: ['turnF', '#d9861c', 'fogAmber'], h: 4, seg: 10 }); }
function tailLamps(b: Build, at: (p: V) => V): void { for (const p of pens(b, at)) {
    for (const y of [432, 602]) { const z = 810, e = 4, n: V = [1, -(tailX(y + e, z) - tailX(y - e, z)) / (2 * e), -(tailX(y, z + e) - tailX(y, z - e)) / (2 * e)]; roundLamp(b, p, [tailX(y, z), y, z], n, 70, { bezel: ['tailLampRim', '#191a1c'], lens: ['tailLamp', '#b3261e', 'tailRings'], h: 2, dome: 4 }); }   // flush in the tail's face: the bezel stands 2 mm, the lens domes 5
    // the clear strip under them (the reversing and the turn lamps), a hand proud of the panel
    b.name('tailStrip').mat('#c9c4c0', 0.6, 'lens'); const ys = [318, 455, 574, 690], q = (y: number, z: number): V => [tailX(y, z) + 5 - (y > 600 ? 22 : 0), y, z];
    for (let i = 0; i + 1 < ys.length; i++) p.quad(q(ys[i]!, 730), q(ys[i]!, 694), q(ys[i + 1]!, 694), q(ys[i + 1]!, 730));
    b.name('tailStripAmber').mat('#d9861c', 0.6, 'lens'); p.quad(add(q(574, 730), [1, 0, 0]), add(q(574, 694), [1, 0, 0]), add(q(690, 694), [3, 0, 0]), add(q(690, 730), [3, 0, 0])); } }

// ---------------------------------------------------------------- the wing
function wing(b: Build, at: (p: V) => V, paint: string): void {
  // a stay in side view (x, z): its foot along the deck's corner, its swept leading edge, its head carrying the blade
  const prof: [number, number][] = [[4095, 1008], [4190, 1040], [4275, 1105], [4330, 1168], [4352, 1204], [4566, 1212], [4560, 1160], [4535, 1075], [4512, 992]], y0 = 574, y1 = 644, lean = (z: number) => (z - 1000) * 0.06;
  for (const p of pens(b, at)) { b.name('wingStay').mat(paint, 0.6, 'paint'); const A = prof.map(([x, z]): V => [x, y0 - lean(z), z]), C = prof.map(([x, z]): V => [x, y1 - lean(z) - (z > 1100 ? 8 : 0), z]), n = prof.length;
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; if (i !== n - 1) p.quad(A[i]!, A[j]!, C[j]!, C[i]!); }
    // each face swollen: a ring set in from the outline and stood out, a point over the middle
    const cen = (Q: V[]) => mul(Q.reduce((q, v) => add(q, v), [0, 0, 0] as V), 1 / n), swell = (Q: V[], dy: number, flip: boolean) => { const c = cen(Q), I = Q.map(q => add(mix(q, c, 0.42), [0, dy, 0])), top = add(c, [0, dy * 1.35, 0]);
      for (let i = 0; i < n; i++) { const j = (i + 1) % n; if (flip) { p.quad(Q[i]!, I[i]!, I[j]!, Q[j]!); p.tri(I[i]!, top, I[j]!); } else { p.quad(Q[i]!, Q[j]!, I[j]!, I[i]!); p.tri(I[i]!, I[j]!, top); } } };
    swell(C, 16, false); swell(A, -12, true); }
  // the blade: a wing section between the stays' heads, its trailing edge raised
  const sec: [number, number][] = [[4320, 1176], [4350, 1198], [4440, 1208], [4545, 1210], [4566, 1222], [4564, 1198], [4440, 1174], [4350, 1166]], ys = [0, 300, 572];
  for (const p of pens(b, at)) { b.name('wingBlade').mat(paint, 0.6, 'paint');
    for (let k = 0; k + 1 < ys.length; k++) for (let i = 0; i < sec.length; i++) { const j = (i + 1) % sec.length, q = (m: number, yy: number): V => [sec[m]![0], yy, sec[m]![1]]; p.quad(q(i, ys[k]!), q(i, ys[k + 1]!), q(j, ys[k + 1]!), q(j, ys[k]!)); } }
  // the lip along the lid's trailing edge, the high stop lamp in its back
  for (const p of pens(b, at)) { b.name('wingLip').mat(paint, 0.6, 'paint'); const L = (y: number, k: number): V => [[4388, 4462, 4496][k]! - 20 * Math.pow(y / 575, 3), y, [1008, 1034, 1003][k]! - 8 * (y / 575) ** 2];
    const yl = [0, 190, 380, 560]; for (let i = 0; i + 1 < yl.length; i++) { p.quad(L(yl[i]!, 0), L(yl[i + 1]!, 0), L(yl[i + 1]!, 1), L(yl[i]!, 1)); p.quad(L(yl[i]!, 1), L(yl[i + 1]!, 1), L(yl[i + 1]!, 2), L(yl[i]!, 2)); }
    p.tri(L(560, 0), L(560, 2), L(560, 1));
    b.name('stopLamp').mat('#b3261e', 0.5, 'lens'); const s = (y: number, z: number): V => { const a = L(y, 1), c = L(y, 2), t = (1034 - 8 * (y / 575) ** 2 - z) / 31; return add(mix(a, c, t), [3, 0, 0]); }; p.quad(s(0, 1026), s(0, 1014), s(170, 1014), s(170, 1026)); } }

// ---------------------------------------------------------------- the door mirrors
function mirrors(b: Build, at: (p: V) => V, paint: string): void { for (const p of pens(b, at)) {
    // the foot on the door's front corner, the housing (a wedge that widens outward, its edges broken), the glass in its back
    const sec = (x0: number, x1: number, y: number, z0: number, z1: number, cut: number): V[] => [[x0 + cut, y, z0], [x1 - cut * 0.4, y, z0], [x1, y, z0 + cut], [x1, y, z1 - cut], [x1 - cut * 0.6, y, z1], [x0 + cut * 1.6, y, z1], [x0, y, z1 - cut * 1.4], [x0, y, z0 + cut]];
    const rings = [sec(1800, 1900, 842, 930, 1008, 16), sec(1792, 1925, 878, 918, 1030, 22), sec(1808, 1936, 968, 922, 1028, 24), sec(1838, 1930, 996, 940, 1012, 20)];
    b.name('mirror').mat(paint, 0.6, 'paint');
    for (let r = 0; r + 1 < rings.length; r++) for (let i = 0; i < 8; i++) { const j = (i + 1) % 8; p.quad(rings[r]![i]!, rings[r + 1]![i]!, rings[r + 1]![j]!, rings[r]![j]!); }
    for (let i = 1; i + 1 < 8; i++) { p.tri(rings[3]![0]!, rings[3]![i]!, rings[3]![i + 1]!); p.tri(rings[0]![0]!, rings[0]![i + 1]!, rings[0]![i]!); }
    b.name('mirrorFoot').mat('#1b1c1e', 0.1, 'plain'); const f0: V[] = [[1745, 806, 922], [1830, 806, 922], [1815, 806, 968], [1772, 806, 950]], f1: V[] = [[1806, 846, 934], [1880, 846, 934], [1880, 846, 990], [1810, 846, 980]];
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; p.quad(f0[i]!, f1[i]!, f1[j]!, f0[j]!); }
    b.name('mirrorGlass').mat('#5d6a74', 0.9, 'glass'); p.quad([1927, 886, 930], [1937, 962, 934], [1937, 962, 1016], [1927, 886, 1018]); } }

// ---------------------------------------------------------------- the wheels
/** the stock wheel: a tyre of square shoulders, the rim's lip and barrel, five spokes each a pair of bars to the hub,
 *  the centre cap and five nuts; behind it a plain disc */
function stockWheel(b: Build, h: StockHub): void { const s = h.o[1] > 0 ? 1 : -1, w = h.width, R = h.tyreR, rim = h.rimR, yo = h.o[1], c: V = [h.o[0], 0, h.o[2]], SEG = 16;
  const ring = (r: number, y: number): V[] => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * Math.PI * 2; return [c[0] + Math.cos(a) * r, y, c[2] + Math.sin(a) * r] as V; });
  const band = (A: V[], B: V[]) => { for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; if (s > 0) b.quad(A[i]!, B[i]!, B[j]!, A[j]!); else b.quad(A[i]!, A[j]!, B[j]!, B[i]!); } };
  const fan = (A: V[], ctr: V) => { for (let i = 0; i < A.length; i++) { const j = (i + 1) % A.length; if (s > 0) b.tri(ctr, A[j]!, A[i]!); else b.tri(ctr, A[i]!, A[j]!); } };
  const y = (d: number) => yo - s * d;   // d mm in from the tyre's outer face
  b.name('tyre').mat('#1c1d1f', 0.05, 'tyre'); const T = [ring(rim + 4, y(4)), ring(R - 26, y(0)), ring(R - 6, y(10)), ring(R, y(30)), ring(R, y(w - 30)), ring(R - 34, y(w))]; for (let k = 0; k + 1 < T.length; k++) band(T[k]!, T[k + 1]!);
  b.name('rim').mat('#c9ccd0', 0.7, 'metal'); band(ring(rim + 4, y(4)), ring(rim - 2, y(2))); band(ring(rim - 2, y(2)), ring(rim - 16, y(14)));
  b.name('rimBarrel').mat('#8f9398', 0.4, 'metal'); band(ring(rim - 16, y(14)), ring(rim - 22, y(w * 0.55)));
  b.name('brakeDisc').mat('#6f7378', 0.3, 'metal'); fan(ring(rim - 48, y(70)), [c[0], y(70), c[2]]);
  // the spokes: each a pair of slim bars from the hub out to the barrel, dished toward the hub
  b.name('spokes').mat('#c9ccd0', 0.7, 'metal'); const pol = (r: number, a: number, d: number): V => [c[0] + Math.cos(a) * r, y(d), c[2] + Math.sin(a) * r], r0 = 50, r1 = rim - 15;
  for (let k = 0; k < 5; k++) for (const side of [-1, 1]) { const a = Math.PI / 2 + k * Math.PI * 2 / 5, a0 = a + side * 0.24, a1 = a + side * 0.088, wd = 0.13, wo = 0.036;
    const P0 = pol(r0, a0 - wd, 36), P1 = pol(r0, a0 + wd, 36), P2 = pol(r1, a1 + wo, 16), P3 = pol(r1, a1 - wo, 16), back = (q: V): V => [q[0], q[1] - s * 20, q[2]];
    const quad = (A: V, B: V, C: V, D: V) => { if (s > 0) b.quad(A, B, C, D); else b.quad(A, D, C, B); };
    quad(P0, P3, P2, P1); quad(P1, P2, back(P2), back(P1)); quad(P3, P0, back(P0), back(P3)); }
  b.name('hub').mat('#b9bcc1', 0.6, 'metal'); { const H1 = ring(56, y(34)); band(ring(62, y(58)), H1); fan(H1, [c[0], y(32), c[2]]); }
  b.name('wheelNut').mat('#55585c', 0.5, 'metal'); for (let k = 0; k < 5; k++) { const a = Math.PI / 2 + (k + 0.5) * Math.PI * 2 / 5, q = (da: number, dr: number) => pol(40 + dr, a + da, 30); if (s > 0) b.quad(q(-0.2, -7), q(-0.2, 7), q(0.2, 7), q(0.2, -7)); else b.quad(q(-0.2, -7), q(0.2, -7), q(0.2, 7), q(-0.2, 7)); }
  b.name('hubCap').mat('#2a2c2f', 0.4, 'plain'); fan(Array.from({ length: 8 }, (_, i) => { const a = i / 8 * Math.PI * 2; return [c[0] + Math.cos(a) * 24, y(29), c[2] + Math.sin(a) * 24] as V; }), [c[0], y(27), c[2]]); }

/** the picked stock parts drawn (docs/systems/117 §18); `off`: shell panels taken off (a lamp in a bumper goes with it) */
export function drawStock(b: Build, pick: readonly StockPick[], paint: string, off: ReadonlySet<string> = new Set(), fr?: Frame, hubs?: readonly StockHub[]): StockDrawn { const at = fr ? fr.at : (p: V) => p, tris: Record<string, number> = {};
  const has = (k: StockPart) => pick.includes('all') || pick.includes(k), count = (k: StockPart, f: () => void) => { if (!has(k)) return; const n0 = b.mark(); f(); tris[k] = (b.mark() - n0) / 9; };
  count('headLamps', () => headLamps(b, at)); count('grille', () => { if (!off.has('bumperF')) grille(b, at, paint); }); count('fogLamps', () => { if (!off.has('bumperF')) fogLamps(b, at); });
  count('tailLamps', () => tailLamps(b, at)); count('wing', () => wing(b, at, paint)); count('mirrors', () => mirrors(b, at, paint));
  count('wheels', () => { for (const h of hubs ?? []) stockWheel(b, h); });
  return { tris, lines: [] }; }
