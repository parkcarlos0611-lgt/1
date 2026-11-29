// The large saloon's stock parts (docs/systems/119 K1, K3), each read off the photographs and the line drawing
// (docs/reference/kremlin) and laid on the shell's own surface: a part's outline is given in the car's axes and each of
// its points is dropped on the skin along the line from the car's long axis out through it, so a part follows the
// lump when its dimensions stretch the cage. In the drift style (docs/systems/108 §2.3) a lamp is a rim and a lens of
// geometry with its inside a picture (render/car/lampart.ts), a grille is bars over a dark floor, and nothing cuts the
// shell: behind every part the body's skin is whole, so no lamp shows through to the inside.
// The two trims (차르: the formal one; 올림픽: the sporting one) differ in the grille, the front bumper's openings, the
// tail lamps' glass and the wheels; the head lamps, the mirrors, the handles and the lid's garnish are common.
import { CHROME, type Build, type V } from '../mesh';
import type { Skin } from '../skin';
import { lampUV, type LampArt } from '../lampart';
import type { Frame } from '../frame';

export type Trim = 'tsar' | 'olympic';
const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: V, b: V, k = 1): V => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a: V): V => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix = (a: V, b: V, t: number): V => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

/** a point on the skin with the way out of it there */
interface On { p: V; n: V }
/** what lays parts on one side of a lump: `s` 1 the left (y > 0), -1 the right (the outlines are the left's, mirrored) */
export interface Layer { b: Build; skin: Skin; f: Frame; s: 1 | -1 }
const side = (L: Layer, p: V): V => [p[0], p[1] * L.s, p[2]];
/** a point of the car (its own, unstretched axes; the left side's) dropped on the skin: along the line from the axis
 *  (at the cabin's middle for the nose and the tail, level with the point along the flanks) out through it */
function drop(L: Layer, p0: V): On { const p = side(L, L.f.at(p0)), ax: V = [Math.max(L.f.x(900), Math.min(L.f.x(4000), p[0])), 0, Math.min(p[2], 700)], d0 = sub(p, ax), d: V = unit(Math.abs(d0[1]) < 1 && Math.abs(d0[0]) < 1 ? [0, 0, 1] : d0);
  const h = L.skin.hit(add(p, d, 400), [-d[0], -d[1], -d[2]], 900); return h ? { p: h.p, n: dot(h.n, d) < 0 ? [-h.n[0], -h.n[1], -h.n[2]] : h.n } : { p, n: d }; }
const up = (o: On, h: number): V => add(o.p, o.n, h);
/** a triangle laid facing out of the skin */
const tri = (L: Layer, a: V, b: V, c: V, n: V) => { if (dot(cross(sub(b, a), sub(c, a)), n) >= 0) L.b.tri(a, b, c); else L.b.tri(a, c, b); };
const quad = (L: Layer, a: V, b: V, c: V, d: V, n: V) => { tri(L, a, b, c, n); tri(L, a, c, d, n); };
type Pt = [number, number, number, number?, number?];   // x, y, z and the picture's (u, v), 0..1 each

/** a patch over an outline: the outline cut into pieces no longer than `piece` mm and a ring drawn half way in to its
 *  middle, every point on the skin and `h` above it (so the patch follows a curved panel; round a corner the pieces are
 *  shorter); `art`: the picture laid on it */
function patch(L: Layer, out0: Pt[], h: number, art?: LampArt, piece = 120, rings: number[] = [0.55]): On[] { const out: Pt[] = [];
  out0.forEach((a, i) => { const c = out0[(i + 1) % out0.length]!, k = Math.max(1, Math.ceil(Math.hypot(c[0] - a[0], c[1] - a[1], c[2] - a[2]) / piece)); for (let q = 0; q < k; q++) out.push(a.map((v, j) => (v ?? 0) + ((c[j] ?? 0) - (v ?? 0)) * q / k) as unknown as Pt); });
  const n = out.length, mid: Pt = [0, 0, 0, 0, 0]; for (const q of out) for (let k = 0; k < 5; k++) mid[k] = (mid[k] ?? 0) + (q[k] ?? 0) / n;
  const ringAt = (t: number) => out.map(q => q.map((v, k) => (v ?? 0) + ((mid[k] ?? 0) - (v ?? 0)) * t) as unknown as Pt), Q = [out, ...rings.map(ringAt)], D = Q.map(r => r.map(q => drop(L, [q[0], q[1], q[2]]))), M = drop(L, [mid[0], mid[1], mid[2]]);
  const uv = (q: Pt) => lampUV(art!, q[3] ?? 0, q[4] ?? 0);
  const t3 = (a: On, qa: Pt, b: On, qb: Pt, c: On, qc: Pt) => { const A = up(a, h), B = up(b, h), C = up(c, h), f = dot(cross(sub(B, A), sub(C, A)), a.n) >= 0;
    if (f) L.b.tri(A, B, C); else L.b.tri(A, C, B); if (art) L.b.art(f ? [...uv(qa), ...uv(qb), ...uv(qc)] : [...uv(qa), ...uv(qc), ...uv(qb)]); };
  const last = Q.length - 1; for (let i = 0; i < n; i++) { const j = (i + 1) % n; for (let r = 0; r < last; r++) { t3(D[r]![i]!, Q[r]![i]!, D[r]![j]!, Q[r]![j]!, D[r + 1]![j]!, Q[r + 1]![j]!); t3(D[r]![i]!, Q[r]![i]!, D[r + 1]![j]!, Q[r + 1]![j]!, D[r + 1]![i]!, Q[r + 1]![i]!); }
    t3(D[last]![i]!, Q[last]![i]!, D[last]![j]!, Q[last]![j]!, M, mid); }
  return D[0]!; }
/** a rim round an outline: a band `w` wide standing `h` off the skin, its outer wall down to the skin, its inner down to `h0` */
function rim(L: Layer, O: On[], w: number, h: number, h0: number, slope = false): void { const n = O.length, c = O.reduce((s, o) => add(s, o.p, 1 / n), [0, 0, 0] as V), inn = O.map(o => { const d = sub(c, o.p), l = Math.hypot(d[0], d[1], d[2]) || 1; return add(o.p, d, w / l); });
  for (let i = 0; i < n; i++) { const j = (i + 1) % n, a = O[i]!, b2 = O[j]!, nn = unit(add(a.n, b2.n)), outw = unit(sub(mix(a.p, b2.p, 0.5), c));
    quad(L, up(a, 0), up(b2, 0), up(b2, h), up(a, h), outw); if (slope) { quad(L, up(a, h), up(b2, h), add(inn[j]!, b2.n, h0), add(inn[i]!, a.n, h0), nn); continue; }   // (slope: one face from the wall's top down to the floor)
    quad(L, up(a, h), up(b2, h), add(inn[j]!, b2.n, h), add(inn[i]!, a.n, h), nn);
    quad(L, add(inn[i]!, a.n, h), add(inn[j]!, b2.n, h), add(inn[j]!, b2.n, h0), add(inn[i]!, a.n, h0), [-outw[0], -outw[1], -outw[2]]); } }
/** a bar on the skin between two of the car's points: `w` wide across, standing `h` off the skin (a slat, a chrome strip) */
function bar(L: Layer, a0: V, b0: V, w: number, h: number, seg = 4): void { for (let q = 0; q < seg; q++) { const A = drop(L, mix(a0, b0, q / seg)), B = drop(L, mix(a0, b0, (q + 1) / seg)), n = unit(add(A.n, B.n)), t = unit(cross(n, sub(B.p, A.p)));
    const a1 = add(up(A, h), t, w / 2), a2 = add(up(A, h), t, -w / 2), b1 = add(up(B, h), t, w / 2), b2 = add(up(B, h), t, -w / 2);
    quad(L, a1, b1, b2, a2, n); quad(L, add(up(A, 0), t, w / 2), add(up(B, 0), t, w / 2), b1, a1, t); quad(L, a2, b2, add(up(B, 0), t, -w / 2), add(up(A, 0), t, -w / 2), [-t[0], -t[1], -t[2]]); } }

/** a strip of rounded section on the skin between two of the car's points (a chrome moulding, a grip): `w` across, its crown `h` off the
 *  skin and `skew` of the half width above the middle (a crown set low turns most of the strip up to the sky), in four facets, so a
 *  bright metal's bands run along it (a flat chrome face mirrors one band only: docs/systems/127 §2) */
function strip(L: Layer, a0: V, b0: V, w: number, h: number, seg = 4, skew = 0): void { const prof: [number, number][] = [[1, 0], [(1 + skew) / 2 + 0.16, 0.72], [skew, 1], [(skew - 1) / 2 - 0.16, 0.72], [-1, 0]], S: V[][] = [];
  for (let q = 0; q <= seg; q++) { const A = drop(L, mix(a0, b0, q / seg)), B = drop(L, mix(a0, b0, Math.min(1, (q + 0.5) / seg))), C = drop(L, mix(a0, b0, Math.max(0, (q - 0.5) / seg))), t = unit(cross(A.n, sub(B.p, C.p))); S.push(prof.map(([u, v]) => add(up(A, h * v), t, u * w / 2))); }
  for (let q = 0; q < seg; q++) for (let k = 0; k < 4; k++) quad(L, S[q]![k]!, S[q + 1]![k]!, S[q + 1]![k + 1]!, S[q]![k + 1]!, sub(mix(S[q]![k]!, S[q + 1]![k + 1]!, 0.5), mix(S[q]![0]!, S[q + 1]![4]!, 0.5)));
  for (const q of [0, seg]) for (let k = 1; k < 4; k++) tri(L, S[q]![0]!, S[q]![k]!, S[q]![k + 1]!, q ? sub(b0, a0) : sub(a0, b0)); }

// ---- the outlines (the left side's; x from the nose, y out, z up), read off the references
/** the head lamp's outline, traced on both front photographs (each pixel's ray through that photograph's camera onto the
 *  shell; the two agree within about 10 mm): the inner point low by the grille, the long slanting edge up from it along
 *  the grille's side, the top arching over the outer lamp (above the bonnet's leading edge) to the rounded corner on the
 *  wing, the trailing edge leaning forward down to the foot, the foot level along the bumper's seam */
const HEAD_AT = { tip: [121, 471, 609] as V,
  /** stations from the inner point out: the foot, the top, and where the bonnet's leading edge crosses between them (the lens bends there with the body) */
  st: [[[150, 572, 608], [187, 542, 727]], [[172, 625, 609], [236, 610, 770]], [[194, 675, 610], [263, 656, 780]], [[222, 712, 611], [292, 690, 793]], [[250, 748, 612], [336, 724, 810], [309, 726, 797]],
    [[278, 783, 612], [380, 758, 820], [334, 760, 801]], [[306, 805, 615], [424, 804, 812], [386, 806, 804]], [[334, 825, 617], [460, 838, 802]]] as V[][],
  /** the trailing end round from the last station's foot to its top */ end: [[362, 834, 631], [412, 844, 686], [460, 848, 745], [489, 845, 800]] as V[] };
/** the lamp's picture's place for a point of the car: u along the chord from the inner point to the corner (525 mm), v down from the top (z 820 .. 607) */
const headUV = (p: V): [number, number] => [((p[0] - 121) * 0.701 + (p[1] - 471) * 0.713) / 525, (820 - p[2]) / 213];
/** the grille's outline (the opening sunk into the nose: cage.ts, traced on the front photographs), the left half from the
 *  centre line's top round to its foot: the level top 25 mm under the bonnet's edge, the rounded top corner, the side
 *  leaning in, the rounded foot's corner, the foot along the seam's dip; each point a little outside the opening's edge */
const GRILLE: [number, number, number][] = [[146, 0, 778], [150, 220, 776], [160, 392, 773], [167, 424, 754], [134, 396, 680], [104, 371, 612], [92, 340, 590], [76, 220, 562], [67, 0, 555]];
/** the tail lamp: its inner end on the boot lid (the inner edge leaning in to a wider foot), round the corner to the
 *  wing, where its leading edge leans forward to a point at the foot; the top's corner is soft (the formal trim's rear photograph) */
const TAIL: { inner: Pt; tip: Pt; st: [Pt, Pt][] } = { inner: [4789, 377, 696, 0, 1], tip: [4461, 835, 694, 1, 1], st: [   // traced on the sporting trim's rear photograph; the picture's u along the foot round the corner (670 mm), v down from the top (228 mm); each station its foot and its top
  [[4788, 545, 698, 0.251, 1], [4740, 545, 913, 0.251, 0.04]], [[4775, 650, 698, 0.409, 1], [4730, 650, 922, 0.409, 0]], [[4742, 730, 698, 0.538, 1], [4700, 735, 920, 0.538, 0.01]], [[4690, 775, 698, 0.64, 1], [4662, 772, 915, 0.64, 0.03]],
  [[4640, 806, 698, 0.728, 1], [4616, 794, 906, 0.728, 0.07]], [[4575, 822, 698, 0.828, 1], [4574, 807, 845, 0.828, 0.34]], [[4516, 832, 698, 0.918, 1], [4516, 823, 763, 0.918, 0.7]]] };
const mirrorU = (o: Pt[]): Pt[] => o;

/** a ring of `seg` points round a place on the skin: radius r in the skin's plane there, h off it */
const ringOn = (c: On, r: number, h: number, seg = 8): V[] => { const u = unit(cross(c.n, Math.abs(c.n[2]) > 0.9 ? [1, 0, 0] : [0, 0, 1])), v = cross(c.n, u); return Array.from({ length: seg }, (_, i) => { const t = i / seg * Math.PI * 2; return add(add(add(c.p, u, Math.cos(t) * r), v, Math.sin(t) * r), c.n, h); }); };
const band = (L: Layer, A: V[], B: V[], c: On) => { for (let i = 0; i < A.length; i++) { const j = (i + 1) % A.length, o = unit(sub(mix(A[i]!, B[j]!, 0.5), add(c.p, c.n, -200))); quad(L, A[i]!, A[j]!, B[j]!, B[i]!, o); } };
const cap = (L: Layer, A: V[], m: V, c: On) => { for (let i = 0; i < A.length; i++) tri(L, A[i]!, A[(i + 1) % A.length]!, m, c.n); };
/** the head lamp in the drift game's manner (docs/decisions 2026-11-29): a flat lens on the body's surface in the lamp's
 *  outline, a dark rim round it, and the lamp's inside a picture on the lens (render/car/lampart.ts s180Head, laid out as
 *  both trims' front photographs show the real lamp: the main beam's round bowl towards the grille, the dipped beam's
 *  larger one towards the wing, dark bands between the sections, the clear corner lamp in the tip); the amber turn
 *  lamp in the inner point is a lens of its own (it blinks) */
export function headLamp(L: Layer): void { const b = L.b, H = 9, at = (p: V): [On, V] => [drop(L, p), p], lerp3 = (a: V, c: V, t: number): V => mix(a, c, t);
  const t3 = (a: [On, V], c: [On, V], d: [On, V]) => { const A = up(a[0], H), B = up(c[0], H), C = up(d[0], H), fw = dot(cross(sub(B, A), sub(C, A)), a[0].n) >= 0, uv = (q: V) => { const [u, v] = headUV(q); return lampUV('s180Head', u, v); }; if (fw) b.tri(A, B, C); else b.tri(A, C, B); b.art(fw ? [...uv(a[1]), ...uv(c[1]), ...uv(d[1])] : [...uv(a[1]), ...uv(d[1]), ...uv(c[1])]); };
  // the lens in upright strips from the inner point round to the wing (each station: its foot, two points between, its top), so it wraps the nose's corner and bends over the bonnet's edge with the body
  b.name('headLamp').mat('#c9ced4', 0.9, 'lens'); const S = HEAD_AT.st.map(([lo, hi, mid]) => [at(lo!), at(lerp3(lo!, mid ?? hi!, mid ? 0.5 : 0.4)), at(mid ?? lerp3(lo!, hi!, 0.75)), at(hi!)]), T = at(HEAD_AT.tip), E = HEAD_AT.end.map(at), last = S[S.length - 1]!;
  for (let r = 0; r < 3; r++) t3(T, S[0]![r]!, S[0]![r + 1]!);
  for (let i = 0; i + 1 < S.length; i++) for (let r = 0; r < 3; r++) { t3(S[i]![r]!, S[i + 1]![r]!, S[i + 1]![r + 1]!); t3(S[i]![r]!, S[i + 1]![r + 1]!, S[i]![r + 1]!); }
  t3(last[0]!, E[0]!, last[1]!); t3(last[1]!, E[0]!, E[1]!); t3(last[1]!, E[1]!, last[2]!); t3(last[2]!, E[1]!, E[2]!); t3(last[2]!, E[2]!, last[3]!); t3(last[3]!, E[2]!, E[3]!);
  b.name('lampBezel').mat('#232427', 0.3, 'plain'); rim(L, [T[0], ...[0, 2, 5, 7].map(i => S[i]![0]![0]), ...E.map(e => e[0]), ...S.map(q => q[3]![0]).reverse()], 6, 12, 12, true);
  const A: V[] = [[127, 480, 613], [158, 514, 670], [146, 552, 613]]; b.name('turnLamp').mat('#d9861c', 0.6, 'lens'); patch(L, A.map(p => [...p, ...headUV(p)] as Pt), 11, 's180Head', 400, []); }
/** the tail lamp in the drift game's manner (docs/decisions 2026-11-29; the two rear photographs): a flat lens on the
 *  body's surface, laid in upright strips round the tail's corner (each strip a station of TAIL: so it wraps the corner
 *  without the skin coming through), a dark rim round it, its inside a picture (render/car/lampart.ts: the formal trim's
 *  red glass, the sporting one's smoked glass with its round lamps; the lid's cut, the pale strip along the foot) */
export function tailLamp(L: Layer, trim: Trim): void { const art: LampArt = trim === 'olympic' ? 's180TailSmoke' : 's180Tail', b = L.b, H = 9, at = (q: Pt): [On, Pt] => [drop(L, [q[0], q[1], q[2]]), q], mid = (a: Pt, c: Pt): Pt => a.map((v, k) => ((v ?? 0) + (c[k] ?? 0)) / 2) as unknown as Pt;
  const t3 = (a: [On, Pt], c: [On, Pt], d: [On, Pt]) => { const A = up(a[0], H), B = up(c[0], H), C = up(d[0], H), f = dot(cross(sub(B, A), sub(C, A)), a[0].n) >= 0, uv = (q: Pt) => lampUV(art, q[3] ?? 0, q[4] ?? 0); if (f) b.tri(A, B, C); else b.tri(A, C, B); b.art(f ? [...uv(a[1]), ...uv(c[1]), ...uv(d[1])] : [...uv(a[1]), ...uv(d[1]), ...uv(c[1])]); };
  b.name('tailLamp').mat(trim === 'olympic' ? '#5c1012' : '#b3261e', 0.6, 'lens'); const S = TAIL.st.map(([lo, hi]) => [at(lo), at(mid(lo, hi)), at(hi)] as const), A = at(TAIL.inner), T = at(TAIL.tip), last = S[S.length - 1]!;
  t3(A, S[0]![0], S[0]![1]); t3(A, S[0]![1], S[0]![2]); t3(last[0], T, last[1]); t3(last[1], T, last[2]);
  for (let i = 0; i + 1 < S.length; i++) for (let r = 0; r < 2; r++) { t3(S[i]![r]!, S[i + 1]![r]!, S[i + 1]![r + 1]!); t3(S[i]![r]!, S[i + 1]![r + 1]!, S[i]![r + 1]!); }
  b.name('tailBezel').mat('#232427', 0.3, 'plain'); rim(L, [A[0], ...S.map(s => s[0][0]), T[0], ...S.map(s => s[2][0]).reverse()], 7, 12, 12, true); }
/** the grille (both sides at once) in its opening (sunk into the shell, its floor the trim's: cage.ts): a chrome frame round
 *  the outline, standing a little proud and turned down into the opening; the sporting one's floor is the mesh itself; the
 *  formal one has the broad chrome bar across the top (wider than the opening), five chrome slats across and fine dark
 *  uprights behind them; both with the emblem's plinth in the middle, standing off the floor */
export function grille(b: Build, skin: Skin, f: Frame, trim: Trim, _paint: string): void { const L: Layer = { b, skin, f, s: 1 }, full: [number, number, number][] = [...GRILLE, ...GRILLE.slice(1, -1).reverse().map(p => [p[0], -p[1], p[2]] as [number, number, number])];
  b.name('grilleFrame').mat(...CHROME); rim(L, full.map(p => drop(L, p)), trim === 'tsar' ? 14 : 17, 7, -24);
  // the nose's face about the opening (x at a place across and a height: the cage's own lines), for what stands in the opening
  const fx = (y: number, z: number) => f.x(68 + (z - 560) * 0.366 + y * y * (1.14e-4 + (773 - z) / 213 * 1.26e-4)), at = (x: number, y: number, z: number): V => { const q = f.at([0, y, z]); return [x, q[1], q[2]]; };
  /** a slat across the opening at a height: its front edge `back` behind the face, `deep` front to back, `t` thick; from -half to half in `seg` pieces */
  const slat = (z: number, half: number, back: number | ((y: number) => number), deep: number, t: number, seg: number) => { const bk = (y: number) => typeof back === 'number' ? back : back(y); for (let q = 0; q < seg; q++) { const y0 = -half + 2 * half * q / seg, y1 = -half + 2 * half * (q + 1) / seg, a = fx(y0, z) + bk(y0), c = fx(y1, z) + bk(y1);
    quad(L, at(a, y0, z - t / 2), at(c, y1, z - t / 2), at(c, y1, z + t / 2), at(a, y0, z + t / 2), [-1, 0, 0]); quad(L, at(a, y0, z + t / 2), at(c, y1, z + t / 2), at(c + deep, y1, z + t / 2), at(a + deep, y0, z + t / 2), [0, 0, 1]); quad(L, at(a, y0, z - t / 2), at(c, y1, z - t / 2), at(c + deep, y1, z - t / 2), at(a + deep, y0, z - t / 2), [0, 0, -1]); } };
  if (trim === 'tsar') { slat(774, 462, y => -3 - 13 * (1 - (y / 462) ** 4), 40, 30, 8);   // the broad bar across the top, its ends drawn down to the body
    const half = (z: number) => 359 + (z - 597) * 0.353 - 22; for (const z of [725, 693, 661, 629, 597]) slat(z, half(z), 8, 30, 9, 4);
    b.name('grilleBars').mat('#3a3d42', 0.4, 'metal'); for (const y of [-270, -162, -54, 54, 162, 270]) { const k = (z: number) => y * (0.88 + 0.12 * (z - 590) / 152); quad(L, at(fx(k(742), 742) + 20, k(742) - 3, 742), at(fx(k(742), 742) + 20, k(742) + 3, 742), at(fx(k(590), 590) + 20, k(590) + 3, 590), at(fx(k(590), 590) + 20, k(590) - 3, 590), [-1, 0, 0]); } }
  // the emblem's plinth: a small upright shield
  b.name('emblem').mat(...CHROME); const c = drop(L, [0, 0, 672]), u: V = [0, 1, 0], v = unit(cross(c.n, u)), P = (x: number, y: number, h: number): V => add(add(add(c.p, u, x), v, -y), c.n, h);
  const sh: [number, number][] = [[-30, 38], [30, 38], [34, 4], [0, -44], [-34, 4]], o = sh.map(q => P(q[0], q[1], 34)), t = sh.map(q => P(q[0] * 0.8, q[1] * 0.8, 42));
  for (let i = 0; i < 5; i++) { const j = (i + 1) % 5; quad(L, o[i]!, o[j]!, t[j]!, t[i]!, c.n); tri(L, t[i]!, t[j]!, P(0, 0, 42), c.n); quad(L, P(sh[i]![0] * 0.3, sh[i]![1] * 0.3, 0), P(sh[j]![0] * 0.3, sh[j]![1] * 0.3, 0), o[j]!, o[i]!, c.n); } }

/** what stands in the front bumper's intakes and the fog lamps (they sit on the bumper: taken off with it; the openings are the bumper's
 *  own form, sunk into its face: cage.ts). Everything is placed from the opening's mouth (the face read on the skin over and under it, straight
 *  along the car: so a piece follows the corner and never stands outside the bumper). As each trim's front photograph has it (traced):
 *  the sporting one two thin blades, bright along the front edge, their inner ends cut to a point that reaches over the opening's ramp, a slim
 *  post, and the fog lamp's lens seated in the pod at the opening's outer end, round the corner; the formal one two body-colour slats (three
 *  slots) whose inner ends sweep back to the ramp, an upright, and the fog lamp's lens let into the face just beyond the opening's end */
const FOG: Record<Trim, { st: [number, number, number][]; tip: [number, number] }> = {   // the lens: stations across (y, foot, top) and the outer end's point
  olympic: { st: [[688, 303, 402], [740, 303, 401], [790, 303.5, 400.5], [812, 304, 392], [824, 306, 366]], tip: [831, 326] }, tsar: { st: [[685, 315, 414], [734, 315.5, 410], [778, 316.5, 406], [796, 318, 394], [806, 322, 372]], tip: [811, 338] } };
const INTAKE_AT: Record<Trim, { top: number; foot: number; bars: number[]; tip: number; inner: number; outer: number; post: number }> = { olympic: { top: 407, foot: 297, bars: [364, 322], tip: 226, inner: 275, outer: 686, post: 487 }, tsar: { top: 418, foot: 302, bars: [387, 346], tip: 218, inner: 266, outer: 670, post: 506 } };
export function bumperFront(b: Build, skin: Skin, f: Frame, trim: Trim, paint: string): void { const I = INTAKE_AT[trim], DARK = '#1b1c1e'; for (const s of [1, -1] as const) { const L: Layer = { b, skin, f, s };
    // the mouth: the face over the opening and under it, joined straight
    const faceX = (y: number, z: number): number => { const o = side(L, f.at([-600, y, z])), h = skin.hit(o, [1, 0, 0], 2400); return h ? h.p[0] : f.x(0); }, memo = new Map<number, [number, number]>();
    const P = (y: number, z: number, back: number): V => { let m = memo.get(y); if (!m) memo.set(y, m = [faceX(y, I.top + 8), faceX(y, I.foot - 8)]); const q = side(L, f.at([0, y, z])); return [m[0] + (m[1] - m[0]) * (I.top + 8 - z) / (I.top - I.foot + 16) + back, q[1], q[2]]; };
    const ys = [I.tip, I.inner, I.inner + (I.outer - I.inner) / 3, I.inner + (I.outer - I.inner) * 2 / 3, I.outer];
    if (trim === 'olympic') for (const z of I.bars) { const deep = (y: number) => 38 * Math.min(1, (y - I.tip) / (I.inner - I.tip)) + 0.5, SET = 9, RISE = 14 / 38, top = (y: number, k: number): V => P(y, z + 3.5 + deep(y) * k * RISE, SET + 4 + deep(y) * k), low = (y: number, k: number): V => P(y, z - 3.5 + deep(y) * k * RISE, SET + 4 + deep(y) * k);
        // a blade rising to the back: the bright edge in two facets (a rounded nose), carried round the inner end's slanting cut; the top in the body's colour, dark underneath; its depth runs out to nothing at the tip
        b.name('bumperBar').mat(...CHROME); for (let q = 0; q + 1 < ys.length; q++) { const a = ys[q]!, c = ys[q + 1]!; quad(L, top(a, 0), top(c, 0), P(c, z, SET), P(a, z, SET), [-1, 0, 1]); quad(L, P(a, z, SET), P(c, z, SET), low(c, 0), low(a, 0), [-1, 0, -1]); }
        quad(L, top(I.tip, 0), top(I.inner, 1), low(I.inner, 1), low(I.tip, 0), [-1, -s, 0]);
        b.name('bumperBlade').mat(paint, 0.6, 'paint'); for (let q = 0; q + 1 < ys.length; q++) { const a = ys[q]!, c = ys[q + 1]!; quad(L, top(a, 0), top(c, 0), top(c, 1), top(a, 1), [0, 0, 1]); }
        b.name('bumperBladeIn').mat(DARK, 0.05, 'plain'); for (let q = 0; q + 1 < ys.length; q++) { const a = ys[q]!, c = ys[q + 1]!; quad(L, low(a, 0), low(c, 0), low(c, 1), low(a, 1), [0, 0, -1]); } }
    else for (const z of I.bars) { const SET = 12, T = 11, C = 5, set = (y: number) => y < I.inner ? SET + 2 * (I.inner - y) / (I.inner - I.tip) : SET, t = (y: number) => y < I.inner ? 0.6 : 1;
        // a slat: its face with a chamfer over and under it in the body's colour, dark behind (the opening's inside); the inner end thinner, swept back on to the ramp
        b.name('bumperSlat').mat(paint, 0.6, 'paint'); for (let q = 0; q + 1 < ys.length; q++) { const a = ys[q]!, c = ys[q + 1]!, A = (dz: number, dx: number) => P(a, z + dz * t(a), set(a) + dx), B = (dz: number, dx: number) => P(c, z + dz * t(c), set(c) + dx);
          quad(L, A(T, C), B(T, C), B(T - C, 0), A(T - C, 0), [-1, 0, 1]); quad(L, A(T - C, 0), B(T - C, 0), B(C - T, 0), A(C - T, 0), [-1, 0, 0]); quad(L, A(C - T, 0), B(C - T, 0), B(-T, C), A(-T, C), [-1, 0, -1]); }
        b.name('bumperSlatIn').mat(DARK, 0.05, 'plain'); for (let q = 1; q + 1 < ys.length; q++) { const a = ys[q]!, c = ys[q + 1]!; for (const sg of [1, -1]) quad(L, P(a, z + sg * T, SET + C), P(c, z + sg * T, SET + C), P(c, z + sg * T, SET + 40), P(a, z + sg * T, SET + 40), [0, 0, sg]); } }
    if (trim === 'olympic') { frontLip(L, paint); sensors(L); }
    // the post between the slots
    { const y = I.post, w = trim === 'tsar' ? 12 : 7, back = trim === 'tsar' ? 10 : 16, z0 = I.foot + 2, z1 = I.top - 2; b.name('bumperPost').mat(paint, 0.6, 'paint'); quad(L, P(y - w / 2, z0, back), P(y + w / 2, z0, back), P(y + w / 2, z1, back), P(y - w / 2, z1, back), [-1, 0, 0]);
      b.name('bumperPostIn').mat(DARK, 0.05, 'plain'); for (const sg of [-1, 1]) quad(L, P(y + sg * w / 2, z0, back), P(y + sg * w / 2, z1, back), P(y + sg * w / 2, z1, back + 34), P(y + sg * w / 2, z0, back + 34), [0, sg * s, 0]); }
    // the fog lamp: the lens in upright strips round the corner. The sporting trim's stands in the pod, 7 mm behind the mouth, a dark housing behind it; the formal trim's is let into the face (2 mm proud of the skin, a dark seal round it)
    const F = FOG[trim], y0 = F.st[0]![0], uv = (y: number, z: number) => lampUV('fogClear', (y - y0) / (F.tip[0] - y0), (F.st[0]![2] - z) / (F.st[0]![2] - F.st[0]![1]));
    const on = (y: number, z: number): On => { const o = side(L, f.at([-600, y, z])), h = skin.hit(o, [1, 0, 0], 2400); return h ? { p: h.p, n: h.n[0] > 0 ? [-h.n[0], -h.n[1], -h.n[2]] : h.n } : { p: P(y, z, 0), n: [-1, 0, 0] }; };
    const at = (y: number, z: number): V => trim === 'olympic' ? P(y, z, 7) : up(on(y, z), 2), lens = (a: [number, number], c: [number, number], d: [number, number]) => { const A = at(...a), B = at(...c), C = at(...d), fw = dot(cross(sub(B, A), sub(C, A)), [-1, 0, 0]) >= 0; if (fw) b.tri(A, B, C); else b.tri(A, C, B); b.art(fw ? [...uv(...a), ...uv(...c), ...uv(...d)] : [...uv(...a), ...uv(...d), ...uv(...c)]); };
    b.name('fogLamp').mat('#e8ecef', 0.8, 'lens'); for (let i = 0; i + 1 < F.st.length; i++) { const [ya, a0, a1] = F.st[i]!, [yc, c0, c1] = F.st[i + 1]!; lens([ya, a0], [yc, c0], [yc, c1]); lens([ya, a0], [yc, c1], [ya, a1]); }
    const last = F.st[F.st.length - 1]!; lens([last[0], last[1]], F.tip, [last[0], last[2]]);
    const out: [number, number][] = [...F.st.map(q => [q[0], q[1]] as [number, number]), F.tip, ...F.st.map(q => [q[0], q[2]] as [number, number]).reverse()];
    b.name('fogBezel').mat('#232427', 0.3, 'plain'); if (trim === 'tsar') rim(L, out.map(q => on(...q)), 4, 3, 3, true);
    else for (let i = 0; i < out.length; i++) { const a = out[i]!, c = out[(i + 1) % out.length]!, A = at(...a), B = at(...c), m = mix(A, B, 0.5), o: V = [0, (m[1] - side(L, f.at([0, 760, 0]))[1]), m[2] - 352]; quad(L, A, B, add(B, [34, 0, 0]), add(A, [34, 0, 0]), unit(o)); } } }

/** the sporting trim's front lip (its front photograph, traced): a shelf standing 20 mm out of the bumper's face from the opening's foot
 *  (z 299) round the corner to the arch, its top a clean flat band, its face upright down to z 250, turned under to the skin; laid on the
 *  skin (the bumper's own piece: off with it), each station read on the bumper's face along the line out from the car's axis */
const LIP_AT: [number, number][] = [[14, 0], [22, 220], [48, 430], [90, 560], [138, 670], [185, 740], [244, 800], [300, 838], [368, 868], [410, 880], [446, 884]];
function frontLip(L: Layer, paint: string): void { const OUT = 20, S = LIP_AT.map(([x, y]) => { const a = drop(L, [x, y, 299]), c = drop(L, [x, y, 286]), d = drop(L, [x, y, 238]), n = unit([c.n[0], c.n[1], 0]), crest = add(c.p, n, OUT), foot: V = [crest[0], crest[1], L.f.at([0, 0, 250])[2]]; return { top: up(a, 1), crest, foot, under: up(d, 1), n }; });
  L.b.name('bumperLip').mat(paint, 0.6, 'paint'); for (let i = 0; i + 1 < S.length; i++) { const a = S[i]!, c = S[i + 1]!; quad(L, a.top, c.top, c.crest, a.crest, [0, 0, 1]); quad(L, a.crest, c.crest, c.foot, a.foot, a.n); quad(L, a.foot, c.foot, c.under, a.under, [0, 0, -1]); }
  const e = S[S.length - 1]!; quad(L, e.top, e.crest, e.foot, e.under, [1, 0, 0]); }
/** the sporting trim's parking sensors: four small dark discs on the bumper's face at the plate's top (its front photograph) */
function sensors(L: Layer): void { L.b.name('parkSensor').mat('#8d9197', 0.3, 'plain'); for (const y of [255, 772]) { const c = L.skin.hit(side(L, L.f.at([-600, y, 478])), [1, 0, 0], 2400); if (!c) continue; const o: On = { p: c.p, n: c.n[0] > 0 ? [-c.n[0], -c.n[1], -c.n[2]] : c.n }, R = ringOn(o, 10, 1.5, 6); cap(L, R, up(o, 2.5), o); } }

/** the exhausts' chrome oval tips in the rear bumper's dark valance, under the face's foot (both trims' rear photographs; the formal one's stand a little proud) */
export function bumperRear(b: Build, skin: Skin, f: Frame, trim: Trim): void { for (const s of [1, -1] as const) { const L: Layer = { b, skin, f, s }, cy = 600, cz = 308, N = 12;
    const c = drop(L, [4800, cy, cz]), ax: V = [1, 0, 0], reach = trim === 'tsar' ? 52 : 30, ring = (rx: number, rz: number, h: number): V[] => Array.from({ length: N }, (_, i) => { const t = i / N * Math.PI * 2; return [c.p[0] - 30 + h, c.p[1] + Math.cos(t) * rx, c.p[2] + Math.sin(t) * rz] as V; });
    b.name('exhaustTip').mat(...CHROME); const R = [ring(60, 32, 0), ring(62, 34, reach), ring(52, 25, reach), ring(50, 23, 0)];
    for (let r = 0; r < 3; r++) for (let i = 0; i < N; i++) { const j = (i + 1) % N, o: V = r === 1 ? ax : r === 0 ? unit([0, R[0]![i]![1] - c.p[1], R[0]![i]![2] - c.p[2]]) : unit([0, c.p[1] - R[0]![i]![1], c.p[2] - R[0]![i]![2]]); quad(L, R[r]![i]!, R[r]![j]!, R[r + 1]![j]!, R[r + 1]![i]!, o); }
    b.name('exhaustBore').mat('#0c0c0d', 0.05, 'plain'); for (let i = 0; i < N; i++) tri(L, R[3]![i]!, R[3]![(i + 1) % N]!, [c.p[0] - 30, c.p[1], c.p[2]], ax); } }

/** the sporting trim's boot lip spoiler (its rear photograph): a low blade along the lid's trailing edge from side cut to side cut, its
 *  top a flat band rising to the back, its rear face carried down on to the tail panel, its ends run out on the lid; on the lid (it opens with it) */
export function bootSpoiler(b: Build, skin: Skin, f: Frame, paint: string): void { const L: Layer = { b, skin, f, s: 1 }, YS = [-672, -640, -470, -240, 0, 240, 470, 640, 672];
  const S = YS.map(y => { const k = Math.abs(y) > 650 ? 0.12 : 1, xt = 4725 - 13 * (y / 690) ** 2, zt = 1058 - 11 * (y / 690) ** 2, dk = (x: number) => zt + (xt - x) * 0.103;
    return [up(drop(L, [xt - 108, y, dk(xt - 108)]), 1), up(drop(L, [xt - 78, y, dk(xt - 78)]), 24 * k + 1), up(drop(L, [xt - 4, y, dk(xt - 4)]), 34 * k + 1), up(drop(L, [xt + 5, y, zt - 22]), 3)]; });
  b.name('bootSpoiler').mat(paint, 0.6, 'paint'); for (let i = 0; i + 1 < S.length; i++) { const a = S[i]!, c = S[i + 1]!; quad(L, a[0]!, c[0]!, c[1]!, a[1]!, [-1, 0, 1]); quad(L, a[1]!, c[1]!, c[2]!, a[2]!, [0, 0, 1]); quad(L, a[2]!, c[2]!, c[3]!, a[3]!, [1, 0, 0]); }
  for (const [e, sg] of [[S[0]!, -1], [S[S.length - 1]!, 1]] as const) quad(L, e[0]!, e[1]!, e[2]!, e[3]!, [0, sg, 0]); }

/** the boot lid's garnish (a chrome bar over the plate's recess) and the recess's outline as a dark step */
export function garnish(b: Build, skin: Skin, f: Frame): void { const L: Layer = { b, skin, f, s: 1 }; b.name('garnish').mat(...CHROME); strip(L, [4790, -362, 918], [4790, 362, 918], 30, 14, 8);
  b.name('plateRecess').mat('#1b1c1e', 0.05, 'plain'); patch(L, [[4790, -228, 898], [4790, 0, 898], [4790, 228, 898], [4790, 196, 716], [4790, 0, 716], [4790, -196, 716]], 2); }

/** the cowl: the dark panel under the screen's foot (laid on the glass's lowest 75 mm) with the two wipers parked on it */
export function cowl(b: Build, skin: Skin, f: Frame): void { const L: Layer = { b, skin, f, s: 1 }, lo: Pt[] = [[1300, -700, 1012], [1292, -340, 1030], [1288, 0, 1032], [1292, 340, 1030], [1300, 700, 1012]], hi: Pt[] = [[1408, 690, 1050], [1362, 340, 1068], [1356, 0, 1070], [1362, -340, 1068], [1408, -690, 1050]];
  b.name('cowl').mat('#1b1c1e', 0.05, 'plain'); patch(L, [...lo, ...hi], 3, undefined, 200);
  b.name('wiper').mat('#101113', 0.2, 'plain'); bar(L, [1362, 40, 1066], [1392, 600, 1052], 16, 14, 3); bar(L, [1362, -520, 1062], [1358, 20, 1068], 16, 14, 3); }
/** the side repeater: on this car it is on the front wing behind the arch, not on the mirror (both front photographs):
 *  a small oval amber lens in a chrome bezel; the part's name is the one the signals blink (docs/systems/127) */
export function repeater(L: Layer): void { const N = 8, oval = (rx: number, rz: number): Pt[] => Array.from({ length: N }, (_, i) => { const t = i / N * Math.PI * 2; return [1178 + Math.cos(t) * rx, 888, 642 + Math.sin(t) * rz] as Pt; });
  L.b.name('repeaterBezel').mat(...CHROME); patch(L, oval(40, 17), 2, undefined, 400); L.b.name('repeater').mat('#d9861c', 0.6, 'lens'); patch(L, oval(31, 11), 5, undefined, 400); }

/** a door mirror: a body-colour housing on a short foot at the front door's glass corner, its glass facing back */
export function mirror(L: Layer, paint: string): void { const b = L.b, s = L.s, at = (p: V): V => side(L, L.f.at(p)), foot = drop(L, [1575, 800, 1002]);
  const sec = (x: number, k: number): V[] => { const y0 = 858, y1 = 990, z0 = 986, z1 = 1094, cy = (y0 + y1) / 2, cz = (z0 + z1) / 2, hy = (y1 - y0) / 2 * k, hz = (z1 - z0) / 2 * k, r = 26 * k;
    return [[-hy + r, -hz], [hy - r, -hz], [hy, -hz + r], [hy, hz - r], [hy - r, hz], [-hy + r, hz], [-hy, hz - r], [-hy, -hz + r]].map(q => at([x, cy + q[0]!, cz + q[1]!])); };
  const R = [sec(1672, 1), sec(1600, 1), sec(1560, 0.8), sec(1540, 0.45)], c = (r: V[]) => r.reduce((a, p) => add(a, p, 1 / r.length), [0, 0, 0] as V);
  b.name('mirror').mat(paint, 0.6, 'paint'); for (let r = 0; r < 3; r++) for (let i = 0; i < 8; i++) { const j = (i + 1) % 8, m = mix(c(R[r]!), c(R[r + 1]!), 0.5); quad(L, R[r]![i]!, R[r]![j]!, R[r + 1]![j]!, R[r + 1]![i]!, unit(sub(mix(R[r]![i]!, R[r + 1]![j]!, 0.5), m))); }
  for (let i = 0; i < 8; i++) tri(L, R[3]![i]!, R[3]![(i + 1) % 8]!, c(R[3]!), [-1, 0, 0]);
  // the foot down to the door's corner
  const top = [at([1590, 860, 1000]), at([1650, 860, 1000]), at([1650, 860, 1030]), at([1590, 860, 1030])], dn = [at([1560, 800, 986]), at([1680, 800, 986]), at([1680, 806, 1016]), at([1560, 806, 1016])];
  void foot; for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad(L, top[i]!, top[j]!, dn[j]!, dn[i]!, unit(sub(mix(top[i]!, dn[j]!, 0.5), mix(c(top), c(dn), 0.5)))); }
  b.name('mirrorGlass').mat('#20262c', 0.9, 'glass'); const g = sec(1674, 0.86); for (let i = 0; i < 8; i++) tri(L, g[i]!, g[(i + 1) % 8]!, c(g), [1, 0, 0]); void s; }

/** the chrome door handles (a grip on the shoulder crease's line, both doors) and the rubbing strip along the doors: a moulding of rounded
 *  section, bright on the formal trim (its rear photograph), the body's colour on the sporting one (none bright on its photographs) */
export function sideTrim(L: Layer, trim: Trim, paint: string): void { const b = L.b; for (const x of [2290, 3150]) { b.name(x < 2500 ? 'handleF' : 'handleR').mat(...CHROME); strip(L, [x, 890, 868 + (x - 2290) * 0.03], [x + 150, 890, 871 + (x - 2290) * 0.03], 26, 16, 2); }
  for (const [n, x0, x1] of [['rubStrip', 1262, 1352], ['rubStripF', 1360, 2486], ['rubStripR', 2494, 3240]] as const) { if (trim === 'tsar') b.name(n).mat(...CHROME); else b.name(n).mat(paint, 0.6, 'paint'); strip(L, [x0, 890, 522], [x1, 890, 522], 16, 6, n === 'rubStrip' ? 1 : 3, -0.35); } }

/** a road wheel (the hub's place is the tyre's outer face, as the other lumps'): the tyre, the rim, a dark disc behind the
 *  spokes and the trim's face. 올림픽: five broad spokes, each widening to the rim with a raised middle; 차르: sixteen slim
 *  spokes in eight pairs; both with five nuts round a centre cap (docs/reference/kremlin, the two front three-quarter photographs) */
export interface WheelHub { o: V; tyreR: number; rimR: number; width: number; front: boolean }
export function wheel(b: Build, h: WheelHub, trim: Trim | 'steel'): void { const s = h.o[1] > 0 ? 1 : -1, w = h.width, R = h.tyreR, rim = h.rimR, o: V = [h.o[0], h.o[1] - s * w / 2, h.o[2]], f = s * w / 2, SEG = 14;
  // about 320 triangles a wheel, the body's own density (docs/systems/119 K1b): the tyre's inner wall is left out (the well hides it)
  b.name(h.front ? 'tyreF' : 'tyreR').mat('#1c1c1e', 0.1, 'tyre').lathe('y', o, [[-f * 0.8, R], [f * 0.74, R], [f, R - 26], [f, rim]], SEG, false);
  const alloy = trim === 'steel' ? '#7b7f85' : '#c9ccd0'; b.name('rim').mat(alloy, 0.6, 'metal').lathe('y', o, [[f, rim], [f - s * 70, rim - 18]], SEG, false);
  b.name('wheelBack').mat('#151617', 0.05, 'plain').lathe('y', o, [[f - s * 70, rim - 18], [f - s * 70, 0.5]], SEG, false);
  const P = (r: number, a: number, d: number): V => [o[0] + Math.cos(a) * r, o[1] + f - s * d, o[2] + Math.sin(a) * r], out: V = [0, s, 0], q4 = (a: V, c: V, d: V, e: V) => { if (dot(cross(sub(c, a), sub(d, a)), out) >= 0) b.quad(a, c, d, e); else b.quad(a, e, d, c); };
  b.name('wheelFace').mat(alloy, 0.6, 'metal');
  if (trim === 'olympic') for (let k = 0; k < 5; k++) { const a = k / 5 * Math.PI * 2 + Math.PI / 2, wa = 0.3, wb = 0.2, r0 = 52, r1 = rim - 10;
      q4(P(r0, a - wa, 30), P(r1, a - wb, 14), P(r1, a, 8), P(r0, a, 22)); q4(P(r0, a, 22), P(r1, a, 8), P(r1, a + wb, 14), P(r0, a + wa, 30));
      q4(P(r0, a - wa, 30), P(r0, a - wa, 66), P(r1, a - wb, 50), P(r1, a - wb, 14)); q4(P(r1, a + wb, 14), P(r1, a + wb, 50), P(r0, a + wa, 66), P(r0, a + wa, 30)); }
  else if (trim === 'tsar') for (let k = 0; k < 16; k++) { const a = (k + (k % 2 ? -0.22 : 0.22)) / 16 * Math.PI * 2 + Math.PI / 2, r0 = 58, r1 = rim - 10, wa = 9 / r0, wb = 8 / r1, in2 = k % 2 ? 1 : -1;
      q4(P(r0, a - wa, 26), P(r1, a - wb, 12), P(r1, a + wb, 12), P(r0, a + wa, 26)); q4(P(r0, a + in2 * wa, 26), P(r0, a + in2 * wa, 60), P(r1, a + in2 * wb, 46), P(r1, a + in2 * wb, 12)); }   // (a pair's outer flanks are drawn: the gap inside a pair is too slim to see into)
  else b.lathe('y', o, [[f - s * 40, rim - 20], [f - s * 26, rim * 0.5], [f - s * 34, 70]], SEG, false);
  b.lathe('y', o, [[f - s * 60, 74], [f - s * 24, 68], [f - s * 20, 0.5]], 8, false);
  if (trim !== 'steel') { b.name('wheelNut').mat('#6b6f75', 0.5, 'metal'); for (let k = 0; k < 5; k++) { const a = (k + 0.5) / 5 * Math.PI * 2 + Math.PI / 2, da = 0.2; q4(P(38, a - da, 17), P(54, a - da, 17), P(54, a + da, 17), P(38, a + da, 17)); }
    b.name('wheelCap').mat(...CHROME).lathe('y', o, [[f - s * 20, 26], [f - s * 12, 0.5]], 8, false); } }
