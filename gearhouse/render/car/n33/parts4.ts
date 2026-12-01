// The N33's own stock parts (docs/systems/117 §18), made one at a time against the blueprint and the photographs
// (docs/reference/bnr33): each a mesh of its own on the fourth shell (render/car/n33/v4.ts), drawn when it is picked
// and left off when it is not. The shell under a part is finished (no hole is cut for it), so a car with a part taken
// off shows clean body colour there. The bumpers, the bonnet, the doors and the boot lid are the shell's own panels
// (taken off by name: render/car/n33/index.ts `off`).
//
//   headLamps  the slanted lamp between the bonnet's edge and the bumper's ledge, round the corner to its tip on the
//              wing: a dark rim, a flat lens band, the lamp's inside as a picture (render/car/lampart.ts n33Head)
//   grille     the slot between the lamps: a body colour frame, the mesh set back
//   fogLamps   the round amber lamps in the front bumper's pockets
//   tailLamps  two round lamps a side on the tail panel (a bezel, a flat lens disc with a picture), the clear strip under them
//   wing       the stay wing: two swept stays on the deck's corners, the blade between their heads, the lip on the lid
//   mirrors    the door mirrors on the doors' front corners
//   wheels     the 17 inch five twin-spoke wheel
import { CHROME, type Build, type MeshLine, type V } from '../mesh';
import { lampUV } from '../lampart';
import { ATLAS_CELLS } from '../../live/style';
import { mainPoint, noseFoot, noseLead, noseSecond, tailSkin } from './v4';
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

/** a point's place along a polyline in plan (x, y), as the part 0..1 of the polyline's length nearest to it */
function planT(pts: V[], q: V): number { const L: number[] = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1]! + Math.hypot(pts[i]![0] - pts[i - 1]![0], pts[i]![1] - pts[i - 1]![1])); let best = 0, bd = Infinity;
  for (let i = 1; i < pts.length; i++) { const a = pts[i - 1]!, c = pts[i]!, ex = c[0] - a[0], ey = c[1] - a[1], l2 = ex * ex + ey * ey || 1, t = Math.max(0, Math.min(1, ((q[0] - a[0]) * ex + (q[1] - a[1]) * ey) / l2)), d = Math.hypot(q[0] - a[0] - ex * t, q[1] - a[1] - ey * t); if (d < bd) { bd = d; best = (L[i - 1]! + t * (L[i]! - L[i - 1]!)) / L[L.length - 1]!; } }
  return best; }
/** one side's pen: points as designed (the left half), laid on the frame and mirrored; triangles wound to face out */
interface Pen { s: 1 | -1; tri(a: V, c: V, d: V, uv?: number[]): void; quad(a: V, c: V, d: V, e: V): void }
function pens(b: Build, at: (p: V) => V): Pen[] { return ([1, -1] as const).map(s => { const m = (p: V) => at([p[0], s * p[1], p[2]]);
  const tri = (a: V, c: V, d: V, uv?: number[]) => { if (s > 0) b.tri(m(a), m(c), m(d)); else b.tri(m(a), m(d), m(c)); if (uv) b.art(s > 0 ? uv : [...uv.slice(0, 3), ...uv.slice(6, 9), ...uv.slice(3, 6)]); };
  return { s, tri, quad: (a, c, d, e) => { tri(a, c, d); tri(a, d, e); } }; }); }

// ---------------------------------------------------------------- the head lamps
function headLamps(b: Build, at: (p: V) => V, paint: string): void { const lead = noseLead(), second = noseSecond(), foot = noseFoot();
  // the outline, traced on the museum car's photograph through its camera: its foot is the bumper's ledge; its top is the
  // bonnet's edge from the grille's corner and the wing's leading edge, and over its inner and middle sections the lens
  // stands a little up the bonnet's front (the real lens is some 10 mm taller there than the gap); its outer end is blunt
  // and round, short of the wing's point (the point itself is body colour)
  const cut = (l: V[]) => [mix(l[3]!, l[4]!, 0.24), l[4]!, ...l.slice(5, 12)], up = cut(lead), up1 = cut(second), tip = lead[13]!, footIn = mix(foot[2]!, foot[3]!, 0.34), lo: V[] = [footIn, ...foot.slice(3, 8), mix(foot[7]!, tip, 0.6)];
  const N = 9, END = 0.87, U: V[] = [], L: V[] = [], U2: V[] = [], L2: V[] = [], sm = (a: number, c: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (c - a))); return t * t * (3 - 2 * t); };
  for (let k = 0; k <= N; k++) { const t = k / N * END, u = along(up, t), l = along(lo, t), rise = 10 * sm(0, 0.12, t) * (1 - sm(0.5, 0.8, t)), d = unit(sub(along(up1, t), u)); U.push(add(add(u, mul(d, rise / Math.max(0.3, d[2]))), mul([-0.5, 0, 0.85], rise * 0.3))); L.push(l); }   // (a little off the bonnet's skin where it stands on it)
  // the lens: one flat band from edge to edge, 3 mm proud, inside a thin dark rim; the end rounded by two more points
  for (let k = 0; k <= N; k++) { const u = U[k]!, l = L[k]!, tan = sub(U[Math.min(N, k + 1)]!, U[Math.max(0, k - 1)]!), out = unit(cross(sub(u, l), tan)), h = len(sub(u, l)), rim = Math.min(4, h * 0.1);
    U2.push(add(mix(u, l, rim / h), mul(out, 3))); L2.push(add(mix(l, u, rim / h), mul(out, 3))); }
  const tanE = unit(sub(U[N]!, U[N - 1]!)), hE = len(sub(U[N]!, L[N]!)), E = (v: number, a: number, k = 1): V => add(mix(L[N]!, U[N]!, v), mul(tanE, a * hE * k)), endO = [E(0.82, 0.2), E(0.5, 0.3), E(0.18, 0.2)], outE = unit(cross(sub(U[N]!, L[N]!), tanE)), endI = [0.8, 0.5, 0.2].map((v, i) => add(E(v, [0.16, 0.25, 0.16][i]!), mul(outE, 3)));
  for (const p of pens(b, at)) { b.name('headLampRim').mat('#232528', 0.3, 'plain');
    for (let k = 0; k < N; k++) { p.quad(U[k]!, U[k + 1]!, U2[k + 1]!, U2[k]!); p.quad(L2[k]!, L2[k + 1]!, L[k + 1]!, L[k]!); }
    p.quad(U[0]!, U2[0]!, L2[0]!, L[0]!);
    { const O = [U[N]!, ...endO, L[N]!], I = [U2[N]!, ...endI, L2[N]!]; for (let q = 0; q + 1 < O.length; q++) p.quad(I[q]!, O[q]!, O[q + 1]!, I[q + 1]!); }
    // the wing's point beyond the lamp's end: body colour, flush with the gap's mouth
    b.name('headLampTip').mat(paint, 0.6, 'paint'); { const lt = along(lo, 1), top = along(up, 1); p.quad(U[N]!, top, endO[1]!, endO[0]!); p.tri(endO[1]!, top, tip); p.quad(endO[1]!, lt, L[N]!, endO[2]!); p.tri(endO[1]!, tip, lt); }
    // what is behind the lens is a picture on it (render/car/lampart.ts n33Head; docs/decisions 2026-11-29)
    // The picture stands upright on the lens: a point's place along it is its place along the lamp's foot in plan (the
    // lamp leans back and its inner end is slanted, so laid by the strips' own stations the sections leaned with them)
    b.name('headLampLens').mat('#c9cdd2', 0.8, 'lens'); const uv = (q: V, y: number) => lampUV('n33Head', Math.min(0.99, planT(lo, q) / END * N / (N + 0.5)), y);
    for (let k = 0; k < N; k++) { p.tri(U2[k]!, U2[k + 1]!, L2[k + 1]!, [...uv(U2[k]!, 0), ...uv(U2[k + 1]!, 0), ...uv(L2[k + 1]!, 1)]); p.tri(U2[k]!, L2[k + 1]!, L2[k]!, [...uv(U2[k]!, 0), ...uv(L2[k + 1]!, 1), ...uv(L2[k]!, 1)]); }
    { const I = [U2[N]!, ...endI, L2[N]!], vs = [0, 0.2, 0.5, 0.8, 1]; for (let q = 1; q + 1 < I.length; q++) p.tri(I[0]!, I[q]!, I[q + 1]!, [...uv(I[0]!, vs[0]!), ...uv(I[q]!, vs[q]!), ...uv(I[q + 1]!, vs[q + 1]!)]); } } }

// ---------------------------------------------------------------- the grille
function grille(b: Build, at: (p: V) => V, paint: string): void { const lead = noseLead(), foot = noseFoot();
  // the slot's corners (the left half): on the centre line and at its slanted side, top under the bonnet's edge and foot on the ledge
  const topIn = mix(lead[3]!, lead[4]!, 0.2), T0: V = [lead[0]![0] + 4, 0, lead[0]![2] - 2], T1: V = [topIn[0] + 3, topIn[1] - 4, topIn[2] - 2], F0: V = [foot[0]![0], 0, 590], F1 = mix(foot[2]!, foot[3]!, 0.3);
  // the body colour surround as the photographs have it: a thin bar under the bonnet's edge, a broad slanted pillar at
  // each side, a low sill sloping far back from the ledge (the mesh stands deep in the nose at its foot: from
  // above, as the museum car is seen, the sill is nearly as tall as the mesh; straight on it is a thin strip). Its opening,
  // read off the two straight-on sources (the red car's photograph and the blueprint's front view agree: docs/systems/117
  // §23): a trapezoid 596 mm wide at its top and 510 at its foot, 85 mm tall, its lower corners cut
  const top = 3, pil = 42, sill = 16, deep = 75, d = 30, cut = 8, T0i: V = [T0[0] + 3, 0, T0[2] - top], T1i: V = [T1[0] + 3 - pil * 0.25, T1[1] - pil, T1[2] - top], F0i: V = [F0[0] + deep, 0, F0[2] + sill], F1i: V = [F1[0] + deep - pil * 0.3, F1[1] - pil, F1[2] + sill], back = (p: V, k = p[2] > 650 ? d : p[2] > 612 ? 12 : 4): V => [p[0] + k, p[1], p[2]];
  const C1 = mix(F1i, T1i, cut / len(sub(T1i, F1i))), C2 = mix(F1i, F0i, cut / len(sub(F0i, F1i)));
  // each named once, both sides in it: the halves meet on the centre line as one part (no line is drawn between them)
  const P = pens(b, at); b.name('grilleFrame').mat(paint, 0.6, 'paint');
  for (const p of P) { p.quad(T0, T1, T1i, T0i); p.quad(T1, F1, C1, T1i); p.tri(F1, C2, C1); p.quad(F1, F0, F0i, C2);
    for (const [u, v] of [[T0i, T1i], [T1i, C1], [C1, C2], [C2, F0i]] as [V, V][]) p.quad(u, v, back(v), back(u)); }
  // the mesh in diamonds, as the real grille's is (the atlas's mesh cell laid at 45 degrees: two numbers a corner, then
  // the cell): a panel each side of the middle's blank slot
  const y0 = 50, Tm = mix(T0i, T1i, y0 / T1i[1]), Bm = mix(F0i, F1i, y0 / F1i[1]), cell = ATLAS_CELLS.indexOf('grille') + 1, guv = (q: V) => [(q[1] + q[2]) / 64, (q[1] - q[2]) / 64, cell], MQ = [Tm, T1i, C1, C2, Bm].map(q => back(q));
  b.name('grille').mat('#17181a', 0.1, 'grille'); for (const p of P) for (let q = 1; q + 1 < MQ.length; q++) p.tri(MQ[0]!, MQ[q]!, MQ[q + 1]!, [...guv(MQ[0]!), ...guv(MQ[q]!), ...guv(MQ[q + 1]!)]);
  // the middle's slot (the real car's emblem stands there; ours is left plain for the crest): a dark plate a little before the mesh
  b.name('grilleMount').mat('#1d1e21', 0.2, 'plain'); for (const p of P) { const fw = (q: V): V => { const k = back(q); return [k[0] - 6, k[1], k[2]]; }; p.quad(fw(T0i), fw(Tm), fw(Bm), fw(F0i)); p.quad(fw(Tm), back(Tm), back(Bm), fw(Bm)); } }

// ---------------------------------------------------------------- round lamps
/** a round lamp on a face (docs/decisions 2026-11-29): a dark bezel ring and a flat lens disc with a picture; seg sides */
function roundLamp(b: Build, p: Pen, o: V, n0: V, r: number, o2: { bezel: [string, string]; lens: [string, string, 'tailRings' | 'fogAmber']; h?: number; seg?: number }): void { const n = unit(n0), u = unit(cross([0, 0, 1], n)), v = cross(n, u), SEG = o2.seg ?? 12, h = o2.h ?? 4;
  const ringAt = (rr: number, hh: number): V[] => Array.from({ length: SEG }, (_, i) => { const a = i / SEG * Math.PI * 2; return add(add(add(o, mul(n, hh)), mul(u, Math.cos(a) * rr)), mul(v, Math.sin(a) * rr)); });
  const R0 = ringAt(r, -8), R1 = ringAt(r * 0.9, h), top = add(o, mul(n, h)), uvAt = (rr: number, i: number) => { const a = i / SEG * Math.PI * 2; return lampUV(o2.lens[2], 0.5 + 0.5 * rr * Math.cos(a), 0.5 - 0.5 * rr * Math.sin(a)); };
  b.name(o2.bezel[0]).mat(o2.bezel[1], 0.4, 'plain'); for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; p.quad(R0[i]!, R0[j]!, R1[j]!, R1[i]!); }
  b.name(o2.lens[0]).mat(o2.lens[1], 0.6, 'lens');
  for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG; p.tri(R1[i]!, R1[j]!, top, [...uvAt(1, i), ...uvAt(1, i + 1), ...uvAt(0, 0)]); } }
function fogLamps(b: Build, at: (p: V) => V): void { for (const p of pens(b, at)) roundLamp(b, p, [212, 690, 366], [-1, 0.35, 0], 32, { bezel: ['fogLampRim', '#1b1c1e'], lens: ['turnF', '#d9861c', 'fogAmber'], h: 3, seg: 10 }); }
function tailLamps(b: Build, at: (p: V) => V, paint: string, lid = true): void { const P = pens(b, at);
  for (const p of P) {
    // each a disc on the panel's mean plane where it stands (v4.ts tailSkin: the outer one reaches the start of the corner's radius), 6 mm proud
    for (const y of [432, 602]) { const z = 810, e = 55, s = (dy: number, dz: number) => tailSkin(y + dy, z + dz), n = unit(cross(sub(s(0, e), s(0, -e)), sub(s(-e, 0), s(e, 0)))), o = mul(add(add(s(e, 0), s(-e, 0)), add(s(0, e), s(0, -e))), 0.25);
      roundLamp(b, p, o, n[0] < 0 ? mul(n, -1) : n, 80, { bezel: ['tailLampRim', '#191a1c'], lens: ['tailLamp', '#b3261e', 'tailRings'], h: 6, seg: 16 }); }   // radius 80: the blue car's photograph through its camera (the two nearly touch; the blueprint's 70 is the lens alone)
    // the clear strip under them (the reversing and the turn lamps), a hand proud of the panel, from the lid's edge round
    // the corner to the housing's outer end (the tail lamp close-up; the blueprint's rear view); its outer part amber
    const W = [301, 455, 574, 650, 742], q = (w: number, z: number): V => { const g = tailSkin(w, z), g2 = tailSkin(w + 6, z), g0 = tailSkin(w - 6, z), nn = unit(cross([0, 0, 1], sub(g2, g0))); return add(g, mul(nn[0] < 0 ? mul(nn, -1) : nn, 5)); };
    for (let i = 0; i + 1 < W.length; i++) { if (i === 0) b.name('reverseLamp').mat('#c9c4c0', 0.6, 'plain'); if (i === 2) b.name('turnR').mat('#d9861c', 0.6, 'lens'); p.quad(q(W[i]!, 730), q(W[i]!, 694), q(W[i + 1]!, 694), q(W[i + 1]!, 730)); } }
  // the garnish across the lid between the strips (the real one carries the model's name: left blank), body colour, one part
  if (lid) b.name('tailGarnish').mat(paint, 0.6, 'paint'); if (lid) for (const p of P) { const g = (y: number, z: number): V => { const t = tailSkin(y, z); return [t[0] + 4, y, z]; }, ys = [0, 150, 301]; for (let i = 0; i + 1 < ys.length; i++) p.quad(g(ys[i]!, 730), g(ys[i]!, 694), g(ys[i + 1]!, 694), g(ys[i + 1]!, 730)); } }

// ---------------------------------------------------------------- the wing
/** the deck's and the rear wing's shoulder's height at a place (the shell's own points behind the back window's foot: rows 37 .. 42, columns 4 .. 9) */
function deckZ(x: number, y: number): number { const rows = [37, 38, 39, 40, 41, 42].map(i => { const P = [4, 5, 6, 7, 8, 9].map(j => mainPoint(i, j)!); let q = 0; while (q < P.length - 2 && y > P[q + 1]![1]) q++; const t = Math.max(-0.3, Math.min(1.3, (y - P[q]![1]) / ((P[q + 1]![1] - P[q]![1]) || 1))); return mix(P[q]!, P[q + 1]!, t); });
  let i = 0; while (i < rows.length - 2 && x > rows[i + 1]![0]) i++; const t = Math.max(-0.3, Math.min(1.3, (x - rows[i]![0]) / ((rows[i + 1]![0] - rows[i]![0]) || 1))); return rows[i]![2] + (rows[i + 1]![2] - rows[i]![2]) * t; }
function wing(b: Build, at: (p: V) => V, paint: string): void {
  // a stay (docs/systems/117 §22): a swollen form grown out of the deck's corner. Its outline in side view is the
  // blueprint's (the swept leading edge from the deck at x 4100 up to the head, the trailing edge leaning back from the
  // tail's corner, the top rising to the rear); across, the blueprint's rear view and the blue car's photograph: broad
  // where it flares into the deck and the wing's shoulder, a full belly, thin at the head. Levels from the foot (sunk in
  // the body) up: [front x, rear x, inner y, outer y, height at its front, at its rear]
  const LV: number[][] = [[4082, 4510, 546, 708, 968, 925], [4122, 4520, 556, 670, 1050, 1045], [4218, 4538, 567, 634, 1108, 1108], [4284, 4551, 577, 613, 1150, 1170], [4304, 4548, 584, 605, 1173, 1196]];
  const ringOf = ([xf, xr, yi, yo, zf, zr]: number[]): V[] => { const a = (xr! - xf!) * 0.16, ym = (yi! + yo!) / 2, xm = (xf! + xr!) / 2, z = (x: number, y: number) => zf! + (zr! - zf!) * (x - xf!) / (xr! - xf!) + 0 * y, k = 0.72;
    return ([[xf!, ym], [xf! + a, ym + (yo! - ym) * k], [xm, yo!], [xr! - a, ym + (yo! - ym) * k], [xr!, ym], [xr! - a, ym - (ym - yi!) * k], [xm, yi!], [xf! + a, ym - (ym - yi!) * k]] as [number, number][]).map(([x, y]): V => [x, y, zf! < 1000 ? deckZ(x, y) - 5 : z(x, y)]); };
  for (const p of pens(b, at)) { b.name('wingStay').mat(paint, 0.6, 'paint'); const R = LV.map(ringOf), n = 8;
    for (let l = 0; l + 1 < R.length; l++) for (let i = 0; i < n; i++) { const j = (i + 1) % n; p.quad(R[l]![i]!, R[l + 1]![i]!, R[l + 1]![j]!, R[l]![j]!); }
    // the head: a round ridge along the top (the end lip standing over the blade)
    const T = R[R.length - 1]!, rid = (i: number, j: number): V => { const m = mix(T[i]!, T[j]!, 0.5); return [m[0], m[1], m[2] + 9]; }, r0 = rid(1, 7), r1 = rid(2, 6), r2 = rid(3, 5);
    p.tri(T[0]!, T[1]!, r0); p.tri(T[0]!, r0, T[7]!); p.quad(T[1]!, T[2]!, r1, r0); p.quad(r0, r1, T[6]!, T[7]!); p.quad(T[2]!, T[3]!, r2, r1); p.quad(r1, r2, T[5]!, T[6]!); p.tri(T[3]!, T[4]!, r2); p.tri(r2, T[4]!, T[5]!); }
  // the blade: a thick aerofoil between the stays' heads (its section from the blueprint's side view), under their tops
  const sec: [number, number][] = [[4322, 1148], [4342, 1164], [4420, 1174], [4500, 1179], [4546, 1181], [4547, 1168], [4480, 1147], [4385, 1134], [4338, 1136]], ys = [0, 300, 586];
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
  count('headLamps', () => headLamps(b, at, paint)); count('grille', () => { if (!off.has('bumperF')) grille(b, at, paint); }); count('fogLamps', () => { if (!off.has('bumperF')) fogLamps(b, at); });
  count('tailLamps', () => tailLamps(b, at, paint, !off.has('bootLid'))); count('wing', () => wing(b, at, paint)); count('mirrors', () => mirrors(b, at, paint));
  count('wheels', () => { for (const h of hubs ?? []) stockWheel(b, h); });
  return { tris, lines: [] }; }
