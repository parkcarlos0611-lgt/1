// The large saloon's control cage (docs/systems/119 K1): a four-door three-box body for the style standard
// (docs/systems/108): big near-flat panels whose points lie on a few straight or gently bowed lines, the curvature
// kept to the bands between two neighbouring lines, the character lines hard or half-hard edges of the one level of
// subdivision (render/car/p959/subdiv.ts). Every point is read off the references (docs/reference/kremlin): the side
// view, the plan (scaled 0.967 across) and the front and rear views (0.939 across) of the line drawing at 9.34 mm a
// pixel, the faces from the four photographs. The half y >= 0 is authored, the other mirrored.
//
//   columns   0 the centre line                      1 half way out (the bonnet, the roof, the deck)
//             2 the bonnet's crease from the grille's corner to the screen's; the screen's side edge, the roof's
//               edge, the back window's side edge, the boot lid's side cut
//             3 the bonnet's shut line; the A pillar's outer edge and the side glass's top; the C pillar; the deck's shoulder
//             4 the front wing's crest; the belt (the side glass's foot); the rear wing's crest
//             5 the shoulder crease, from the head lamp's tip through the door handles to the tail lamp's top
//             6 the side at its widest; over an arch the lip's ring      7 the rubbing strip's line
//             8 the doors' foot (down an arch's end the lip)             9 the sill's foot
//   rows      0 the head lamps' foot: the front bumper's seam, across the nose and round to the front arch (between the
//               lamps it dips: the grille's foot stands lower than the lamps', on the bumper's shelf)
//             1 the bonnet's leading edge and the lamps' top           2 .. 4 the bonnet, the front arch's spokes
//             5 the front arch's rear end (the lip down columns 6 .. 9)
//             6 the cowl (the bonnet's trailing edge, the screen's foot) and the front door's leading cut
//             7 the screen's middle     8 the screen's top     9 the B pillar (the doors' cut)     10 the rear door
//            11 the rear arch's front end (the lip down columns 6 .. 9) and the rear door glass's divider
//            12 the back window's top; the side glass's point; the rear door's trailing cut     13 the back window's middle
//            14 the back window's foot (the boot lid's leading edge)    15, 16 the deck    17 the deck's trailing edge
// Under row 0 the front bumper hangs as a strip (its crease, its face, the valance's foot), each line ending on the
// arch's lip. Behind the rear arch the rear bumper's lines (its seam, its edge, its face, its foot) run from the lip
// round the tail to the centre line; the tail panel stands between the deck's trailing edge and the seam.
import { ekey, type V } from '../p959/subdiv';
import type { Cage959, CageLine, Mat, Tag } from '../p959/cage';
import type { GlassId } from '../../../core/frames';
import type { FrameDims } from '../frame';
import { DIM, frameOf } from './frame';

export const NR = 18, NC = 10;
const T = (s: string): (V | null)[] => s.trim().split(/\s*;\s*/).map(r => r.trim() === '-' ? null : r.trim().split(/[\s,]+/).map(Number) as V);
/** a point of an arch's lip: degrees round the hub from the rear horizontal over the top */
const ring = (front: boolean, deg: number, y: number): V => { const a = deg * Math.PI / 180; return [(front ? DIM.axleF : DIM.axleR) + DIM.archR * Math.cos(a), y, DIM.hubZ + DIM.archR * Math.sin(a)]; };
const rf = (deg: number, y = 888): string => ring(true, deg, y).map(v => v.toFixed(1)).join(' '), rr = (deg: number, y = 888): string => ring(false, deg, y).map(v => v.toFixed(1)).join(' ');

/** the main grid: each row's points at columns 0 .. 9 (- none) */
const ROWS: string[] = [
  /* 0 */ `68 0 560; 77 220 567; 92 359 597; 158 640 597; 262 790 601; 400 866 604; ${rf(131, 884)}`,
  /* 1 */ `150 0 796; 154 220 796; 172 440 793; 250 640 790; 345 775 803; 440 842 808; ${rf(108, 886)}`,
  /* 2 */ `300 0 866; 302 236 864; 305 472 858; 400 712 872; 470 790 850; 560 862 812; ${rf(90, 887)}`,
  /* 3 */ `540 0 922; 541 265 920; 545 530 914; 640 740 916; 720 806 893; 800 874 828; ${rf(68)}`,
  /* 4 */ `805 0 966; 806 297 964; 808 594 958; 860 745 950; 930 812 932; 1000 878 838; ${rf(42)}`,
  /* 5 */ `1050 0 1002; 1051 326 1000; 1053 652 994; 1090 746 984; 1130 815 960; 1160 880 843; ${rf(16)}; ${rf(0)}; ${rf(-5.4, 884)}; ${rf(-20, 866)}`,
  /* 6 */ `1285 0 1030; 1290 340 1028; 1345 700 1010; 1362 745 1004; 1375 798 987; 1355 880 848; 1355 888 690; 1355 889 520; 1358 878 300; 1300 862 210`,
  /* 7 */ `1650 0 1212; 1655 310 1208; 1705 628 1195; 1722 676 1180; 1750 804 990; 1750 880 858; 1750 889 690; 1750 890 520; 1750 879 300; 1750 863 210`,
  /* 8 */ `2000 0 1396; 2008 285 1393; 2078 548 1398; 2090 600 1372; 2110 806 996; 2110 881 866; 2110 890 690; 2110 890 520; 2110 879 300; 2110 863 210`,
  /* 9 */ `2500 0 1468; 2500 285 1463; 2496 546 1447; 2494 598 1412; 2490 808 1000; 2490 882 877; 2490 890 690; 2490 890 520; 2490 879 300; 2490 863 210`,
  /* 10 */ `2950 0 1462; 2950 288 1457; 2940 552 1440; 2935 602 1405; 2900 808 1004; 2900 882 889; 2900 890 690; 2900 890 520; 2900 879 300; 2900 863 210`,
  /* 11 */ `3320 0 1430; 3320 292 1425; 3320 572 1408; 3345 640 1295; 3330 806 1010; 3330 882 903; ${rr(164)}; ${rr(180)}; ${rr(185.4, 884)}; ${rr(200, 866)}`,
  /* 12 */ `3570 0 1386; 3570 300 1381; 3560 600 1368; 3475 715 1160; 3600 800 1014; 3560 881 912; ${rr(128)}`,
  /* 13 */ `3900 0 1252; 3890 320 1256; 3790 635 1270; 3740 735 1140; 3760 800 1022; 3690 879 917; ${rr(106)}`,
  /* 14 */ `4270 0 1105; 4262 340 1104; 4195 683 1102; 3990 755 1095; 3960 797 1030; 3800 877 922; ${rr(84, 887)}`,
  /* 15 */ `4390 0 1093; 4385 345 1092; 4330 694 1090; 4160 757 1082; 4130 793 1032; 3960 873 927; ${rr(60)}`,
  /* 16 */ `4560 0 1075; 4555 348 1074; 4540 698 1071; 4420 750 1068; 4400 786 1030; 4260 862 936`,
  /* 17 */ `4725 0 1058; 4722 350 1056; 4712 690 1047; 4697 738 1038; 4668 772 1006; 4600 800 950`,
];
/** the front bumper's face under row 0, at its columns 0 .. 5: each column's place across and how far back the face
 *  stands at four heights (the crease: the ledge's edge, the car's foremost line; the face; the face's foot; the
 *  valance's foot); column 6 is on the arch's lip */
/** the grille's opening (traced on the sporting trim's front photograph; the formal one's agrees within its camera's
 *  error): its top edge a level line 25 mm under the bonnet's leading edge, across the nose's band at each column (the
 *  arch's lip at column 6); its sides lean in from the top corner (column 2 of this line) to the foot's corner (row 0,
 *  column 2), its foot the seam's dip. The opening is sunk 45 mm: the floor's own edges stand inside the outline */
const BROW: string = `146 0 773; 150 220 771; 166 419 767; 208 640 700; 304 783 702; 420 856 706; ${rf(119.5, 885)}`;
const GRILLE_FLOOR: { top: V[]; foot: V[] } = { top: [[191, 0, 770], [195, 220, 768], [207, 384, 764]], foot: [[113, 0, 568], [122, 220, 575], [135, 325, 586]] };
const FACE_Z = [548, 440, 290, 215], FACE_Y = [0, 220, 430, 670, 800, 868], FACE_X = [[2, 10, 36, 128, 238, 372], [4, 12, 38, 130, 240, 372], [14, 22, 48, 138, 244, 368], [40, 46, 70, 156, 256, 372]];
/** a bumper's own form (docs/systems/119: the trims' bumpers differ): the lower intake sunk into the face between two
 *  heights, over the columns `sunk` (the cells beside them are its sloping ends: the fog lamps' pods), and the sporting
 *  one's deeper chin (the valance's foot lower and further forward) */
export type BumperForm = 'blank' | 'tsar' | 'olympic';
/** each trim's intake as its front photograph has it (traced: rays through the photograph's camera onto the plain bumper): an opening each
 *  side of the plate between two heights. Across: where the inner end's ramp leaves the face, where it reaches the floor (the slots' inner
 *  end), the slots' outer end, the opening's outer end; `depth`: how far the floor stands behind the face at the last three. The sporting
 *  trim's opening runs on round the corner as the fog lamp's pod (shallower, its end a bevel); the formal trim's ends in a wall by its lamp */
const INTAKE: Record<'tsar' | 'olympic', { y: [number, number, number, number]; depth: [number, number, number]; top: number; foot: number; /** the corner's column */ end: number }> = { olympic: { y: [200, 275, 686, 836], depth: [50, 50, 16], top: 407, foot: 297, end: 850 }, tsar: { y: [198, 266, 670, 680], depth: [46, 46, 0], top: 418, foot: 302, end: 868 } };
function frontLines(form: BumperForm): { rows: (V | null)[][]; sunk: [number, number] | null } { const I = form === 'blank' ? null : INTAKE[form], sunk: [number, number] | null = I ? [2, I.depth[2] > 0 ? 4 : 3] : null, chin = form === 'olympic' ? 30 : 0, tuck = form === 'tsar' ? 34 : 0;   // (the formal trim's valance turns under from the crease at the opening's foot: its foot higher and further back, as its photograph has it)
  // the columns' places across: the plain bumper's own; with an intake, its four
  const YS = I ? [0, ...I.y, I.end] : FACE_Y, dep = I ? [0, 0, ...I.depth, 0] : [0, 0, 0, 0, 0, 0];
  const xRow = (i: number, y: number) => { let k = 0; while (k < 4 && y > FACE_Y[k + 1]!) k++; const t = (y - FACE_Y[k]!) / (FACE_Y[k + 1]! - FACE_Y[k]!); return FACE_X[i]![k]! + (FACE_X[i]![k + 1]! - FACE_X[i]![k]!) * t; };
  const xAt = (y: number, z: number) => { let i = 0; while (i < 2 && z < FACE_Z[i + 1]!) i++; const t = (FACE_Z[i]! - z) / (FACE_Z[i]! - FACE_Z[i + 1]!); return xRow(i, y) + (xRow(i + 1, y) - xRow(i, y)) * t; };
  const onLip = (z: number): V => { const a = 180 - Math.asin((z - DIM.hubZ) / DIM.archR) * 180 / Math.PI; return ring(true, a, z < 230 ? 866 : z < 300 ? 884 : 888); };
  /** a line of the face: its height by the intake (`z`) and, two columns or more clear of the intake, spread out (`far`); `back`: the sunk line (each column its own depth); the crease's own line keeps the seam's columns */
  const line = (z: number, far: number, back: boolean, foot = false, ys = YS): (V | null)[] => [...ys.map((y, k) => { const near = !sunk || (k >= sunk[0] - 1 && k <= sunk[1] + 1), zz = near ? z : far;
    return [xAt(y, zz) + (back ? dep[k]! : 0) - (foot ? chin * 0.5 * (k < 4 ? 1 : 0.4) : 0) + (foot ? tuck * (k < 5 ? 1 : 0.5) : 0), foot && k === 5 ? 852 : y, zz - (foot && k < 5 ? chin : 0) + (foot && k < 5 ? tuck * 0.5 : 0)] as V; }), onLip(foot ? 215 : far)];
  // (the intake's roof and floor are level: each is the face's line and the sunk line at one height, one point where nothing is sunk)
  const zs: [number, number, boolean][] = I ? [[I.top, 440, false], [I.top, 440, true], [I.foot, I.foot, true], [I.foot, I.foot, false]] : [[440, 440, false], [290, 290, false]];
  return { rows: [line(548, 548, false, false, FACE_Y), ...zs.map(([z, far, d]) => line(z, far, d)), line(215, 215, false, true)], sunk }; }
/** the rear bumper's lines: from the rear arch's lip (the first: the seam's is row 15's ring point), a station along
 *  the side, the corner under the tail lamp's end, then round the back under row 17's columns 4 .. 0 */
const REAR: string[] = [
  `- ; 4250 868 652; 4560 822 688; 4672 790 694; 4742 736 698; 4776 617 700; 4792 345 700; 4796 0 700`,
  `${rr(38)}; 4250 872 575; 4500 826 590; 4640 790 592; 4715 738 594; 4760 660 595; 4826 340 596; 4840 0 596`,
  `${rr(14)}; 4250 872 430; 4500 826 440; 4640 790 440; 4712 738 440; 4756 660 440; 4822 340 440; 4834 0 440`,
  `${rr(-2, 886)}; 4250 868 326; 4495 820 335; 4630 784 338; 4700 732 340; 4742 655 340; 4805 338 340; 4815 0 340`,
  `${rr(-13, 870)}; 4250 850 250; 4480 800 258; 4600 765 262; 4665 715 265; 4700 640 268; 4750 330 270; 4760 0 270`,
];

export interface CageOpts { /** the glass set (null: the lump's, the glass painted over) */ glass?: GlassId | null; dims?: Partial<FrameDims>; /** the front bumper's form (default blank: the lump's) and the sporting trim's side skirts */ bumper?: BumperForm; skirts?: boolean; /** the grille's opening sunk into the nose (a trim's grille stands in it): its floor the trim's own (the sporting one's mesh) */ grille?: 'tsar' | 'olympic' }
const paint = (panel: string, region: Tag['region'] = 'shell'): Tag => ({ region, mat: 'paint', panel });
/** the main grid's cell between rows i, i + 1 and columns j, j + 1 */
function cellOwn(i: number, j: number): Tag { const glass = (panel: string): Tag => ({ region: 'shell', mat: 'glass', panel });
  if (i === 0) return paint('noseBand');
  if (i < 6) return j < 3 ? paint('bonnet') : paint('wingF');
  if (j < 2 && i < 8) return glass('windscreen');
  if (j < 2 && i >= 12 && i < 14) return glass('rearWindow');
  if (j === 3 && i < 12) return glass(i < 9 ? 'doorFGlass' : 'doorRGlass');
  if (j >= 8) return paint('sill');
  if (j >= 4 && i < 9) return paint('doorF');
  if (j >= 4 && i < 12) return paint('doorR');
  if (j < 3 && i >= 14) return j < 2 ? paint('bootLid') : paint('wingR');
  if (j < 2) return paint('roof');
  if (j === 2 && i < 8) return paint('pillarA');
  if (j === 2 && i < 12) return paint('roofRail');
  if (i < 14 && j < 4) return paint('pillarC');
  return paint('wingR'); }

export function buildCage(o: CageOpts = {}): Cage959 {
  const P: V[] = [], F: number[][] = [], tag: Tag[] = [], sharp = new Map<string, number>(), crease = new Set<string>();
  const pt = (p: V | null) => p ? P.push([p[0], p[1], p[2]]) - 1 : -1;
  /** a face laid outward (away from the car's long axis at the cabin's height) */
  /** (`as`: wound as a neighbour laid before it was, where a face's own direction cannot tell: a sunk intake's lips) */
  const face = (f: number[], t: Tag, as?: boolean): boolean => { const g = f.filter((v, q) => v >= 0 && f.indexOf(v) === q); if (g.length < 3) return true; let n: V = [0, 0, 0], c: V = [0, 0, 0];
    for (let q = 0; q < g.length; q++) { const a = P[g[q]!]!, b = P[g[(q + 1) % g.length]!]!; n = [n[0] + a[1] * b[2] - a[2] * b[1], n[1] + a[2] * b[0] - a[0] * b[2], n[2] + a[0] * b[1] - a[1] * b[0]]; c = [c[0] + a[0] / g.length, c[1] + a[1] / g.length, c[2] + a[2] / g.length]; }
    const ax = Math.max(700, Math.min(4100, c[0])), d = n[0] * (c[0] - ax) + n[1] * c[1] + n[2] * (c[2] - 620), keep = as === undefined ? d >= 0 : as; F.push(keep ? g : g.slice().reverse()); tag.push(look(t)); return keep; };
  const look = (t: Tag): Tag => t.mat === 'glass' && !o.glass ? { ...t, mat: 'paint', was: 'glass' } : t;
  const FL = frontLines(o.bumper ?? 'blank');
  // the sporting trim's side skirts: the sill's foot lower and further out between the arches
  const rows = ROWS.map((r, i) => { const q = T(r); if (o.skirts && i >= 5 && i <= 11 && q[9]) { const lip = i === 5 || i === 11; q[9] = [q[9][0], q[9][1] + (lip ? 6 : 16), q[9][2] - (lip ? 14 : 30)]; } return q; });
  const M = rows.map(q => { const row = q.map(pt); while (row.length < NC) row.push(-1); return row; }), BF = FL.rows.map(r => r.map(pt)), BR = REAR.map(r => T(r).map(pt));
  BR[0]![0] = M[15]![6]!;
  if (FL.sunk) for (let k = 0; k < 7; k++) if (k < FL.sunk[0] || k > FL.sunk[1]) { BF[2]![k] = BF[1]![k]!; BF[4]![k] = BF[3]![k]!; }
  // the nose's band is two rows: under the brow line the lamps' band, and between the lamps the grille's opening (sunk when a trim's grille is in)
  const MA = T(BROW).map(pt), GT = GRILLE_FLOOR.top.map(pt), GB = GRILLE_FLOOR.foot.map(pt), floorTag: Tag = { region: 'shell', mat: o.grille === 'olympic' ? 'grille' : 'dark', panel: 'grilleFloor' }, wallTag: Tag = { region: 'shell', mat: 'dark', panel: 'grilleWall' };
  for (let j = 0; j < 6; j++) { const up = face([MA[j]!, MA[j + 1]!, M[1]![j + 1]!, M[1]![j]!], paint('noseBand'));
    if (!o.grille || j >= 2) { face([M[0]![j]!, M[0]![j + 1]!, MA[j + 1]!, MA[j]!], paint('noseBand')); continue; }
    // the roof under the brow, the floor, the lip over the seam; beyond the floor's side edge the leaning side wall up to the outline
    face([GT[j]!, GT[j + 1]!, MA[j + 1]!, MA[j]!], wallTag, up); face([GB[j]!, GB[j + 1]!, GT[j + 1]!, GT[j]!], floorTag, up); face([M[0]![j]!, M[0]![j + 1]!, GB[j + 1]!, GB[j]!], wallTag, up);
    if (j === 1) face([GB[2]!, M[0]![2]!, MA[2]!, GT[2]!], wallTag, up); }
  for (let i = 1; i + 1 < NR; i++) for (let j = 0; j + 1 < NC; j++) { const a = M[i]![j]!, b = M[i]![j + 1]!, c = M[i + 1]![j + 1]!, d = M[i + 1]![j]!; if (a >= 0 && b >= 0 && c >= 0 && d >= 0) face([a, b, c, d], cellOwn(i, j)); }
  // the front bumper under row 0; an intake's pocket is dark (its floor, its roof; the sporting trim's ledge at its foot too: the formal trim's photograph shows that ledge lit), the ramp at its inner end the body's colour
  const bF = paint('bumperF', 'bumperF'), bR = paint('bumperR', 'bumperR');
  let wound: boolean | undefined;
  for (let m = 0; m < BF.length; m++) { const up = m ? BF[m - 1]! : M[0]!; for (let k = 0; k < 6; k++) wound = face([up[k]!, up[k + 1]!, BF[m]![k + 1]!, BF[m]![k]!], FL.sunk && (m === 3 ? k >= FL.sunk[0] && k < FL.sunk[1] + (o.bumper === 'olympic' ? 1 : 0) : (m === 2 || (m === 4 && o.bumper === 'olympic')) && k >= FL.sunk[0] && k <= FL.sunk[1]) ? { region: 'bumperF', mat: 'dark', panel: 'bumperIntake' } : bF, m === 0 ? (k === 5 ? undefined : wound) : wound); }
  // the rear bumper's lines; over its seam the rear wing's foot (the side) and the tail panel (the boot lid's between its cuts)
  for (let m = 1; m < BR.length; m++) for (let n = 0; n < 7; n++) face([BR[m - 1]![n]!, BR[m - 1]![n + 1]!, BR[m]![n + 1]!, BR[m]![n]!], m === 4 && n >= 4 ? { region: 'bumperR', mat: 'dark', panel: 'valanceR' } : bR);   // (the valance between the tail's corners is dark, the exhausts' tips in it: the rear photograph)
  face([M[15]![5]!, M[15]![6]!, BR[0]![1]!, M[16]![5]!], paint('wingR')); face([M[16]![5]!, BR[0]![1]!, BR[0]![2]!, M[17]![5]!], paint('wingR'));
  for (let k = 0; k < 5; k++) face([M[17]![5 - k]!, M[17]![4 - k]!, BR[0]![3 + k]!, BR[0]![2 + k]!], k >= 3 ? paint('bootLid') : paint('wingR'));

  // ---- the hard edges (positions) and the creases (split shading)
  const rowPath = (i: number, j0: number, j1: number) => { const p: number[] = []; for (let j = j0; j <= j1; j++) p.push(M[i]![j]!); return p; }, colPath = (j: number, i0: number, i1: number) => { const p: number[] = []; for (let i = i0; i <= i1; i++) p.push(M[i]![j]!); return p; };
  const path = (p: number[], s = 1, split = false) => { for (let q = 0; q + 1 < p.length; q++) { const k = ekey(p[q]!, p[q + 1]!); sharp.set(k, Math.max(sharp.get(k) ?? 0, s)); if (split) crease.add(k); } };
  const seamF = rowPath(0, 0, 6), seamR = [...BR[0]!], tailEdge = rowPath(17, 0, 5);
  path(seamF, 1, true); path(seamR, 1, true);
  path(BF[0]!, 0.75, true); path(BR[1]!, 0.75, true); path(BR[3]!, 0.7, true);   // (the rear bumper's lower crease: the face's foot over the valance and the corners' skirt)
  if (FL.sunk) { const k0 = Math.max(0, FL.sunk[0] - 1), k1 = FL.sunk[1] + 1; for (const m of [1, 2, 3, 4]) path(BF[m]!.slice(k0, k1 + 1), 1, true);   // the intake's lips and its floor's edges
    for (const k of [FL.sunk[0] - 1, FL.sunk[0], FL.sunk[1], FL.sunk[1] + 1]) if (k > 0) path([BF[2]![k]!, BF[3]![k]!], 1, true);
    if (o.bumper === 'tsar') path(BF[4]!, 0.7, true); }   // the formal trim's crease along the opening's foot, across the face and round to the arch                                     // the bumpers' edges
  if (o.grille) { path([MA[0]!, MA[1]!, MA[2]!, M[0]![2]!], 1, true); path([GT[0]!, GT[1]!, GT[2]!, GB[2]!, GB[1]!, GB[0]!], 1, true); path([MA[2]!, GT[2]!], 1, true); path([M[0]![2]!, GB[2]!], 1, true); }   // the opening's outline, its floor's edges, the side wall's corners
  path(rowPath(1, 0, 5), 0.7, true);                                                // the bonnet's leading edge over the grille and the lamps
  path(colPath(2, 1, 6), 0.5);                                                // the bonnet's crease
  path(colPath(5, 1, 17), 0.65, true);                                              // the shoulder crease
  path(colPath(2, 9, 12), 0.3, true);                                         // the roof's edge over the rear door, where it turns down into the C pillar
  path(tailEdge, 0.8, true); path(colPath(8, 5, 11), 0.6);                           // the deck's trailing edge; the doors' foot over the sill
  // the folds that lie on the car's own panel lines are split there (the shape is not sharpened): the bonnet's trailing
  // corner and the front door's leading cut at the pillar's foot, the boot lid's side cut along the deck and down the tail
  path(rowPath(6, 2, 5), 0, true); path([...colPath(2, 14, 17), BR[0]![5]!], 0, true);
  // the glass's edges (hard, the shading split): the screen, the side glass, the back window
  const screen = [...rowPath(6, 0, 2), ...colPath(2, 7, 8), ...rowPath(8, 0, 1).reverse()], back = [...rowPath(12, 0, 2), ...colPath(2, 13, 14), ...rowPath(14, 0, 1).reverse()];
  const side = [...colPath(3, 6, 12), M[12]![4]!, ...colPath(4, 6, 11).reverse()];
  path(screen, 1, true); path(back, 1, true); path([...side, side[0]!], 1, true);

  // ---- the drawn lines
  const lines: CageLine[] = [
    { kind: 'bumper', name: 'frontBumperSeam', path: seamF }, { kind: 'bumper', name: 'rearBumperSeam', path: seamR },
    { kind: 'bonnet', name: 'bonnetShut', path: colPath(3, 1, 6) }, { kind: 'bonnet', name: 'bonnetFront', path: rowPath(1, 0, 3) }, { kind: 'bonnet', name: 'bonnetRear', path: rowPath(6, 0, 3) },
    { kind: 'crease', name: 'bonnetCrease', path: colPath(2, 1, 6), w: 0.6 }, { kind: 'crease', name: 'shoulder', path: colPath(5, 1, 17), w: 0.6 },
    { kind: 'door', name: 'doorFront', path: rowPath(6, 4, 8) }, { kind: 'door', name: 'doorMid', path: rowPath(9, 4, 8) }, { kind: 'door', name: 'doorRear', path: [M[12]![4]!, M[12]![5]!, M[12]![6]!] },
    { kind: 'door', name: 'doorFoot', path: colPath(8, 6, 11) }, { kind: 'panel', name: 'sillLine', path: colPath(8, 5, 6) },
    { kind: 'glass', name: 'windscreen', path: screen }, { kind: 'glass', name: 'sideGlass', path: side, closed: true }, { kind: 'glass', name: 'rearWindow', path: back },
    { kind: 'trim', name: 'bPillar', path: [M[9]![3]!, M[9]![4]!], w: 2.5 }, { kind: 'trim', name: 'quarterBar', path: [M[11]![3]!, M[11]![4]!], w: 1.4 },
    { kind: 'boot', name: 'bootLid', path: [...rowPath(14, 0, 2), ...colPath(2, 15, 17), BR[0]![5]!] }, { kind: 'crease', name: 'deckEdge', path: tailEdge },
    { kind: 'crease', name: 'bumperEdgeF', path: BF[0]!, w: 0.6 }, { kind: 'crease', name: 'bumperEdgeR', path: BR[1]!, w: 0.6 },
  ];
  const drawn = lines.filter(l => o.glass || !/^(windscreen|sideGlass|rearWindow|bPillar|quarterBar)$/.test(l.name));
  const loops: Record<string, number[]> = { frontBumper: seamF, rearBumper: seamR, frontBumperFoot: BF[BF.length - 1]!, rearBumperFoot: BR[BR.length - 1]!, frontBumperArch: [M[0]![6]!, ...BF.map(r => r[6]!)], rearBumperArch: BR.map(r => r[0]!),
    bonnet: [...rowPath(1, 0, 3), ...colPath(3, 2, 6), ...rowPath(6, 0, 2).reverse()], doorF: [...rowPath(6, 3, 8), ...colPath(8, 7, 9), ...rowPath(9, 3, 7).reverse(), ...colPath(3, 7, 8).reverse()],
    doorR: [...rowPath(9, 3, 8), ...colPath(8, 10, 11), ...rowPath(11, 6, 7).reverse(), M[12]![6]!, M[12]![5]!, M[12]![4]!, ...colPath(3, 10, 12).reverse()],
    bootLid: [...rowPath(14, 0, 2), ...colPath(2, 15, 17), BR[0]![5]!, BR[0]![6]!, BR[0]![7]!] };

  // ---- the other half
  const n = P.length, mirror: number[] = []; for (let v = 0; v < n; v++) mirror.push(Math.abs(P[v]![1]) < 1e-6 ? v : P.push([P[v]![0], -P[v]![1], P[v]![2]]) - 1);
  for (let v = n; v < P.length; v++) mirror.push(mirror.indexOf(v));
  const nf = F.length; for (let k = 0; k < nf; k++) { F.push(F[k]!.map(v => mirror[v]!).reverse()); tag.push({ ...tag[k]!, right: true }); }
  for (const [key, s] of [...sharp]) { const [a, b] = key.split('|').map(Number) as [number, number], mk = ekey(mirror[a]!, mirror[b]!); sharp.set(mk, s); if (crease.has(key)) crease.add(mk); }
  if (o.dims) { const f = frameOf(o.dims); for (let v = 0; v < P.length; v++) P[v] = f.at(P[v]!); }
  return { P, F, sharp, tag, M, W: BR, crease, lines: drawn, loops, mirror };
}
export type { Mat };
