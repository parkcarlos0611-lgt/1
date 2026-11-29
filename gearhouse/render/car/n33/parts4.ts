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
import type { Build, MeshLine, V } from '../mesh';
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
  for (let k = 0; k <= N; k++) { const u = U[k]!, l = L[k]!, tan = sub(U[Math.min(N, k + 1)]!, U[Math.max(0, k - 1)]!), out = unit(cross(tan, sub(u, l))), h = len(sub(u, l)), rim = Math.min(11, h * 0.2), bulge = 9 * Math.sin(Math.PI * Math.min(1, k / N * 1.15));
    M.push(add(mix(u, l, 0.5), mul(out, bulge + 3))); U2.push(add(mix(u, l, rim / h), mul(out, 3))); L2.push(add(mix(l, u, rim / h), mul(out, 3))); }
  for (const p of pens(b, at)) { b.name('headLampRim').mat('#232528', 0.3, 'plain');
    for (let k = 0; k < N; k++) { p.quad(U[k]!, U[k + 1]!, U2[k + 1]!, U2[k]!); p.quad(L2[k]!, L2[k + 1]!, L[k + 1]!, L[k]!); }
    p.quad(U[0]!, U2[0]!, L2[0]!, L[0]!); p.quad(U2[N]!, U[N]!, L[N]!, L2[N]!); p.tri(U[N]!, tip, L[N]!);
    b.name('headLamp').mat('#aeb6bd', 0.9, 'lens'); const uv = (k: number, v: number) => lampUV('n33Head', k / N, v);
    for (let k = 0; k < N; k++) for (const [A, B, v0, v1] of [[U2, M, 0.06, 0.5], [M, L2, 0.5, 0.94]] as const) {
      p.tri(A[k]!, A[k + 1]!, B[k + 1]!, [...uv(k, v0), ...uv(k + 1, v0), ...uv(k + 1, v1)]); p.tri(A[k]!, B[k + 1]!, B[k]!, [...uv(k, v0), ...uv(k + 1, v1), ...uv(k, v1)]); } } }

// ---------------------------------------------------------------- the grille
function grille(b: Build, at: (p: V) => V, paint: string): void { const lead = noseLead(), foot = noseFoot();
  // the slot's corners (the left half): on the centre line and at its slanted side, top under the bonnet's edge and foot on the ledge
  const topIn = mix(lead[3]!, lead[4]!, 0.2), T0: V = [lead[0]![0] + 4, 0, lead[0]![2] - 4], T1: V = [topIn[0] + 3, topIn[1] - 4, topIn[2] - 4], F0: V = [foot[0]![0], 0, 590], F1 = mix(foot[2]!, foot[3]!, 0.3);
  const w = 15, d = 26, T0i: V = [T0[0] + 3, 0, T0[2] - w], T1i: V = [T1[0] + 3, T1[1] - w * 1.25, T1[2] - w], F0i: V = [F0[0], 0, F0[2] + 10], F1i: V = [F1[0] - 2, F1[1] - w * 1.1, F1[2] + 10], back = (p: V): V => [p[0] + d, p[1], p[2]];
  for (const p of pens(b, at)) { b.name('grilleFrame').mat(paint, 0.6, 'paint');
    p.quad(T0, T1, T1i, T0i); p.quad(T1, F1, F1i, T1i); p.quad(F1, F0, F0i, F1i);
    p.quad(T0i, T1i, back(T1i), back(T0i)); p.quad(T1i, F1i, back(F1i), back(T1i)); p.quad(F1i, F0i, back(F0i), back(F1i));
    b.name('grille').mat('#17181a', 0.1, 'grille'); p.quad(back(T0i), back(T1i), back(F1i), back(F0i)); } }

// ---------------------------------------------------------------- round lamps
/** a round lamp standing on a face: a bezel and a domed lens with a picture; seg sides */
function roundLamp(b: Build, p: Pen, o: V, n0: V, r: number, o2: { bezel: [string, string]; lens: [string, string, 'tailRings' | 'fogAmber']; h?: number; seg?: number }): void { const n = unit(n0), u = unit(cross([0, 0, 1], n)), v = cross(n, u), SEG = o2.seg ?? 14, h = o2.h ?? 10;
  const ringAt = (rr: number, hh: number): V[] => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * Math.PI * 2; return add(add(add(o, mul(n, hh)), mul(u, Math.cos(a) * rr)), mul(v, Math.sin(a) * rr)); });
  const R0 = ringAt(r, -5), R1 = ringAt(r, h), R2 = ringAt(r * 0.84, h + 2), R3 = ringAt(r * 0.45, h + 9), top = add(o, mul(n, h + 11)), uvAt = (rr: number, i: number) => { const a = i / SEG * Math.PI * 2; return lampUV(o2.lens[2], 0.5 + 0.5 * rr * Math.cos(a), 0.5 - 0.5 * rr * Math.sin(a)); };
  b.name(o2.bezel[0]).mat(o2.bezel[1], 0.4, 'plain'); for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; p.quad(R0[i]!, R0[j]!, R1[j]!, R1[i]!); p.quad(R1[i]!, R1[j]!, R2[j]!, R2[i]!); }
  b.name(o2.lens[0]).mat(o2.lens[1], 0.6, 'lens');
  for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; p.tri(R2[i]!, R2[j]!, R3[j]!, [...uvAt(1, i), ...uvAt(1, i + 1), ...uvAt(0.5, i + 1)]); p.tri(R2[i]!, R3[j]!, R3[i]!, [...uvAt(1, i), ...uvAt(0.5, i + 1), ...uvAt(0.5, i)]); p.tri(R3[i]!, R3[j]!, top, [...uvAt(0.5, i), ...uvAt(0.5, i + 1), ...uvAt(0, 0)]); } }
function fogLamps(b: Build, at: (p: V) => V): void { for (const p of pens(b, at)) roundLamp(b, p, [168, 648, 336], [-1, 0.28, 0], 37, { bezel: ['fogLampRim', '#1b1c1e'], lens: ['turnF', '#d9861c', 'fogAmber'], h: 4, seg: 10 }); }
function tailLamps(b: Build, at: (p: V) => V): void { for (const p of pens(b, at)) {
    for (const y of [432, 602]) { const z = 810, e = 4, n: V = [1, -(tailX(y + e, z) - tailX(y - e, z)) / (2 * e), -(tailX(y, z + e) - tailX(y, z - e)) / (2 * e)]; roundLamp(b, p, [tailX(y, z), y, z], n, 70, { bezel: ['tailLampRim', '#191a1c'], lens: ['tailLamp', '#b3261e', 'tailRings'] }); }
    // the clear strip under them (the reversing and the turn lamps), a hand proud of the panel
    b.name('tailStrip').mat('#c9c4c0', 0.6, 'lens'); const ys = [318, 455, 574, 690], q = (y: number, z: number): V => [tailX(y, z) + 5 - (y > 600 ? 22 : 0), y, z];
    for (let i = 0; i + 1 < ys.length; i++) p.quad(q(ys[i]!, 722), q(ys[i]!, 694), q(ys[i + 1]!, 694), q(ys[i + 1]!, 722));
    b.name('tailStripAmber').mat('#d9861c', 0.6, 'lens'); p.quad(add(q(574, 722), [1, 0, 0]), add(q(574, 694), [1, 0, 0]), add(q(690, 694), [3, 0, 0]), add(q(690, 722), [3, 0, 0])); } }

// ---------------------------------------------------------------- the wing
function wing(b: Build, at: (p: V) => V, paint: string): void {
  // a stay in side view (x, z): its foot along the deck's corner, its swept leading edge, its head carrying the blade
  const prof: [number, number][] = [[4095, 1008], [4190, 1040], [4275, 1105], [4330, 1168], [4352, 1204], [4566, 1212], [4560, 1160], [4535, 1075], [4512, 992]], y0 = 598, y1 = 640, lean = (z: number) => (z - 1000) * 0.06;
  for (const p of pens(b, at)) { b.name('wingStay').mat(paint, 0.6, 'paint'); const A = prof.map(([x, z]): V => [x, y0 - lean(z), z]), C = prof.map(([x, z]): V => [x, y1 - lean(z) - (z > 1100 ? 8 : 0), z]), n = prof.length;
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; if (i !== n - 1) p.quad(A[i]!, A[j]!, C[j]!, C[i]!); }
    for (let i = 1; i + 1 < n; i++) { p.tri(C[0]!, C[i]!, C[i + 1]!); p.tri(A[0]!, A[i + 1]!, A[i]!); } }
  // the blade: a wing section between the stays' heads, its trailing edge raised
  const sec: [number, number][] = [[4322, 1172], [4350, 1188], [4440, 1198], [4562, 1206], [4560, 1196], [4440, 1178], [4350, 1166]], ys = [0, 300, 592];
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
function stockWheel(b: Build, h: StockHub): void { const s = h.o[1] > 0 ? 1 : -1, w = h.width, R = h.tyreR, rim = h.rimR, yo = h.o[1], yi = yo - s * w, c: V = [h.o[0], 0, h.o[2]], SEG = 20;
  const ring = (r: number, y: number): V[] => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * Math.PI * 2; return [c[0] + Math.cos(a) * r, y, c[2] + Math.sin(a) * r] as V; });
  const band = (A: V[], B: V[]) => { for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; if (s > 0) b.quad(A[i]!, B[i]!, B[j]!, A[j]!); else b.quad(A[i]!, A[j]!, B[j]!, B[i]!); } };
  const y = (d: number) => yo - s * d;   // d mm in from the tyre's outer face
  b.name('tyre').mat('#1c1d1f', 0.05, 'tyre'); const T = [ring(rim + 4, y(4)), ring(R - 26, y(0)), ring(R - 6, y(10)), ring(R, y(30)), ring(R, y(w - 30)), ring(R - 6, y(w - 10)), ring(R - 26, y(w)), ring(rim + 4, y(w - 4))]; for (let k = 0; k + 1 < T.length; k++) band(T[k]!, T[k + 1]!);
  b.name('rim').mat('#c9ccd0', 0.7, 'metal'); band(ring(rim + 4, y(4)), ring(rim - 2, y(2))); band(ring(rim - 2, y(2)), ring(rim - 16, y(14)));
  b.name('rimBarrel').mat('#8f9398', 0.4, 'metal'); band(ring(rim - 16, y(14)), ring(rim - 22, y(w * 0.55)));
  b.name('brakeDisc').mat('#6f7378', 0.3, 'metal'); { const D = ring(rim - 48, y(70)), ctr: V = [c[0], y(70), c[2]]; for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; if (s > 0) b.tri(ctr, D[j]!, D[i]!); else b.tri(ctr, D[i]!, D[j]!); } }
  // the spokes: each a pair of bars from the hub out to the barrel, dished toward the hub
  b.name('spokes').mat('#c9ccd0', 0.7, 'metal'); const pol = (r: number, a: number, d: number): V => [c[0] + Math.cos(a) * r, y(d), c[2] + Math.sin(a) * r], r0 = 46, r1 = rim - 15;
  for (let k = 0; k < 5; k++) for (const side of [-1, 1]) { const a = Math.PI / 2 + k * Math.PI * 2 / 5, a0 = a + side * 0.30, a1 = a + side * 0.105, wd = 0.085, wo = 0.052;
    const P0 = pol(r0, a0 - wd * 2.2, 34), P1 = pol(r0, a0 + wd * 2.2, 34), P2 = pol(r1, a1 + wo, 16), P3 = pol(r1, a1 - wo, 16), back = (q: V): V => [q[0], q[1] - s * 22, q[2]];
    const quad = (A: V, B: V, C: V, D: V) => { if (s > 0) b.quad(A, B, C, D); else b.quad(A, D, C, B); };
    quad(P0, P3, P2, P1); quad(P1, P2, back(P2), back(P1)); quad(P3, P0, back(P0), back(P3)); }
  b.name('hub').mat('#b9bcc1', 0.6, 'metal'); { const H0 = ring(62, y(36)), H1 = ring(56, y(30)), ctr: V = [c[0], y(28), c[2]]; band(ring(62, y(60)), H0); band(H0, H1); for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; if (s > 0) b.tri(ctr, H1[j]!, H1[i]!); else b.tri(ctr, H1[i]!, H1[j]!); } }
  b.name('hubCap').mat('#2a2c2f', 0.4, 'plain'); { const n = 8, K = Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2; return [c[0] + Math.cos(a) * 26, y(26), c[2] + Math.sin(a) * 26] as V; }), ctr: V = [c[0], y(24), c[2]]; for (let i = 0; i < n; i++) { const j = (i + 1) % n; if (s > 0) b.tri(ctr, K[j]!, K[i]!); else b.tri(ctr, K[i]!, K[j]!); } } }

/** the picked stock parts drawn (docs/systems/117 §18); `off`: shell panels taken off (a lamp in a bumper goes with it) */
export function drawStock(b: Build, pick: readonly StockPick[], paint: string, off: ReadonlySet<string> = new Set(), fr?: Frame, hubs?: readonly StockHub[]): StockDrawn { const at = fr ? fr.at : (p: V) => p, tris: Record<string, number> = {};
  const has = (k: StockPart) => pick.includes('all') || pick.includes(k), count = (k: StockPart, f: () => void) => { if (!has(k)) return; const n0 = b.mark(); f(); tris[k] = (b.mark() - n0) / 9; };
  count('headLamps', () => headLamps(b, at)); count('grille', () => { if (!off.has('bumperF')) grille(b, at, paint); }); count('fogLamps', () => { if (!off.has('bumperF')) fogLamps(b, at); });
  count('tailLamps', () => tailLamps(b, at)); count('wing', () => wing(b, at, paint)); count('mirrors', () => mirrors(b, at, paint));
  count('wheels', () => { for (const h of hubs ?? []) stockWheel(b, h); });
  return { tris, lines: [] }; }
