// The N33's fourth body shell (docs/systems/117 §18): placed point by point as the drawn mesh itself. No level of
// subdivision rounds it: the panels are flat because their points are laid flat, a rounded edge is a narrow band of one
// or two facets with smooth shading, and a character line is a marked crease (docs/systems/108). Every line is read off
// the blueprint (docs/reference/bnr33/bp_line_4view_hires.png, 5.5 mm a pixel) and checked against the photographs.
//
// The surface is a patchwork of grids. A grid's cells are taken two by two as the "cage face" the generic skin
// (render/car/skin.ts) gives surface coordinates on, so a part placed on the skin keeps its place when the frame's
// dimensions stretch the car: the points only move (render/car/n33/frame.ts).
//
// Units mm; x from the nose back, y from the centre line out (the half y >= 0 is authored, the other mirrored), z up.
//
// The main grid: rows 0 .. 42 run across the car, columns 0 .. 20 along it.
//   columns   0 the centre line            1 half way to column 2
//             2 the bonnet's raised middle: its edge          3 the foot of the ramp down from it
//             4 the flank, half way out
//             5 the bonnet's shut line; the screen's side edge; the roof; the back window's side edge; the boot lid's side
//             6 the wing's crest; the A pillar; the roof's edge; the C pillar's crest; the deck's edge
//             7 the wing's shoulder, its upper break; the side glass's top edge; the rear shoulder's upper break
//             8 the shoulder, half way; the side glass's middle
//             9 the shoulder's foot; the belt (the side glass's foot); the rear shoulder's foot
//            10 the roll under the belt
//            11 the waist line (a crease), from the lamp's tip over the arches to the tail lamps' foot
//            12 over each arch the flare's ring; elsewhere a line under the waist; at the tail the rear bumper's seam
//            13 over each arch the lip; ahead of the front arch the front bumper's seam; elsewhere the upper door
//            14, 15 the door's middle (15 behind the rear arch: the rear bumper's seam)
//            16 the lower crease (z 400)   17 the door's foot (z 300)   18 the skirt's bulge   19 its edge   20 its tuck under
//   rows      0 the leading edge (the bonnet's, then back along the lamp's top to its tip)
//             2 .. 8 the front arch (its ring's stations)   12 the bonnet's trailing edge and the door's front edge
//            13 the screen's foot   14 the side glass's front point   20 the screen's top
//            26 the B pillar   27 the door's rear edge   29 the back window's top   31 .. 37 the rear arch (31 the quarter
//            glass's point)   37 the back window's foot   41 the rear bumper's upright seam   42 the deck's trailing edge
// Behind row 42 the tail's face hangs as its own grid (its rows are the side's columns 6 .. 12 carried round the
// corner); the bumpers are grids of their own hung on their seams.
import { cornerNormals, ekey, faceNormal, type Fine, type V } from '../p959/subdiv';
import type { Cage959, Mat, Region, Tag } from '../p959/cage';
import type { Shell959, ShellLine } from '../p959/shell';
import type { GlassId } from '../../../core/frames';
import { DIM, frameOf, type FrameDims } from './frame';

export const V4 = { archR: 362, flareR: 385, rimR: 232, rows: 42, cols: 20 } as const;
export interface V4Opts { glass?: GlassId | null; dims?: Partial<FrameDims> }

const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: V, b: V): V => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a: V, k: number): V => [a[0] * k, a[1] * k, a[2] * k];
const len = (a: V) => Math.hypot(a[0], a[1], a[2]), unit = (a: V): V => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t, mixv = (a: V, b: V, t: number): V => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
const RAD = Math.PI / 180;

/** a smooth curve through key points (monotone between them, straight beyond its ends) */
export function pc(k: [number, number][]): (x: number) => number { const n = k.length, h: number[] = [], d: number[] = [], m: number[] = new Array<number>(n).fill(0);
  for (let i = 0; i + 1 < n; i++) { h.push(k[i + 1]![0] - k[i]![0]); d.push((k[i + 1]![1] - k[i]![1]) / h[i]!); }
  if (n === 2) return x => k[0]![1] + d[0]! * (x - k[0]![0]);
  m[0] = d[0]!; m[n - 1] = d[n - 2]!;
  for (let i = 1; i + 1 < n; i++) m[i] = d[i - 1]! * d[i]! <= 0 ? 0 : 3 * (h[i - 1]! + h[i]!) / ((2 * h[i]! + h[i - 1]!) / d[i - 1]! + (h[i]! + 2 * h[i - 1]!) / d[i]!);
  return x => { if (x <= k[0]![0]) return k[0]![1] + m[0]! * (x - k[0]![0]); if (x >= k[n - 1]![0]) return k[n - 1]![1] + m[n - 1]! * (x - k[n - 1]![0]);
    let i = 0; while (x > k[i + 1]![0]) i++; const t = (x - k[i]![0]) / h[i]!, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * k[i]![1] + (t3 - 2 * t2 + t) * h[i]! * m[i]! + (-2 * t3 + 3 * t2) * k[i + 1]![1] + (t3 - t2) * h[i]! * m[i + 1]!; }; }
/** curves end to end: each keeps its own slope where it meets the next (a kink there) */
const pw = (...segs: [number, number][][]) => { const f = segs.map(pc); return (x: number) => { let i = 0; while (i + 1 < segs.length && x > segs[i]![segs[i]!.length - 1]![0]) i++; return f[i]!(x); }; };

// ================================================================== the patchwork
type G = (V | null)[][];
class Work {
  P: V[] = []; F: number[][] = []; tag: Tag[] = []; parent: number[] = []; crease = new Set<string>();
  cP: V[] = []; cF: number[][] = []; cTag: Tag[] = []; vp: number[] = []; ep = new Map<string, number>(); fp: number[] = [];
  private keys = new Map<string, number>(); private cOf = new Map<number, number>();
  constructor(readonly at: (p: V) => V) {}
  key(p: V) { return `${Math.round(p[0] * 10)},${Math.round(p[1] * 10)},${Math.round(p[2] * 10)}`; }
  /** a point of the car as designed (welded with any other at the same place), laid on the stretched frame */
  pt(p: V): number { const k = this.key(p); let i = this.keys.get(k); if (i === undefined) { i = this.P.push(this.at(p)) - 1; this.keys.set(k, i); } return i; }
  has(p: V): number | undefined { return this.keys.get(this.key(p)); }
  private cpt(v: number): number { let c = this.cOf.get(v); if (c === undefined) { c = this.cP.push(this.P[v]!) - 1; this.cOf.set(v, c); this.vp[c] = v; } return c; }
  /** a face that is no cage face's quarter (it has no surface coordinates) */
  lone(f: number[], t: Tag): void { const g = f.filter((v, i) => v !== f[(i + 1) % f.length]); if (new Set(g).size < 3 || g.length < 3) return; this.F.push(g); this.tag.push(t); this.parent.push(this.cF.push(g.map(v => this.cpt(v))) - 1); this.cTag.push(t); this.fp.push(g[0]!); }
  /** a grid of points as a patch, both sides of the car. Its cells are taken two by two from (0, 0); `single` rows or
   *  columns (the index of the first of a pair that is not one) stand alone. tagOf: a cell's tag (null: no face there) */
  patch(g: G, tagOf: (i: number, j: number) => Tag | null, single: { rows?: number[]; cols?: number[] } = {}): number[][][] { const out: number[][][] = [];
    const starts = (n: number, lone: number[]) => { const s: [number, number][] = []; for (let i = 0; i < n;) { const w = lone.includes(i) || i + 1 >= n ? 1 : 2; s.push([i, w]); i += w; } return s; };
    const nr = g.length - 1, nc = g[0]!.length - 1, RS = starts(nr, single.rows ?? []), CS = starts(nc, single.cols ?? []);
    for (const side of [1, -1]) { const I: number[][] = g.map(r => r.map(p => p ? this.pt(side > 0 ? p : [p[0], -p[1], p[2]]) : -1)); out.push(I);
      const cell = (i: number, j: number) => { const t = tagOf(i, j); if (!t) return; const q = [I[i]![j]!, I[i + 1]![j]!, I[i + 1]![j + 1]!, I[i]![j + 1]!]; if (q.some(v => v < 0)) return; this.lone(side > 0 ? q : q.reverse(), side > 0 ? t : { ...t, right: true }); };
      for (const [i, wi] of RS) for (const [j, wj] of CS) {
        if (wi === 2 && wj === 2) { const n9: number[] = []; for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) n9.push(I[i + a]![j + b]!); const tags = [tagOf(i, j), tagOf(i + 1, j), tagOf(i + 1, j + 1), tagOf(i, j + 1)];
          if (n9.every(v => v >= 0) && new Set(n9).size === 9 && tags.every(t => t)) { const at = (a: number, b: number) => side > 0 ? n9[a * 3 + b]! : n9[b * 3 + a]!;
            // the corners in order (a row on, then a column on), the middles of the sides after each, the middle
            const c = [at(0, 0), at(2, 0), at(2, 2), at(0, 2)], m = [at(1, 0), at(2, 1), at(1, 2), at(0, 1)], mid = at(1, 1), tg = side > 0 ? tags : [tags[0]!, tags[3]!, tags[2]!, tags[1]!];
            const k = this.cF.push(c.map(v => this.cpt(v))) - 1; this.cTag.push(tg[0]!); this.fp.push(mid); for (let q = 0; q < 4; q++) this.ep.set(ekey(this.cOf.get(c[q]!)!, this.cOf.get(c[(q + 1) % 4]!)!), m[q]!);
            for (let q = 0; q < 4; q++) { this.F.push([c[q]!, m[q]!, mid, m[(q + 3) % 4]!]); this.tag.push(side > 0 ? tg[q]! : { ...tg[q]!, right: true }); this.parent.push(k); }
            continue; } }
        for (let a = 0; a < wi; a++) for (let b = 0; b < wj; b++) cell(i + a, j + b); } }
    return out; }
  /** a path of points marked as a crease (split shading), both sides */
  hard(pts: (V | null)[]): void { for (const s of [1, -1]) for (let q = 0; q + 1 < pts.length; q++) { const a = pts[q], b = pts[q + 1]; if (!a || !b) continue; const i = this.has([a[0], s * a[1], a[2]]), j = this.has([b[0], s * b[1], b[2]]); if (i !== undefined && j !== undefined && i !== j) this.crease.add(ekey(i, j)); } }
  open(): [number, number, number][] { const m = new Map<string, [number, number, number]>(); this.F.forEach((f, k) => f.forEach((a, q) => { const b = f[(q + 1) % f.length]!, key = ekey(a, b); if (m.has(key)) m.set(key, [0, 0, -1]); else m.set(key, [a, b, k]); })); return [...m.values()].filter(e => e[2] >= 0); }
}

// ================================================================== the car's lines (read off the blueprint)
const AF = DIM.axleF, AR = DIM.axleR, HZ = DIM.hubZ, R = V4.archR, RF = V4.flareR;
/** the centre line's height: the bonnet, the cowl, the screen, the roof, the back window, the deck */
const zC = pw([[105, 690], [200, 762], [400, 850], [800, 914], [1330, 962]], [[1330, 962], [1400, 966]], [[1400, 966], [1740, 1160], [2080, 1312]],
  [[2080, 1312], [2300, 1350], [2550, 1363], [2850, 1352], [3180, 1304]], [[3180, 1304], [3620, 1190], [4060, 1034]], [[4060, 1034], [4490, 1002]]);
/** the rows' stations: along the centre line, along column 5 and along the side (columns 9 and on) */
const XT = [105, 207, 309, 411, 513, 615, 717, 819, 921, 1023, 1125, 1227, 1330, 1400, 1497, 1594, 1691, 1788, 1885, 1982, 2080, 2200, 2320, 2440, 2560, 2680, 2790, 2890, 3035, 3180, 3290, 3400, 3510, 3620, 3730, 3840, 3950, 4060, 4146, 4232, 4318, 4404, 4490];
const XH = [290, 400, 505, 605, 705, 805, 900, 995, 1090, 1190, 1290, 1390, 1490, 1590, 1668, 1746, 1824, 1902, 1980, 2060, 2145, 2250, 2355, 2460, 2565, 2680, 2790, 2890, 3020, 3250, 3331, 3412, 3493, 3575, 3656, 3737, 3818, 3900, 4010, 4125, 4240, 4350, 4470];
const TH_F = [-43, -28, -14, 0, 14, 27, 40], TH_R = [-40, -27, -14, 0, 14, 27, 40];
const ring = (ax: number, th: number, r: number): [number, number] => [ax + r * Math.sin(th * RAD), HZ + r * Math.cos(th * RAD)];
/** the quarter glass's rear point: on the rear arch's first row */
const XQ = AR + RF * Math.sin(TH_R[0]! * RAD);
const XS = [468, 577, ...TH_F.map(t => ring(AF, t, RF)[0]), 1300, 1395, 1470, 1545, 1640, 1720, 1810, 1900, 1990, 2075, 2130, 2160, 2265, 2370, 2475, 2580, 2685, 2790, 2890, 3020, 3150, 3285, ...TH_R.map(t => ring(AR, t, RF)[0]), 4045, 4165, 4290, 4410, 4470];

// ---- column 5 .. 11: each a line along the car, y and z by x
const ySH = pw([[290, 645], [600, 700], [1000, 710], [1400, 690], [1490, 660]], [[1490, 660], [1590, 680]], [[1590, 680], [2145, 470]], [[2145, 470], [2600, 482], [3250, 468]], [[3250, 468], [3900, 580]], [[3900, 580], [4470, 575]]);
const zSH = (x: number) => x > 2145 && x < 3250 ? zC(x) - 12 : zSHk(x);
const zSHk = pw([[290, 700], [380, 760], [600, 816], [1000, 880], [1490, 926]], [[1490, 926], [1590, 952]], [[1590, 952], [1860, 1132], [2145, 1314]], [[2145, 1314], [3250, 1282]], [[3250, 1276], [3575, 1160], [3900, 1014]], [[3900, 1014], [4470, 994]]);
const yCR = pw([[322, 690], [600, 738], [1000, 748], [1400, 728], [1490, 700]], [[1490, 700], [1600, 725]], [[1600, 725], [2150, 515]], [[2150, 515], [2600, 530], [3230, 520]], [[3230, 520], [3600, 590], [3950, 650]], [[3950, 650], [4440, 640]]);
const zCRk = pw([[322, 703], [420, 763], [600, 819], [1000, 883], [1490, 929]], [[1490, 933], [1600, 954]], [[1600, 954], [1870, 1132], [2150, 1304]], [[2150, 1304], [3230, 1268]], [[3230, 1268], [3600, 1148], [3950, 1012]], [[3950, 1012], [4440, 986]]);
const zCR = (x: number) => x > 2150 && x < 3230 ? zC(x) - 26 : zCRk(x);
const yS1 = pw([[362, 752], [600, 802], [950, 804], [1300, 797], [1545, 790], [1720, 800]], [[1720, 800], [2160, 562]], [[2160, 562], [2600, 568], [2890, 562]], [[2890, 562], [3020, 585], [3150, 625], [3285, 680], [XQ, 765]], [[XQ, 765], [3670, 770], [3925, 755], [4290, 722], [4410, 690], [4455, 668]]);
const zS1 = pw([[362, 700], [450, 760], [600, 814], [950, 868], [1300, 904], [1545, 922], [1720, 925]], [[1720, 925], [1940, 1090], [2160, 1250]], [[2160, 1250], [2400, 1280], [2600, 1286], [2800, 1282], [2890, 1270]], [[2890, 1270], [3020, 1235], [3150, 1180], [3285, 1105], [XQ, 985]], [[XQ, 985], [3925, 975], [4455, 970]]);
const yBL = pw([[438, 824], [600, 866], [950, 870], [1300, 854], [1545, 828], [1720, 800]], [[1720, 800], [2890, 802], [3285, 795], [XQ, 765]], [[XQ, 765], [3600, 832], [3925, 838], [4290, 800], [4410, 752], [4475, 697]]);
const zBL = pw([[438, 668], [500, 707], [600, 749], [950, 802], [1300, 853], [1545, 890], [1720, 925]], [[1720, 925], [2890, 937], [3150, 950], [XQ, 985]], [[XQ, 985], [3600, 925], [3925, 915], [4410, 898], [4475, 895]]);
/** column 8: half way between 7 and 9, but its own line on the wings */
const yS2 = pw([[402, 797], [600, 838], [950, 842], [1300, 830], [1545, 812], [1720, 800]], [[1720, 800], [2160, 690]], [[2160, 690], [2890, 690]], [[2890, 690], [3285, 742], [XQ, 765]], [[XQ, 765], [3600, 800], [3925, 800], [4290, 766], [4410, 722], [4465, 686]]);
const zS2 = pw([[402, 688], [480, 740], [600, 788], [950, 842], [1300, 886], [1545, 910], [1720, 925]], [[1720, 925], [1940, 1010], [2160, 1090]], [[2160, 1090], [2600, 1112], [2890, 1110]], [[2890, 1110], [3150, 1068], [3285, 1040], [XQ, 985]], [[XQ, 985], [3600, 958], [3925, 952], [4465, 946]]);
const yU1 = pw([[455, 833], [600, 876], [950, 882], [1300, 866], [1545, 846], [1720, 828]], [[1720, 828], [2890, 828], [XQ, 838], [3670, 870], [3925, 868], [4290, 822], [4410, 766], [4485, 702]]);
const zU1 = pw([[455, 648], [600, 714], [764, 756], [950, 773], [1300, 810], [1545, 850], [1720, 870]], [[1720, 870], [2890, 876], [XQ, 905], [3670, 882], [3925, 850], [4410, 812], [4485, 810]]);
const yWA = pc([[464, 837], [679, 880], [950, 886], [1205, 880], [1545, 850], [2890, 848], [XQ, 874], [3670, 886], [3925, 880], [4165, 843], [4290, 812], [4410, 772], [4490, 705]]);
const zWA = pc([[464, 628], [679, 700], [764, 732], [950, 745], [1205, 742], [1545, 742], [2400, 758], [3285, 768], [3670, 776], [3925, 772], [4410, 738], [4490, 725]]);
/** the side below the waist: how far the flares stand out of the doors' face along the car */
const swell = (x: number) => { const a = Math.max(0, 1 - Math.abs(x - AF) / 520), b = Math.max(0, 1 - Math.abs(x - AR) / 560), s = (t: number) => t * t * (3 - 2 * t); return 40 * Math.max(s(a), s(b)); };
/** the lower side's columns 12 .. 20 between the arches: heights, and widths on the doors */
const LOWZ = [697, 640, 560, 480, 400, 300, 248, 190, 168], LOWY = [848, 847.4, 846.6, 845.8, 845, 832, 850, 846, 812];
/** the door's rear edge leans forward toward its foot (columns 9 ..) */
const DOOR_R = [2890, 2893, 2895, 2893, 2888, 2872, 2845, 2790, 2715, 2715, 2715, 2715];
/** the lip's angles down the back of the front arch and the front of the rear arch (columns 13 .. 20), down the rear arch's back (13 .. 15) */
const LIP_TH = Array.from({ length: 8 }, (_, k) => 40 + k * 76 / 7), LIP_BACK = [40, 53, 65.7];

/** the main grid's point (null: none there). On the front wing the shoulder's columns 8 .. 10 are laid again on its
 *  round (docs/systems/117 §22): the turn from the wing's top to the waist in even steps of some 18 degrees (it was 26,
 *  23, 16, 15), the points stood out on the round by 4 mm; the waist's crease takes the last step */
export function mainPoint(i: number, j: number): V | null { const p = mainPoint0(i, j); if (!p || j < 8 || j > 10 || i < 1 || i > 11) return p;
  const f = i === 1 ? 0.5 : i === 10 ? 0.66 : i === 11 ? 0.33 : 1, o = (k: number) => mainPoint0(i, k)!, sl = (a: V, b: V) => Math.atan2(a[2] - b[2], b[1] - a[1]);
  // a chain of four bands from column 7 to the waist, each turned the same step more than the last (the waist's crease takes a little over half a step)
  const A = o(7), E = o(11), t0 = sl(o(6), A), t1 = sl(E, o(12)), d = (t1 - t0) / 4.6, S = [1, 2, 3, 4].map(k => t0 + k * d), dy = E[1] - A[1], dz = A[2] - E[2], D = Math.hypot(dy, dz), det = Math.cos(S[2]!) * Math.sin(S[3]!) - Math.cos(S[3]!) * Math.sin(S[2]!);
  // the first two bands as long as the chain allows (shorter where the flank under the shoulder is steep)
  for (let k = 1; k > 0.25; k -= 0.05) { const a = 0.186 * D * k, b = 0.214 * D * k, ry = dy - a * Math.cos(S[0]!) - b * Math.cos(S[1]!), rz = dz - a * Math.sin(S[0]!) - b * Math.sin(S[1]!), c = (ry * Math.sin(S[3]!) - rz * Math.cos(S[3]!)) / det, e = (rz * Math.cos(S[2]!) - ry * Math.sin(S[2]!)) / det;
    if (!(c > 0.8 * b && e > 8)) continue; const L = [a, b, c, e], n = j - 7; let y = A[1], z = A[2], u = 0; for (let m = 0; m < n; m++) { y += L[m]! * Math.cos(S[m]!); z -= L[m]! * Math.sin(S[m]!); u += L[m]!; }
    return mixv(p, [lerp(A[0], E[0], u / (a + b + c + e)), y, z], f); }
  return p; }
function mainPoint0(i: number, j: number): V | null {
  // ---- the leading edge: the bonnet's, then back along the lamp's top to its tip
  const LEAD: V[] = [[290, 645, 700], [322, 690, 703], [362, 752, 700], [402, 797, 688], [438, 824, 668], [455, 833, 648], [464, 837, 628], [467, 838, 608], [468, 838, 590]];
  // ---- the deck's corner, carried down the tail's corner
  // (the tail's corner is a large radius in plan: these stand out on it, and the tail's face has a column between its last and them: TAIL_P1)
  const CORNER: V[] = [[4470, 575, 994], [4424, 634, 986], [4413, 680, 970], [4417, 712, 946], [4436, 727, 895], [4446, 732, 810], [4461, 733, 725], [4465, 731, 690]];
  if (j <= 5) { // the top surfaces: between the centre line and column 5, a crowned line across
    const x0 = XT[i]!, x5 = i === 42 ? CORNER[0]![0] : XH[i]!, z0 = zC(x0), y5 = i === 42 ? CORNER[0]![1] : ySH(x5), z5 = i === 0 ? 700 : i === 42 ? CORNER[0]![2] : zSH(x5);
    const bon = i <= 12 ? 1 : i >= 14 ? 0 : 0.5, cr = (283 + (x0 - 105) * 0.095) / y5, tb = [0, cr / 2, cr, cr + 28 / y5, (cr + 28 / y5 + 1) / 2, 1], tr = [0, 0.2, 0.4, 0.6, 0.8, 1], t = lerp(tr[j]!, tb[j]!, bon);
    const sweep = i <= 12 ? Math.pow(t, 2.6) : t * t, crown = i <= 12 ? Math.pow(t, 1.7) : t * t;
    // the bonnet's middle stands 10 mm proud of its flanks (the two lines from the grille's corners to the screen's)
    const proud = i <= 12 ? (j <= 2 ? 10 * (1 - crown) : 0) * Math.min(1, i / 2) * Math.min(1, (13 - i) / 2) : 0;
    return [lerp(x0, x5, sweep), y5 * t, lerp(z0, z5, crown) + proud]; }
  if (i === 0) return j <= 13 ? LEAD[j - 5]! : null;
  if (i === 42) return j <= 12 ? CORNER[j - 5]! : null;
  const xs = XS[i]!;
  if (j <= 11) { // the shoulder's lines down to the waist
    const w = j >= 9 ? 1 : (j - 5) / 4; let x = lerp(XH[i]!, xs, w); if (i < 3) x = lerp(LEAD[j - 5]![0], lerp(XH[3]!, XS[3]!, w), i / 3);
    if (i >= 27 && i <= 30 && j >= 9) x = lerp(DOOR_R[j - 9]!, XS[31]!, (i - 27) / 4);
    if ((i === 14 || i === 31) && (j === 7 || j === 8)) return mainPoint(i, 9);   // the side glass's points: the three lines meet
    if (j === 8 && i > 14 && i < 31) return mixv(mainPoint(i, 7)!, mainPoint(i, 9)!, 0.5);   // the glass is flat between its top edge and the belt
    switch (j) { case 6: return [x, yCR(x), zCR(x)]; case 7: return [x, yS1(x), zS1(x)]; case 8: return [x, yS2(x), zS2(x)]; case 9: return [x, yBL(x), zBL(x)]; case 10: return [x, yU1(x), zU1(x)]; default: return [x, yWA(x), zWA(x)]; } }
  // ---- below the waist
  const k = j - 12;
  const arch = (ax: number, th: number, r: number, y: number): V => { const [x, z] = ring(ax, th, r); return [x, y, z]; };
  if (i <= 2) { if (j > 13) return null; const a = LEAD[j - 5]!, c = arch(AF, TH_F[0]!, j === 12 ? RF : R, j === 12 ? 890 : 889); return i === 2 ? c : [lerp(a[0], c[0], 0.5) + (j === 13 ? -2 : 0), lerp(a[1], c[1], 0.62), j === 13 ? 590 : lerp(a[2], c[2], 0.5) + 14]; }
  for (const [i0, ax, TH] of [[2, AF, TH_F], [31, AR, TH_R]] as const) if (i > i0 && i < i0 + 6) return j === 12 ? arch(ax, TH[i - i0]!, RF, 890) : j === 13 ? arch(ax, TH[i - i0]!, R, 889) : null;
  // the lip down an arch's side, and the rows between it and the next line across
  const lipF = (th: number): V => arch(AF, th, R, 889), lipRf = (th: number): V => arch(AR, -th, R, 889), nom = (x: number): V => [x, LOWY[k]! + swell(x) * (k >= 5 ? 0.85 : 1), k === 0 ? zWA(x) - 45 : LOWZ[k]!];
  const relax = (lip: V, x: number, t: number): V => { const n = nom(x), s = Math.min(1, t * 2); return [x, lerp(lip[1], n[1], s), lerp(lip[2], n[2], s)]; };
  if (i >= 8 && i <= 12) { const lip = j === 12 ? arch(AF, 40, RF, 890) : lipF(LIP_TH[j - 13]!), t = (i - 8) / 4; return i === 8 ? lip : relax(lip, lerp(lip[0], 1545 + (j >= 17 ? 6 : 0), t), t); }
  if (i > 12 && i < 27) { const n = nom(lerp(1545 + (j >= 17 ? 6 : 0), DOOR_R[Math.min(11, j - 9)]!, (xs - 1545) / (2890 - 1545))); return n; }
  if (i >= 27 && i <= 31) { const lip = j === 12 ? arch(AR, -40, RF, 890) : lipRf(LIP_TH[j - 13]!), t = (31 - i) / 4; return i === 31 ? lip : relax(lip, lerp(lip[0], DOOR_R[Math.min(11, j - 9)]!, t), t); }
  if (i >= 37 && i <= 41) { if (j > 15) return null; const t = (i - 37) / 4, lip = j === 12 ? arch(AR, 40, RF, 890) : arch(AR, LIP_BACK[j - 13]!, R, 889), x = lerp(lip[0], 4410, t);
    const zEnd = [690, 640, 572, 505][k]!, y = lerp(lip[1], yWA(4410) + [3, 6, 8, 8][k]!, t * t); return [x, i === 37 ? lip[1] : y, lerp(lip[2], zEnd, t)]; }
  return null; }

// ================================================================== the tags
const T = (panel: string, mat: Mat = 'paint', region: Region = 'shell', x: Partial<Tag> = {}): Tag => ({ region, mat, panel, ...x });
function mainTag(i: number, j: number, glass: GlassId | null): Tag | null {
  const gl = (panel: string): Tag => !glass || (glass === 'noQuarter' && panel === 'quarterGlass') ? T(panel, 'paint', 'shell', { was: 'glass' }) : glass === 'louvre' && panel === 'rearWindow' ? T(panel, 'grille', 'shell', { was: 'glass' }) : T(panel, 'glass');
  if (j < 5) return i < 12 ? T('bonnet') : i < 13 ? T('cowl', 'dark') : i < 20 ? gl('windscreen') : i < 29 ? T('roof') : i < 37 ? gl('rearWindow') : T('bootLid');
  if (j < 7) return i < 12 ? T('wingF') : i < 20 ? T('pillarA') : i < 29 ? T('roof') : i < 37 ? T('pillarC') : T('wingR');
  if (j < 9) return i < 12 ? T('wingF') : i < 14 ? T('door') : i < 26 ? gl('doorGlass') : i < 27 ? T('pillarB', 'dark') : i < 31 ? gl('quarterGlass') : T('wingR');
  if (j >= 17) return i < 8 ? null : T('sill');
  return i < 12 ? T('wingF') : i < 27 ? T('door') : T('wingR'); }

// ================================================================== the shell
const isArch = (p: V, ax: number, hz: number) => Math.abs(Math.hypot(p[0] - ax, p[2] - hz) - R) < 2.5 && Math.abs(p[1]) > 600;

export function buildShellV4(o: V4Opts = {}): Shell959 { const fr = frameOf(o.dims), W = new Work(fr.at), glass = o.glass ?? null;
  const NR = V4.rows, NC = V4.cols, main: G = Array.from({ length: NR + 1 }, (_, i) => Array.from({ length: NC + 1 }, (_, j) => mainPoint(i, j)));
  const MI = W.patch(main, (i, j) => mainTag(i, j, glass));
  // ---- the tail's face: the top surface's columns 0 .. 6 carried down, its rows the side's columns 6 .. 12 round the corner
  const TZ = [1002, 978, 950, 895, 810, 725, 690], tail: G = TZ.map((z, k) => { if (k === 0) return [...main[42]!.slice(0, 6), main[42]![6]!, main[42]![6]!]; const c3 = [0, 338, 345, 360, 330, 303, 300][k]!, ys = [0, 115, 230, c3, 455, 574];
    const sc = [0.5, 0.6, 0.7, 0.85, 1, 1, 1][k]!, x0 = tailX(0, z); return [...ys.map(y => [x0 - (x0 - tailX(y, z)) * sc, y, z] as V), [TAIL_P1[k]!, 650, z] as V, main[42]![6 + k]!]; });
  W.patch(tail, (k, j) => k < 3 ? T(j < 5 ? 'bootLid' : 'wingR') : k === 3 && j === 6 ? null : k < 5 ? (j < 3 ? T('bootLid') : T('tailPanel', 'paint', 'shell', { socket: 'tailLamp' })) : j < 3 ? T('bootLid') : T('tailPanel'));
  // the lamps' housing's outer top corner is cut off (the tail lamp close-up): that cell is laid as two triangles, the housing's and the wing's
  for (const sd of [1, -1]) { const v = (k: number, j: number) => { const q = tail[k]![j]!; return W.pt([q[0], sd * q[1], q[2]]); }, a = v(3, 6), c = v(4, 6), d = v(4, 7), e = v(3, 7), r = sd < 0 ? { right: true } : {};
    W.lone(sd > 0 ? [a, c, d] : [a, d, c], { ...T('tailPanel', 'paint', 'shell', { socket: 'tailLamp' }), ...r }); W.lone(sd > 0 ? [a, d, e] : [a, e, d], { ...T('wingR'), ...r }); }
  const { bumperF, bumperR } = bumpers(W, main, tail);
  const nSub = W.F.length;
  for (const [f, t] of bumperF.extra ?? []) { W.F.push(f); W.tag.push(t); }

  // ---- creases: the character lines and the panels' hard edges
  const col = (j: number, i0: number, i1: number) => main.slice(i0, i1 + 1).map(r => r[j] ?? null), row = (i: number, j0: number, j1: number) => main[i]!.slice(j0, j1 + 1);
  W.hard(col(11, 0, 42)); W.hard(col(17, 8, 31)); W.hard(col(19, 8, 31)); W.hard(col(16, 8, 31));   // the waist, the door's foot, the skirt's edge, the lower crease
  W.hard(col(6, 13, 37)); W.hard(row(42, 0, 6)); W.hard(row(42, 6, 8)); W.hard([main[42]![6]!, tail[1]![6]!, tail[1]![7]!]); W.hard(col(9, 31, 42)); W.hard(col(18, 8, 31));   // the roof's edge down both pillars; the deck's trailing edge
  W.hard(row(0, 0, 13));   // the leading edge
  W.hard(tail[5]!); W.hard(tail[3]!.slice(3, 7));   // the tail lamps' foot (the waist carried round), their top
  for (const bm of [bumperF, bumperR]) for (const p of bm.hard) W.hard(p);

  // ---- the arches' lips (a return of 16 mm round each opening), the wells, the underside
  const hubs = [fr.archF, fr.archR];
  for (const [u, v, k] of W.open()) { const a = W.P[u]!, b = W.P[v]!; for (const [ax, hz] of hubs) if (isArch(a, ax, hz) && isArch(b, ax, hz)) { const s = a[1] > 0 ? 1 : -1, inw = (p: V): V => { const q = (R - 9) / R; return [ax + (p[0] - ax) * q, p[1] - s * 18, hz + (p[2] - hz) * q]; };
      const t = W.tag[k]!; W.F.push([v, u, W.P.push(inw(a)) - 1, W.P.push(inw(b)) - 1]); W.tag.push({ region: t.region, mat: 'paint', panel: 'archLip', right: s < 0 }); W.crease.add(ekey(u, v)); } }
  const well = (ax: number, hz: number, s: number, region: Region) => { const n = 14, r = R - 9, y0 = s * (889 - 18) * fr.kY, y1 = s * 560 * fr.kY, A: number[] = [], B: number[] = [];
    for (let q = 0; q <= n; q++) { const th = (-112 + 224 * q / n) * RAD, x = ax + r * Math.sin(th), z = hz + r * Math.cos(th); A.push(W.P.push([x, y0, z]) - 1); B.push(W.P.push([x, y1, z]) - 1); }
    const hub = W.P.push([ax, y1, hz]) - 1, t: Tag = { region, mat: 'dark', panel: 'wheelWell', right: s < 0 };
    for (let q = 0; q < n; q++) { const f = [A[q]!, A[q + 1]!, B[q + 1]!, B[q]!], g = [B[q]!, B[q + 1]!, hub]; W.F.push(s > 0 ? f : f.reverse()); W.tag.push(t); W.F.push(s > 0 ? g : g.reverse()); W.tag.push(t); } };
  for (const s of [1, -1]) { well(hubs[0]![0], hubs[0]![1], s, 'shell'); well(hubs[1]![0], hubs[1]![1], s, 'shell'); }
  const noseLeadIdx = inner(W, main, tail, bumperF.top, fr.kY);
  // the openings' insides: the lids' undersides, the shuts round each opening, the engine bay's and the boot's tubs
  const cl = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), z0 = fr.ride;
  opening(W, nSub, t => t.panel === 'bonnet', 'bonnet', { thick: 22, jamb: 26, skin: false, noWall: noseLeadIdx, tub: p => { const y = cl(p[1], -560 * fr.kY, 560 * fr.kY); return [cl(p[0], fr.x(noseWallX(y / fr.kY)), fr.x(1392)), y, 330 + z0]; } });
  opening(W, nSub, t => t.panel === 'bootLid', 'bootLid', { thick: 20, jamb: 24, skin: true, tub: p => [cl(p[0], fr.x(4078), fr.x(4545)), cl(p[1], -540 * fr.kY, 540 * fr.kY), 600 + z0] });
  for (const right of [false, true]) opening(W, nSub, t => (t.panel === 'door' || t.panel === 'doorGlass') && !!t.right === right, 'door', { thick: 0, jamb: 48, skin: false, right });
  // the underside: every open edge low on the car is on the floor's outline; each is joined to the centre line
  { const centre = new Map<string, number>(), cOf = (v: number) => { const p = W.P[v]!; if (Math.abs(p[1]) < 1e-6) return v; const key = `${Math.round(p[0] * 10)},${Math.round(p[2] * 10)}`; let c = centre.get(key); if (c === undefined) { c = W.P.push([p[0], 0, p[2]]) - 1; centre.set(key, c); } return c; };
    for (const [u, v, k] of W.open()) { const a = W.P[u]!, b = W.P[v]!, t = W.tag[k]!; if (k >= nSub || Math.max(a[2], b[2]) > 400 + fr.ride || hubs.some(([ax, hz]) => isArch(a, ax, hz) && isArch(b, ax, hz))) continue;
      // the exhaust's cut-out in the rear bumper's foot (its edge stands above the foot): roofed straight in under the car.
      // Joined to the centre line it made a sheet across the bumper's middle, through the plate's recess (docs/systems/117 §21)
      if (t.region === 'bumperR' && Math.max(a[2], b[2]) > 330 + fr.ride) { W.F.push([v, u, W.P.push([a[0] - 160, a[1], a[2]]) - 1, W.P.push([b[0] - 160, b[1], b[2]]) - 1]); W.tag.push({ region: t.region, mat: 'dark', panel: 'floor', right: a[1] + b[1] < 0 }); W.crease.add(ekey(u, v)); continue; }
      const cu = cOf(u), cv = cOf(v), f = [v, u, cu, cv].filter((w, q, l) => l.indexOf(w) === q); if (f.length < 3) continue; W.F.push(f); W.tag.push({ region: t.region, mat: 'dark', panel: 'floor', right: a[1] + b[1] < 0 }); W.crease.add(ekey(u, v)); } }

  // ---- the hard folds of the helper faces, and where the material changes
  const P = W.P, F = W.F, tag = W.tag, crease = W.crease;
  { const helper = (t: Tag) => /archLip|wheelWell|floor|Inner$|Shut$|Wall$/.test(t.panel), cls = (t: Tag) => { const m = t.was === 'glass' ? 'glass' : t.mat; return m === 'paint' || m === 'dark' ? 'body' : m; }, first = new Map<string, number>(), nrm = F.map(f => unit(faceNormal(P, f)));
    F.forEach((f, k) => f.forEach((a, q) => { const key = ekey(a, f[(q + 1) % f.length]!), o2 = first.get(key); if (o2 === undefined) { first.set(key, k); return; } const d = nrm[o2]![0] * nrm[k]![0] + nrm[o2]![1] * nrm[k]![1] + nrm[o2]![2] * nrm[k]![2];
      if (cls(tag[o2]!) !== cls(tag[k]!) || tag[o2]!.region !== tag[k]!.region || ((helper(tag[o2]!) || helper(tag[k]!)) && d < 0.9) || (tag[o2]!.mat !== tag[k]!.mat && d < 0.94)) crease.add(key); })); }
  const N = cornerNormals(P, F, crease);

  // ---- the drawn lines
  const pts = (g: (V | null)[]) => g.filter((p): p is V => !!p).map(fr.at), L = (kind: ShellLine['kind'], name: string, g: (V | null)[], w?: number): ShellLine => ({ kind, name, pts: pts(g), ...(w ? { w } : {}) });
  const lines: ShellLine[] = [L('bonnet', 'bonnetSide', col(5, 0, 12)), L('bonnet', 'bonnetBack', row(12, 0, 5)), L('door', 'doorFront', row(12, 9, 17)), L('door', 'doorFoot', col(17, 12, 27)), L('door', 'doorRear', row(27, 9, 17)),
    L('boot', 'bootSide', [...col(5, 37, 42), ...tail.slice(1, 4).map(r => r[5]!)]), L('boot', 'bootLamp', [tail[6]![7]!, tail[5]![7]!, tail[4]![7]!, tail[3]![6]!, tail[3]![5]!, tail[3]![4]!, tail[3]![3]!, tail[4]![3]!, tail[5]![3]!, tail[6]![3]!]), L('boot', 'bootBack', row(37, 0, 5)),
    L('glass', 'screen', [...row(13, 0, 5), ...col(5, 13, 20), ...row(20, 0, 5).reverse()], 1.7), L('glass', 'backWindow', [...row(29, 0, 5), ...col(5, 29, 37), ...row(37, 0, 5).reverse()], 1.7),
    L('glass', 'sideGlass', [...col(7, 14, 31), ...col(9, 14, 31).reverse()], 1.7), L('glass', 'pillarB', row(26, 7, 9)), L('glass', 'pillarB2', row(27, 7, 9)),
    L('crease', 'waist', col(11, 0, 42), 0.6), L('crease', 'lowerCrease', col(16, 8, 31), 0.5), L('crease', 'bonnetRise', col(2, 1, 12), 0.5),
    L('panel', 'wingDoor', row(12, 6, 9)), L('panel', 'sillTop', col(17, 8, 12)), L('panel', 'sillTopR', col(17, 27, 31)),
    ...bumperF.lines.map(([n, g]) => L('bumper', n, g)), ...(bumperF.drawn ?? []).map(([name, pts]): ShellLine => ({ kind: 'bumper', name, pts })), ...bumperR.lines.map(([n, g]) => L('bumper', n, g))];

  // ---- as a shell of the shared kind: the "cage" is the cells two by two, the "fine" mesh is the points as placed
  const M: number[][] = Array.from({ length: NR / 2 + 1 }, (_, a) => Array.from({ length: NC / 2 + 1 }, (_, b) => { const v = MI[0]![a * 2]![b * 2]!; return v < 0 ? -1 : W.vp.indexOf(v); }));
  const cage: Cage959 = { P: W.cP, F: W.cF, sharp: new Map(), tag: W.cTag, M, W: [], crease: new Set(), lines: [], loops: {}, mirror: [] };
  const fine: Fine = { P, F: F.slice(0, nSub) as Fine['F'], parent: W.parent, vp: W.vp, ep: W.ep, fp: W.fp, hard: new Set() };
  return { P, F, tag, N, crease, lines, loops: {}, cage, fine, nSub }; }

/** the front bumper's top inner edge across the nose (the lamps' and the grille's foot), centre line to the lamp's tip */
const TOPX = [85, 85, 88, 128, 160, 222, 304, 392, 420], TOPY = [0, 130, 260, 385, 470, 610, 728, 797, 812];
export const noseFoot = (): V[] => [...TOPX.map((x, s) => [x, TOPY[s]!, 590] as V), mainPoint(0, 13)!];
/** the leading edge: the bonnet's, then the wing's along the lamp's top to its tip (the main grid's row 0) */
export const noseLead = (): V[] => Array.from({ length: 14 }, (_, j) => mainPoint(0, j)!);
/** the row behind the leading edge (the bonnet's and the wing's first row of points) */
export const noseSecond = (): V[] => Array.from({ length: 14 }, (_, j) => mainPoint(1, j)!);
/** the tail's face's column at y 650, where the corner's radius starts (x by the face's rows) */
const TAIL_P1 = [0, 4438, 4456, 4470, 4490, 4517, 4522];
/** a point of the tail's face and round its corner (docs/systems/117 §22), for what is laid on it: `w` is the place
 *  across (y, to the column at 650) and beyond it the way along the skin round the corner (mm), z the height (690 .. 895) */
export function tailSkin(w: number, z: number): V { const ZS = [895, 810, 725, 690], zc = Math.max(690, Math.min(895, z)); let k = 0; while (k < 2 && zc < ZS[k + 1]!) k++; const t = (ZS[k]! - zc) / (ZS[k]! - ZS[k + 1]!);
  const at = (q: number): V[] => { const zq = ZS[q]!, x0 = tailX(0, zq), sc = q === 0 ? 0.85 : 1, f = (y: number): V => [x0 - (x0 - tailX(y, zq)) * sc, y, zq]; return [f(Math.min(w, 574)), f(574), [TAIL_P1[q + 3]!, 650, zq], mainPoint(42, 9 + q)!, mainPoint(41, 9 + q)!]; };
  const A = at(k), B = at(k + 1), P = A.map((a, i) => mixv(a, B[i]!, t)); if (w <= 574) return [P[0]![0], w, z];
  let d = w - 574; for (let i = 1; i + 1 < P.length; i++) { const l = len(sub(P[i + 1]!, P[i]!)); if (d <= l || i + 2 === P.length) return mixv(P[i]!, P[i + 1]!, d / l); d -= l; } return P[4]!; }
/** the tail's face: how far back it is at a place across and a height */
export const tailX = (y: number, z: number) => 4490 + (1002 - z) * 0.35 - 95 * Math.pow(Math.abs(y) / 700, 3.2);
/** the rear plate's recess as a step in the bumper (docs/systems/117 §21): from the face's fullest line down to its foot,
 *  wider and taller than the plate's plinth, so the plate sits on its floor */
const PLATE_STEP = true;
/** the front bumper's grid of points (rows from the centre line round the corner to the arch, columns down its section) */
export function frontGrid(): V[][] {
  // Rows 0 .. 8 from the centre line round the corner (9 .. 11 the seam's, to the arch); columns down the section: 0 the
  // seam under the lamps, 1 the ledge's edge, 2, 3 its roll, 4 the small ducts' top, 5 the bar's foot (the ducts' foot,
  // the intake's top; outboard the crease along the pockets' top), 6 .. 8 inside the openings, 9 the face's foot (the
  // openings' foot, the lip's top), 10 the lip's edge, 11 under it.
  // The openings' places are read off the museum car's photograph through its camera (docs/systems/117 §21): the rows
  // stand on their sides (y 172 and 378 the small duct and the intake's side, 410, 600 and 757 the pocket's surround and
  // its bar, x 403 the corner duct's surround), the columns on their tops and feet.
  const seam = [mainPoint(0, 13)!, mainPoint(1, 13)!, mainPoint(2, 13)!];
  const FY = [0, 160, 336, 378, 410, 600, 757, 800, 824], FX = [10, 10, 21, 27, 33, 88, 222, 296, 403];
  // above the bar's foot the pocket's rows stand where the lamps' foot has them (shorter cells along the ledge's narrow roll)
  const FYU = [0, 160, 336, 378, 470, 610, 735, 800, 824], FXU = [10, 10, 21, 27, 45, 92, 190, 296, 403];
  /** a row's heights down the section (columns 1 .. 11) */
  const ZF = [590, 579, 558, 534, 462, 420, 360, 310, 265, 172, 160], ZP = [590, 579, 558, 534, 444, 388, 355, 321, 265, 172, 160], SIDE_Z = [590, 572, 552, 530, 500, 465, 415, 365, 315, 265, 174, 160];
  const rowZ = (s: number, c: number): number => { if (c <= 4) return s <= 5 ? ZF[c - 1]! : lerp(ZF[c - 1]!, SIDE_Z[c]!, (s - 5) / 4); if (c >= 9) return s <= 6 ? ZF[c - 1]! : lerp(ZF[c - 1]!, SIDE_Z[c]!, (s - 6) / 3);
    return s <= 3 ? ZF[c - 1]! : s <= 6 ? ZP[c - 1]! : s === 7 ? lerp(ZP[c - 1]!, SIDE_Z[c]!, 0.4) : SIDE_Z[c]!; };
  /** how far back of the face's front a point stands: the ledge and its roll, the face leaning back under the bar, the lip */
  const back = (c: number, z: number) => c === 1 ? 36 : c === 2 ? 17 : c <= 4 ? 5 : c === 10 ? 28 : c === 11 ? 70 : 5 + Math.max(0, 462 - z) * 0.33;
  const front: V[][] = Array.from({ length: 12 }, (_, s) => Array.from({ length: 12 }, (_, c): V => {
    if (s < 9) { if (c === 0) return [TOPX[s]!, TOPY[s]!, 590];
      // the intake's top corner is round (two facets): the grid's point inside the corner stands on its arc, and the cell
      // in the corner stays the bumper's skin. The intake's side splays out a little toward its foot (the blueprint's front view)
      if (s === 2 && c === 6) return [25.5 + back(6, 450) * 0.9, 366, 450];
      const z = rowZ(s, c), dx = back(c, z), turn = Math.min(1, s / 7), lean = c <= 4 || c >= 10 ? 1 - 0.35 * turn : s <= 4 ? 1 - 0.35 * turn : 0.8 * (8 - s) / 4, splay = s === 3 && c >= 5 ? Math.min(12, 12 * (462 - z) / 197) : 0; return [(c <= 4 ? FXU : FX)[s]! + dx * lean, (c <= 4 ? FYU : FY)[s]! + splay + (c >= 5 ? -dx * 0.15 * turn : 0), z]; }   // (the face under the bar leans back, and in a little at the corner: 10 mm at its foot in the blueprint's front view)
    const top = seam[s - 9]!, th = 43 + c * 6.67, lipP: V = [AF - R * Math.sin(th * RAD), 889, HZ + R * Math.cos(th * RAD)];
    if (s === 11) return c === 0 ? top : lipP;
    if (c === 0) return top; const z = SIDE_Z[c]!, bulge = [0, 4, 7, 9, 10, 10, 10, 8, 6, 5, 18, 2][c]! - (c >= 6 && c <= 9 ? 12 * (462 - z) / 197 : 0);
    if (s === 9) return [top[0] + (c >= 6 ? 6 : 0) - (c === 10 ? 10 : 0), top[1] + bulge - (c >= 9 ? 4 : 0), z];
    const x8 = seam[0]![0] + (c >= 6 ? 6 : 0) - (c === 10 ? 10 : 0), y8 = seam[0]![1] + bulge - (c >= 9 ? 4 : 0), t = c >= 5 && c <= 9 ? 0.72 : 0.5; return [lerp(x8, lipP[0], t), lerp(y8, lipP[1], Math.min(1, t + 0.12)), c >= 5 && c <= 9 ? z : lerp(z, lipP[2], t)]; }));   // (the corner duct's rear side upright: the columns keep their heights to it)
  return front; }
// ================================================================== the bumpers
interface Bumper { hard: (V | null)[][]; lines: [string, (V | null)[]][]; /** the top inner edge across the nose, centre to the lamp's tip */ top: V[]; /** faces that are no part of the skin (laid in after it) */ extra?: [number[], Tag][]; /** lines given as laid (not put through the frame again) */ drawn?: [string, V[]][] }
function bumpers(W: Work, main: G, tail: G): { bumperF: Bumper; bumperR: Bumper } {
  // ---- the front bumper (its grid: frontGrid)
  const seam = [main[0]![13]!, main[1]![13]!, main[2]![13]!], front: G = frontGrid();
  // (the lip's middle, under the intake, is its tray: the same faces in a lighter grey, so that it reads)
  W.patch(front, (s, c) => c >= 9 ? (c === 9 && s < 3 ? T('lipTray', 'trim', 'bumperF') : T('lipF', 'dark', 'bumperF')) : T('bumperF', 'paint', 'bumperF'));
  // its openings, sunk: the middle intake, the pockets beside it, the small ducts in the bar
  const cells = (s0: number, s1: number, c0: number, c1: number) => { const out: V[][] = []; for (let s = s0; s < s1; s++) for (let c = c0; c < c1; c++) out.push([front[s]![c]!, front[s + 1]![c]!, front[s + 1]![c + 1]!, front[s]![c + 1]!]); return out; };
  const idxOf = (cs: V[][]) => { const S = new Set<number>(); for (const sd of [1, -1]) { const ix = cs.map(c => c.map(p => W.has([p[0], sd * p[1], p[2]])!)); W.F.forEach((f, k) => { if (f.length === 4 && ix.some(c => c.every(v => f.includes(v)))) S.add(k); }); } return S; };
  sink(W, cells(0, 3, 5, 9).filter((_, i) => i !== 8), 48, 6, 'intakeRim', T('intake', 'grille', 'bumperF'), true);   // (but the cell in its top corner)
  // the pocket: a surround standing proud, a bar across its middle; mesh in its inner half, the fog lamp's dark recess in its outer
  const meshHalf = idxOf(cells(4, 5, 5, 9)), pk = sink(W, cells(4, 6, 5, 9), 55, 3, 'pocketRim', T('pocket', 'dark', 'bumperF'), false, { frame: [7, 24], round: 22, ring: 'bumperF' }), drawn: [string, V[]][] = pk.outline.map(l => ['pocketFoot', l]);
  for (const k of meshHalf) W.tag[k] = { ...W.tag[k]!, mat: 'grille', panel: 'pocketMesh' };
  const extra: [number[], Tag][] = [];
  for (const sd of [1, -1]) { const v = (s: number, c: number) => W.has([front[s]![c]![0], sd * front[s]![c]![1], front[s]![c]![2]])!, P = (m: Map<number, number>, s: number, c: number) => W.P[m.get(v(s, c))!]!;
    const al = unit(sub(P(pk.frame, 6, 5), P(pk.frame, 4, 5))), hw = 20, tg: Tag = { region: 'bumperF', mat: 'paint', panel: 'pocketBar', right: sd < 0 }, put = (pts: V[]) => { const f = pts.map(p => W.P.push(p) - 1); extra.push([sd > 0 ? f : f.reverse(), tg]); };
    const fT = P(pk.frame, 5, 5), fB = P(pk.frame, 5, 9), mT = P(pk.floor, 5, 5), mB = P(pk.floor, 5, 9), o = (p: V, k: number) => add(p, mul(al, k * hw));
    put([o(fT, -1), o(fB, -1), o(fB, 1), o(fT, 1)]); put([o(fT, -1), o(mT, -1), o(mB, -1), o(fB, -1)]); put([o(fT, 1), o(fB, 1), o(mB, 1), o(mT, 1)]); }
  for (const l of sink(W, cells(1, 3, 4, 5), 30, 2, 'ductRim', T('duct', 'dark', 'bumperF'), false, { frame: [6, 15], round: 11, ring: 'bumperF' }).outline) drawn.push(['ductFoot', l]);
  for (const l of sink(W, cells(8, 10, 5, 9), 30, 3, 'sideDuctRim', T('sideDuct', 'grille', 'bumperF'), false, { frame: [6, 20], round: 12, seg: 1, ring: 'bumperF' }).outline) drawn.push(['sideDuctFoot', l]);   // the upright duct ahead of the wheel
  // the brake duct's slot in the lip under the pocket: a flush surround, the slot's corners cut, its inside a lighter grey; a bar down its middle (a line)
  { const sl = sink(W, cells(4, 6, 9, 10), 22, 3, 'lipSlotRim', T('lipSlot', 'trim', 'bumperF'), false, { frame: [0, 27], round: 10, seg: 1, ring: 'lipF', mat: 'dark' });
    for (const sd of [1, -1]) { const at = (c: number) => { const p = front[5]![c]!, i = sl.floor.get(W.has([p[0], sd * p[1], p[2]])!); return i === undefined ? null : W.P[i]!; }, a = at(9), e = at(10); if (a && e) drawn.push(['lipSlotBar', [a, e]]); } }
  const bumperF: Bumper = { hard: [front.map(r => r[9]!), front.map(r => r[10]!), front.slice(3, 9).map(r => r[5]!), front.slice(0, 10).map(r => r[1]!), front[9]!.slice(0, 6), front[8]!.slice(0, 2)],
    lines: [['bumperFSeam', seam], ['lipTop', front.map(r => r[9]!)]], top: front.slice(0, 10).map(r => r[0]!), extra, drawn };

  // ---- the rear bumper (docs/systems/117 §22): its section from the blueprint's side view, its openings and its corner
  //      from the blue car's photograph through its camera. Rows from the centre line: 1 the plate's recess's side,
  //      2 .. 4 the exhaust's pocket, 5 where the corner starts, 6 .. 8 round the corner, 9 the upright seam, 10 .. 13
  //      along the side to the arch. Columns down the section: 0 the seam under the tail panel, 1 the ledge's edge, 2 its
  //      roll, 3 the face's top, 4 the upright face, 5 its foot (the fullest line: the side's seam carried round), 6, 7 the
  //      valance tucking under from it, 8 where it turns under, 9 its foot
  const RY = [0, 200, 270, 395, 520, 574], rx = pc([[0, 4656], [230, 4655], [300, 4653], [455, 4638], [574, 4602]]);
  const RSEC: [number, number][] = [[0, 690], [-38, 689], [-16, 674], [-2, 640], [2, 575], [2, 510], [-20, 458], [-40, 395], [-62, 338], [-90, 312]], NCR = RSEC.length;
  const side = [41, 40, 39, 38, 37].map(i => main[i]!), upright = [12, 13, 14, 15].map(j => main[41]![j]!);
  /** the seam's point a column ends on (the upright seam has the side's four lines); under it the bumper's side stands out of the body's */
  const SEAM = [0, 0, 0, 1, 2, 3], LOWZ8 = [460, 395, 334, 302], LOWY8 = [792, 800, 795, 780], LIPTH = [71, 80, 90, 96.5];
  const at8 = (c: number): V => c <= 5 ? upright[SEAM[c]!]! : [4410, LOWY8[c - 6]!, LOWZ8[c - 6]!];
  /** round the corner in plan, from a column's point at row 5 to its point at the seam, three rows between. Over the
   *  fullest line every column turns at the same rate into the seam (the heading from 15 to 80 degrees off straight
   *  across); under it the corner is squarer and tight: an edge down the valance (row 7) */
  const TH0 = 15 * RAD, TH1 = 80 * RAD, SQ: [number, number][] = [[0.05, 0.45], [0.2, 0.85], [0.55, 0.97]];
  const turn = (c: number, t: number): V => { const a: V = [rx(574) + RSEC[c]![0], 574, RSEC[c]![1]], e = at8(c), th = lerp(TH0, TH1, t / 4);
    const rnd = [(Math.cos(TH0) - Math.cos(th)) / (Math.cos(TH0) - Math.cos(TH1)), (Math.sin(th) - Math.sin(TH0)) / (Math.sin(TH1) - Math.sin(TH0))], w = Math.max(0, Math.min(1, (c - 5) / 3)), kx = lerp(rnd[0]!, SQ[t - 1]![0], w), ky = lerp(rnd[1]!, SQ[t - 1]![1], w);
    return [lerp(a[0], e[0], kx), lerp(a[1], e[1], ky), lerp(a[2], e[2], t / 4)]; };
  const rear: G = Array.from({ length: 14 }, (_, s) => Array.from({ length: NCR }, (_, c): V | null => {
    if (s < 6) { if (c === 0) return tail[6]![s]!; const [dx, z] = RSEC[c]!, ys = tail[6]![s]![1], y = c >= 4 ? RY[s]! : lerp(ys, RY[s]!, c / 4); return [rx(y) + dx, y, z]; }
    // round the corner (rows 6 and 7 stand on the tail's last column and its corner) the ledge narrows to nothing at the seam's top
    if (s <= 8) { const base = s === 8 ? mixv(tail[6]![7]!, upright[0]!, 0.6) : tail[6]![s]!, c3 = turn(3, s - 5); if (c === 0) return s === 8 ? upright[0]! : base;
      if (c === 1) { const q = mixv(base, c3, 0.3); return [q[0], q[1], 689]; } if (c === 2) { const q = mixv(base, c3, 0.72); return [q[0], q[1], 674]; } return turn(c, s - 5); }
    if (s === 9) return at8(c);
    if (c < 5) return null; const top = side[s - 9]![15]!; if (c === 5) return top;
    const th = LIPTH[c - 6]!, lipP: V = [AR + R * Math.sin(th * RAD), 889, HZ + R * Math.cos(th * RAD)], t = (s - 9) / 4, e = at8(c);
    return s === 13 ? lipP : [lerp(e[0], lipP[0], t), lerp(e[1], lipP[1], Math.sqrt(t)), lerp(e[2], lipP[2], t * t)]; }));
  // laid with its columns as the patch's rows, so that it faces out
  const rearT: G = rear[0]!.map((_, c) => rear.map(r => r[c] ?? null));
  W.patch(rearT, () => T('bumperR', 'paint', 'bumperR'));
  // the plate's recess across the middle: a notch through the step, its floor the valance's own plane carried up (the plate stands on it)
  if (PLATE_STEP) { const mv = sink(W, [5, 6, 7].map(c => [rear[0]![c]!, rear[1]![c]!, rear[1]![c + 1]!, rear[0]![c + 1]!]), 12, 3, 'plateRim', T('bumperR', 'paint', 'bumperR'), false, { across: true });
    for (const sd of [1, -1]) for (const q of [0, 1]) for (const c of [5, 6, 7, 8]) { const o = rear[q]![c]!, v = W.has([o[0], sd * o[1], o[2]])!, y = q ? o[1] - 3 : 0, z = c === 5 ? o[2] - 3 : o[2];
      W.P[mv.floor.get(v) ?? v] = W.at([rx(y) - 62 - (395 - z) * 0.35, sd * y, z]); } }
  // the exhaust's pocket in the valance's foot, on the left (the twin tips stand in it: render/car/attach/stock.ts): a dark floor set in
  for (const q of [2, 3, 4]) for (const [c, dx, z] of [[7, -36, 408], [8, -70, 330]] as const) { const i = W.has(rear[q]![c]!); if (i !== undefined) W.P[i] = W.at([rx(RY[q]!) + dx, RY[q]!, z]); }   // (its rows moved along the skin: the tips hang at the bumper's foot, as the blueprint's rear view and the photograph have them)
  sink(W, [2, 3].flatMap(q => [7, 8].map(c => [rear[q]![c]!, rear[q + 1]![c]!, rear[q + 1]![c + 1]!, rear[q]![c + 1]!])), 48, 3, 'exhaustRim', T('exhaustBay', 'dark', 'bumperR'), false, { only: 1 });
  const bumperR: Bumper = { hard: [rear.map(r => r[NCR - 1]!), rear.map(r => r[8]!), rear.map(r => r[7]!), rear.map(r => r[6]!), rear.map(r => r[5]!), rear.slice(0, 10).map(r => r[1]!), rear[7]!.slice(6)], lines: [['bumperRSeam', [...tail[6]!, ...upright, ...side.slice(1).map(r => r[15]!)]]], top: [] };
  return { bumperF, bumperR }; }

/** an opening sunk in a set of cells (given as their corner points): the loop round them stays, a wall steps in and
 *  the floor lies `depth` behind the skin; `flat`: the floor is made flat across (an intake's mesh); `across`: one
 *  opening over the centre line (else one a side); `frame`: a surround standing proud of the skin round it; `round`: the surround's opening has rounded corners
 *  (a radius, `seg` facets a corner: 2); `ring`: the surround's ramp is named so (the skin's own name: no line is drawn round
 *  its foot). Returns the border's points' copies on the floor */
function sink(W: Work, cells: V[][], depth: number, inset: number, rim: string, floor: Tag, flat: boolean, x: { across?: boolean; /** one side of the car alone */ only?: 1 | -1; /** a surround standing proud round the opening (a ramp up from the skin to the opening's edge): how far it stands, how broad it is */ frame?: [number, number]; round?: number; seg?: number; ring?: string; /** the surround's and the wall's material (paint) */ mat?: Mat } = {}): { floor: Map<number, number>; frame: Map<number, number>; outline: V[][] } { const copies = new Map<number, number>(), frames = new Map<number, number>(), outline: V[][] = [], across = x.across ?? flat, [proud, broad] = x.frame ?? [0, 0];
  // an opening across the centre line (`flat`) is sunk as one, the others a side at a time
  for (const sides of x.only ? [[x.only]] : across ? [[1, -1]] : [[1], [-1]]) { const side = sides[0]!, idx = sides.flatMap(sd => cells.map(c => c.map(p => W.has([p[0], sd * p[1], p[2]])!))), S = new Set<number>();
    W.F.forEach((f, k) => { if (f.length === 4 && idx.some(c => c.every(v => f.includes(v)))) S.add(k); }); if (!S.size) continue;
    const use = new Map<string, number>(), vn = new Map<number, V>(), vc = new Map<number, V>(), cnt = new Map<number, number>(), f2 = new Map<number, number>(), nk = new Map<number, V>(), crs = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    for (const k of S) { const f = W.F[k]!, n = unit(faceNormal(W.P, f)), c = mul(f.reduce((q, v) => add(q, W.P[v]!), [0, 0, 0] as V), 1 / f.length);
      nk.set(k, n); f.forEach((v, q) => { const key = ekey(v, f[(q + 1) % f.length]!); use.set(key, (use.get(key) ?? 0) + 1); vn.set(v, add(vn.get(v) ?? [0, 0, 0], n)); vc.set(v, add(vc.get(v) ?? [0, 0, 0], c)); cnt.set(v, (cnt.get(v) ?? 0) + 1); }); }
    const border = new Set<number>(), edges: [number, number][] = [], ins = new Map<number, V[]>(); for (const k of S) { const f = W.F[k]!; f.forEach((v, q) => { const u = f[(q + 1) % f.length]!; if (use.get(ekey(v, u)) === 1) { border.add(v); border.add(u); edges.push([v, u]);
      // the way in from this edge, along the skin (a face's inside is on the left of its edges)
      const m = unit(crs(nk.get(k)!, unit(sub(W.P[u]!, W.P[v]!)))); for (const w of [v, u]) (ins.get(w) ?? ins.set(w, []).get(w)!).push(m); } }); }
    /** a border point's step in for a band of width 1: the mitre of its two edges' ways in */
    const mitre = (v: number): V => { const m = ins.get(v)!, a = m[0]!, b = m[1] ?? a, den = 1 + a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sum = add(a, b); return den < 0.3 ? unit(sum) : mul(sum, 1 / den); };
    let all: V = [0, 0, 0]; for (const n of vn.values()) all = add(all, n); const dir = unit(all), moved = new Map<number, number>();
    const cen = mul([...vn.keys()].reduce((q, v) => add(q, W.P[v]!), [0, 0, 0] as V), 1 / vn.size);
    for (const [v, n0] of vn) { const n = flat ? dir : unit(n0), base = W.P[v]!, d0 = flat ? depth + (base[0] - cen[0]) * dir[0] + (base[1] - cen[1]) * dir[1] + (base[2] - cen[2]) * dir[2] : depth, down = mul(n, -d0);
      if (!border.has(v)) { W.P[v] = add(base, down); continue; }
      const fl = mitre(v); moved.set(v, W.P.push(add(add(base, down), mul(fl, inset + broad))) - 1);
      if (x.frame) f2.set(v, W.P.push(add(add(base, mul(n, proud)), mul(fl, broad))) - 1); }
    const rt: Tag = { region: floor.region, mat: x.mat ?? 'paint', panel: rim, right: side < 0 };
    if (x.frame && x.round) {
      // a rounded opening: at each corner the surround's inner edge and the wall's foot are an arc (of `seg` facets,
      // from the side of the edge before to the side of the edge after). The floor's corner is cut to a point of the
      // arc, and the floor is filled out to the wall's foot beside it. The surround's foot is a drawn line (`outline`),
      // rounded too: along the opening's border on the skin, across each corner on the ramp
      const nxt = new Map(edges.map(([a, b]) => [a, b])), prv = new Map(edges.map(([a, b]) => [b, a])), A1 = new Map<number, number[]>(), A2 = new Map<number, number[]>(), sharp = new Map(moved), ringT: Tag = { ...rt, panel: x.ring ?? rim }, n = x.seg ?? 2;
      const corner = (v: number) => { const m = ins.get(v)!; return prv.has(v) && nxt.has(v) && m.length > 1 && Math.abs(m[0]![0] * m[1]![0] + m[0]![1] * m[1]![1] + m[0]![2] * m[1]![2]) < 0.7; }, loop: V[] = [];
      for (const v of border) { const s1 = f2.get(v)!, s2 = sharp.get(v)!; let l1 = [s1], l2 = [s2];
        if (corner(v)) { const p = prv.get(v)!, u = nxt.get(v)!, S1 = W.P[s1]!, ep = sub(W.P[f2.get(p)!]!, S1), en = sub(W.P[f2.get(u)!]!, S1), dp = unit(ep), dn = unit(en), d = sub(W.P[s2]!, S1), r = Math.min(x.round, len(ep) * (corner(p) ? 0.4 : 0.7), len(en) * (corner(u) ? 0.4 : 0.7));
          const arc = Array.from({ length: n + 1 }, (_, i) => { const th = i / n * Math.PI / 2; return add(S1, add(mul(dp, r * (1 - Math.sin(th))), mul(dn, r * (1 - Math.cos(th))))); });
          l1 = arc.map(q => W.P.push(q) - 1); l2 = arc.map(q => W.P.push(add(q, d)) - 1); moved.set(v, l2[n >> 1]!); }
        A1.set(v, l1); A2.set(v, l2); }
      for (const k of S) { W.F[k] = W.F[k]!.map(v => moved.get(v) ?? v); W.tag[k] = { ...floor, ...(W.tag[k]!.right ? { right: true } : {}) }; }
      const fl: Tag = { ...floor, ...(side < 0 ? { right: true } : {}) }, hard = (p: number, q: number) => W.crease.add(ekey(p, q));
      for (const [a, b] of edges) { const a1 = A1.get(a)!, b1 = A1.get(b)!, a2 = A2.get(a)!, b2 = A2.get(b)!, p = a1[a1.length - 1]!, q = b1[0]!, p2 = a2[a2.length - 1]!, q2 = b2[0]!;
        W.lone([a, b, q, p], ringT); hard(a, b); W.lone([p, q, q2, p2], rt); hard(p, q); hard(p2, q2);
        W.lone([...a2.slice(a2.indexOf(moved.get(a)!)), ...b2.slice(0, b2.indexOf(moved.get(b)!) + 1)], fl); }   // the floor between its cut corners and the wall's foot
      for (const v of border) { const l1 = A1.get(v)!, l2 = A2.get(v)!; for (let i = 0; i + 1 < l1.length; i++) { W.lone([v, l1[i + 1]!, l1[i]!], ringT); W.lone([l1[i]!, l1[i + 1]!, l2[i + 1]!, l2[i]!], rt); hard(l1[i]!, l1[i + 1]!); hard(l2[i]!, l2[i + 1]!); } }
      { const v0 = edges[0]![0]; let v = v0; do { const l1 = A1.get(v)!, o = W.P[v]!;
          if (l1.length > 1) { const mid = n === 1 ? mixv(W.P[l1[0]!]!, W.P[l1[1]!]!, 0.5) : W.P[l1[n >> 1]!]!, R = 0.6 * len(sub(mid, o)) / 0.414, dp = unit(sub(W.P[prv.get(v)!]!, o)), dn = unit(sub(W.P[nxt.get(v)!]!, o)); loop.push(add(o, mul(dp, R)), mixv(o, mid, 0.6), add(o, mul(dn, R))); } else loop.push(o);
          v = nxt.get(v)!; } while (v !== v0 && loop.length < 400); loop.push(loop[0]!); outline.push(loop); }
      for (const [k, v] of moved) copies.set(k, v); for (const [k, v] of f2) frames.set(k, v); continue; }
    for (const k of S) { W.F[k] = W.F[k]!.map(v => moved.get(v) ?? v); W.tag[k] = { ...floor, ...(W.tag[k]!.right ? { right: true } : {}) }; }
    for (const [a, b] of edges) { let p = a, q = b; for (const m of x.frame ? [f2, moved] : [moved]) { W.lone([p, q, m.get(b)!, m.get(a)!], rt); W.crease.add(ekey(p, q)); p = m.get(a)!; q = m.get(b)!; } W.crease.add(ekey(p, q)); } for (const [k, v] of moved) copies.set(k, v); for (const [k, v] of f2) frames.set(k, v); }
  return { floor: copies, frame: frames, outline }; }

// ================================================================== the inside
/** the nose's inner wall in plan (docs/systems/117 §21): two flat upright sheets a side, set back behind the grille and
 *  the lamps' units. From the centre line to the fold, and from the fold out to its end inside the wing (x, y) */
const NOSE_A = 175, NOSE_FOLD: [number, number] = [370, 660], NOSE_END: [number, number] = [585, 838], NOSE_FOOT = 196;
export const noseWallX = (y: number) => { const a = Math.abs(y); return a <= NOSE_FOLD[1] ? lerp(NOSE_A, NOSE_FOLD[0], a / NOSE_FOLD[1]) : lerp(NOSE_FOLD[0], NOSE_END[0], (a - NOSE_FOLD[1]) / (NOSE_END[1] - NOSE_FOLD[1])); };
/** the body's inner finish (docs/systems/117 §18): what shows where a part is taken off. The nose behind the lamps,
 *  the grille and the bumper: a roof straight back from the leading edge, a floor straight back from the bumper's top,
 *  the two sheets between and on down behind the bumper; the wall behind the rear bumper. Returns the leading edge's points */
function inner(W: Work, main: G, tail: G, top: V[], kY: number): Set<number> { void kY;
  const lead = main[0]!.slice(0, 14) as V[], leadIdx = new Set<number>();
  for (const s of [1, -1]) { const m = (p: V): V => [p[0], s * p[1], p[2]], at = (p: V) => W.at(m(p)), tg: Tag = { region: 'shell', mat: 'paint', panel: 'noseInner', right: s < 0 };
    let tag = tg; const face = (f: number[]) => { const g = f.filter((v, i) => v !== f[(i + 1) % f.length]); if (new Set(g).size < 3) return; W.F.push(s > 0 ? g : g.slice().reverse()); W.tag.push(tag); };
    // a chain's points carried straight back to the sheets (a point more where it crosses the fold): the strip between is flat piece by piece
    const back = (ch: V[], tagOf: (q: number) => Tag): [number, number][] => { const e = ch.map(p => W.has(m(p)) ?? W.P.push(at(p)) - 1), B: [number, number][] = [], put = (p: V) => W.P.push(at([noseWallX(p[1]), p[1], p[2]])) - 1; let prev = put(ch[0]!); B.push([prev, ch[0]![1]]);
      for (let q = 0; q + 1 < ch.length; q++) { const a = ch[q]!, c = ch[q + 1]!, nb = put(c); tag = tagOf(q);
        if ((a[1] - NOSE_FOLD[1]) * (c[1] - NOSE_FOLD[1]) < -1) { const h = put(mixv(a, c, (NOSE_FOLD[1] - a[1]) / (c[1] - a[1]))); face([e[q]!, e[q + 1]!, h]); face([e[q + 1]!, nb, h]); face([h, prev, e[q]!]); B.push([h, NOSE_FOLD[1]]); } else face([e[q]!, e[q + 1]!, nb, prev]);
        B.push([nb, c[1]]); prev = nb; } return B; };
    // the roof under the leading edge (the bonnet's part of it turns with the bonnet), the floor behind the bumper's top (taken off with the bumper)
    const upB = back(lead, q => q < 5 ? { ...tg, panel: 'bonnetInner' } : tg); lead.forEach(p => leadIdx.add(W.has(m(p))!));
    const floorTag: Tag = { region: 'bumperF', mat: 'paint', panel: 'noseFloorInner', right: s < 0 }, _lo = back(top.slice().reverse(), () => floorTag); void _lo;
    // the two sheets, each a fan from its foot (z 196, behind the bumper) to the roof's back edge
    tag = tg; const foot = (x: number, y: number) => W.P.push(at([x, y, NOSE_FOOT])) - 1, f0 = foot(NOSE_A, 0), f1 = foot(NOSE_FOLD[0], NOSE_FOLD[1]), f2 = foot(NOSE_END[0], NOSE_END[1]);
    const A = upB.filter(v => v[1] <= NOSE_FOLD[1] + 0.5).map(v => v[0]), C = upB.filter(v => v[1] >= NOSE_FOLD[1] - 0.5).map(v => v[0]);
    for (let q = 0; q + 1 < A.length; q++) face([A[q]!, A[q + 1]!, f0]); face([A[A.length - 1]!, f1, f0]);
    for (let q = 0; q + 1 < C.length; q++) face([C[q]!, C[q + 1]!, f1]); face([C[C.length - 1]!, f2, f1]);
    // behind the rear bumper: a wall under the tail panel's seam and round the corner to the upright seam. It leans in
    // toward its foot, clear of the bumper's tuck and the plate's recess (straight down it stood through them: a plate's
    // probes found it there and the place was refused)
    { const t6 = tail[6]! as V[], tg2: Tag = { ...tg, panel: 'tailInner' }, top6 = t6.map(p => W.pt(m(p))), low6 = t6.map(p => W.P.push(at([p[0] - 8 - 170 * (1 - (p[1] / 705) ** 2), p[1], 300])) - 1), put = (f: number[]) => { W.F.push(s > 0 ? f : f.slice().reverse()); W.tag.push(tg2); };
      for (let q = 0; q + 1 < t6.length; q++) put([top6[q + 1]!, top6[q]!, low6[q]!, low6[q + 1]!]);
      const u0 = main[41]![12]!, u3 = main[41]![15]!; const u3l = W.P.push(at([u3[0], u3[1], 300])) - 1; put([W.pt(m(u0)), top6[6]!, low6[6]!, u3l]);
      // and along the side to the arch, so that the well's liner is not seen beside it
      put([W.pt(m(main[37]![15]!)), W.pt(m(u3)), u3l, W.P.push(at([AR + R * Math.sin(95.7 * RAD), 889, HZ + R * Math.cos(95.7 * RAD)])) - 1]); } }
  return leadIdx; }

// ================================================================== the drawn mesh
import { Build } from '../mesh';
import { MAT } from '../p959';
import { cut } from '../p959/shell';
const angle = (u: V, v: V) => Math.acos(Math.max(-1, Math.min(1, (u[0] * v[0] + u[1] * v[1] + u[2] * v[2]) / ((len(u) * len(v)) || 1)))) / RAD;
export const minAngle = (a: V, b: V, c: V) => Math.min(angle(sub(b, a), sub(c, a)), angle(sub(a, b), sub(c, b)), angle(sub(a, c), sub(b, c)));
export interface DrawStat { triangles: number; /** by region, then by panel */ by: Record<string, number>; /** painted triangles with an angle under 5 degrees */ slivers: number; thin?: [string, V, V, V][] }
/** the shell's faces as triangles, each panel a part of its own (the hinges turn them by name); `skip`: faces left out
 *  (a bumper taken off, a panel drawn by its hinge). A quad is cut as the style standard has it (T3), the other way
 *  where that leaves a thin triangle */
export function emitShellV4(b: Build, S: Shell959, paint: string, normals?: number[], skip?: (t: Tag) => boolean): DrawStat { const P = S.P, st: DrawStat = { triangles: 0, by: {}, slivers: 0 };
  const groups = new Map<string, number[]>(); S.tag.forEach((t, k) => { if (skip?.(t)) return; const key = `${t.panel}|${t.mat}`; (groups.get(key) ?? groups.set(key, []).get(key)!).push(k); });
  for (const [key, fs] of groups) { const [panel, mat] = key.split('|') as [string, string], m = MAT[mat]; b.name(panel); if (m) b.mat(m[0], m[1], m[2]); else b.mat(paint, 0.6, 'paint');
    for (const k of fs) { const f = S.F[k]!, N = S.N[k]!, t = S.tag[k]!; let T3: [number, number, number][];
      if (f.length <= 4) { T3 = cut(P, f); const bad = (U: [number, number, number][]) => Math.min(...U.map(u => minAngle(P[u[0]]!, P[u[1]]!, P[u[2]]!)));
        if (f.length === 4 && bad(T3) < 12) { const [q0, q1, q2, q3] = f as [number, number, number, number], U: [number, number, number][] = T3[0]!.includes(q0) && T3[0]!.includes(q2) ? [[q1, q2, q3], [q1, q3, q0]] : [[q0, q1, q2], [q0, q2, q3]]; if (bad(U) > bad(T3)) T3 = U; } }
      else T3 = Array.from({ length: f.length - 2 }, (_, i) => [f[0]!, f[i + 1]!, f[i + 2]!] as [number, number, number]);
      for (const u of T3) { const [x, y, z] = u.map(v => P[v]!) as [V, V, V]; b.tri(x, y, z); if (normals) for (const v of u) normals.push(...N[f.indexOf(v)]!); st.triangles++;
        const grp = /wheelWell|floor|Inner$|Shut$|Wall$/.test(t.panel) ? 'inner' : t.region === 'shell' ? 'body' : t.region; st.by[grp] = (st.by[grp] ?? 0) + 1;
        if (t.mat === 'paint' && grp !== 'inner' && minAngle(x, y, z) < 5) { st.slivers++; (st.thin ??= []).push([t.panel, x, y, z]); } } } }
  return st; }

/** an opening panel's inside (docs/systems/117 §18). The panel's own: its edge's wall and its underside (a copy of its
 *  faces set in, `skin`, or a fan across, for a flat one), named `<panel>Inner` so that it turns with the panel. The
 *  body's: a shut wall round the opening (`<panel>Shut`), and under a lid a tub (`<panel>Wall`: walls down to a floor) */
function opening(W: Work, nSub: number, pick: (t: Tag) => boolean, name: string, o: { thick: number; jamb: number; skin: boolean; right?: boolean; tub?: (p: V) => V; /** no tub wall under an edge between two of these points */ noWall?: Set<number> }): void {
  const S: number[] = []; for (let k = 0; k < nSub; k++) if (pick(W.tag[k]!)) S.push(k); if (!S.length) return;
  const use = new Map<string, number>(), vn = new Map<number, V>();
  for (const k of S) { const f = W.F[k]!, n = unit(faceNormal(W.P, f)); f.forEach((v, q) => { const key = ekey(v, f[(q + 1) % f.length]!); use.set(key, (use.get(key) ?? 0) + 1); vn.set(v, add(vn.get(v) ?? [0, 0, 0], n)); }); }
  const edges: [number, number][] = []; for (const k of S) { const f = W.F[k]!; f.forEach((v, q) => { const u = f[(q + 1) % f.length]!; if (use.get(ekey(v, u)) === 1) edges.push([v, u]); }); }
  const off = (v: number, d: number) => add(W.P[v]!, mul(unit(vn.get(v)!), -d)), made = (d: number) => { const m = new Map<number, number>(); return (v: number) => { let i = m.get(v); if (i === undefined) { i = W.P.push(off(v, d)) - 1; m.set(v, i); } return i; }; };
  const tag = (panel: string, mat: Mat = 'paint'): Tag => ({ region: 'shell', mat, panel, ...(o.right ? { right: true } : {}) }), face = (f: number[], t: Tag) => { W.F.push(f); W.tag.push(t); };
  const centre = (vs: number[]) => W.P.push(mul(vs.reduce((q, v) => add(q, W.P[v]!), [0, 0, 0] as V), 1 / vs.length)) - 1;
  if (o.thick > 0) { const u = made(o.thick), tI = tag(name + 'Inner');
    for (const [a, b] of edges) face([a, u(a), u(b), b], tI);
    if (o.skin) for (const k of S) face(W.F[k]!.map(u).reverse(), tI); else { const c = centre([...new Set(edges.flat())].map(u)); for (const [a, b] of edges) face([u(b), u(a), c], tI); } }
  const j = o.tub ? (v: number) => v : made(o.jamb), tS = tag(name + 'Shut');
  if (!o.tub) for (const [a, b] of edges) face([b, j(b), j(a), a], tS);
  if (o.tub) { const m = new Map<number, number>(), t = (v: number) => { let i = m.get(v); if (i === undefined) { i = W.P.push(o.tub!(W.P[j(v)]!)) - 1; m.set(v, i); } return i; }, tW = tag(name + 'Wall');
    for (const [a, b] of edges) if (!(o.noWall?.has(a) && o.noWall.has(b))) face([j(b), t(b), t(a), j(a)], tW);
    const c = centre([...new Set(edges.flat())].map(t)); for (const [a, b] of edges) face([t(a), t(b), c], tag(name + 'Wall', 'dark')); } }
