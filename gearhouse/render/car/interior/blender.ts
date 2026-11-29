// A cabin made in Blender (tools/blender/interior_lib.py, docs/systems/119 section 15) laid into the interior's builder:
// the file's parts keep their names, bones and own corner normals (Mesh.shade through Build.normals, docs/systems/132
// §3), so the renderer shades them soft with crisp edges where the file marks them; what the game owns is added here on
// the file's anchors: the dials' faces with their pictures, glow and needles on bones (render/car/interior/gauges.ts).
import type { Kind, LineKind, V } from '../mesh';
import { InteriorBuild, WORLD, add, mul, unit, ring, type Frame } from './build';
import type { DialBone, GaugeFace } from './gauges';

export interface BlPart { name: string; col: string; gloss: number; kind: string; /** '' | 'wheel' | 'lever' | 'handbrake' */ bone: string; /** corners: x, y, z in tenths of a mm */ v: number[]; /** the corners' normals in 127ths */ n: number[]; /** triangles' corner indices */ i: number[]; /** the corners on the cabin's own picture (u, v up, in 8192nds), in a part that takes it (tools/blender/cabin_paint.py) */ t?: number[] }
export interface BlDial { c: number[]; n: number[]; up: number[]; R: number }
export interface BlCabin { car: string; lod: string; parts: BlPart[]; lines: { kind: string; pts: number[][]; w: number; closed: boolean; bone: string; part: string }[];
  anchors: { dials: BlDial[]; stackDials?: BlDial[]; wheel: { centre: number[]; rake: number; rimR: number; grip: number; logo: number[] }; lever: { pivot: number[]; knob: number[] }; handbrake?: { pivot: number[]; grip: number[]; max: number } } }
export interface LayOpts { /** the bone a part's label stands for */ bone: (label: string) => number; /** a part's colour, gloss and kind in this car's trim (none: the file's) */ tint?: (p: BlPart) => [string, number, Kind] | null; /** parts left out */ skip?: (name: string) => boolean;
  /** where the file's points go on a frame that is not the stock one */ at?: (p: V) => V }

/** the file's parts and seams into the builder */
export function layCabin(b: InteriorBuild, cab: BlCabin, o: LayOpts): void { b.frame(WORLD);
  for (const P of cab.parts) { if (o.skip?.(P.name)) continue; const t = o.tint?.(P) ?? [P.col, P.gloss, (P.kind === 'finish' ? 'wood' : P.kind) as Kind];
    const pt = (k: number): V => { const q: V = [P.v[k * 3]! / 10, P.v[k * 3 + 1]! / 10, P.v[k * 3 + 2]! / 10]; return o.at ? o.at(q) : q; }, nm = (k: number): V => [P.n[k * 3]! / 127, P.n[k * 3 + 1]! / 127, P.n[k * 3 + 2]! / 127];
    const ts: { p: [V, V, V]; n: [V, V, V]; s?: number[] }[] = [], T = P.t; for (let k = 0; k + 2 < P.i.length; k += 3) { const a = P.i[k]!, c = P.i[k + 1]!, d = P.i[k + 2]!;
      ts.push({ p: [pt(a), pt(c), pt(d)], n: [nm(a), nm(c), nm(d)], ...(T ? { s: [a, c, d].flatMap(q => [T[q * 2]! / 8192, T[q * 2 + 1]! / 8192]) } : {}) }); }
    b.onBone(P.bone ? o.bone(P.bone) : 0).part(P.name, t[0], t[1], t[2]).ext(ts); }
  for (const L of cab.lines) { if (L.part && o.skip?.(L.part)) continue; b.onBone(L.bone ? o.bone(L.bone) : 0).line(L.kind as LineKind, L.pts.map(p => (o.at ? o.at(p as V) : p as V)), { closed: L.closed, w: L.w }); }
  b.onBone(0); }

/** the dials on the file's places: a flat face carrying its picture (it glows at night: docs/systems/127 §5), a thin red
 *  needle on its bone for each scale. `order`: which of the faces goes on which place */
export function layDials(b: InteriorBuild, places: BlDial[], faces: GaugeFace[], at?: (p: V) => V): DialBone[] { const out: DialBone[] = [], RAD = Math.PI / 180; let bone = 0; b.frame(WORLD).onBone(0);
  faces.forEach((F, i) => { const D = places[i]; if (!D) return; const N = unit(D.n as V), U = unit(D.up as V), R: V = [0, -1, 0], c0 = D.c as V, c = at ? at(c0) : c0, seg = D.R > 30 ? 16 : 10;
    b.onBone(0).part(`gaugeFace${i}`, '#0c0c0e', 0.3).fan(c, ring(c, [0, 1, 0], U, D.R, seg), N).paint(F.region, c, R, U, D.R * 2 / 0.985, D.R * 2 / 0.985);
    for (const sc of F.scales) { bone++; const pv = add(add(c, mul(R, sc.c[0] * D.R)), add(mul(U, sc.c[1] * D.R), mul(N, 2.5))), a = sc.a0 * RAD, d = add(mul(R, Math.sin(a)), mul(U, Math.cos(a))), q = add(mul(R, Math.cos(a)), mul(U, -Math.sin(a))), L = sc.r * D.R * 0.97, w = D.R > 30 ? 3.6 : 2.4;
      b.onBone(bone).part(`gaugeNeedle_${sc.id}`, '#ff3a1c', 0.3).panel([[add(pv, add(mul(d, -L * 0.12), mul(q, w / 2))), add(pv, add(mul(d, L), mul(q, 0.8)))], [add(pv, add(mul(d, -L * 0.12), mul(q, -w / 2))), add(pv, add(mul(d, L), mul(q, -0.8)))]], N);
      b.part(`gaugeHub_${sc.id}`, '#0a0a0b', 0.5).fan(add(pv, mul(N, 1.2)), ring(add(pv, mul(N, 1.2)), [0, 1, 0], U, D.R * 0.1, 6), N);
      out.push({ id: sc.id, bone, pivot: pv, right: R, up: U, min: sc.min, max: sc.max, a0: sc.a0, a1: sc.a1, rest: sc.rest, tau: sc.tau }); } });
  b.onBone(0); return out; }

/** small dials that only show (the centre stack's three): a dark glowing face, its ticks' ring and a needle at rest */
export function laySmallDials(b: InteriorBuild, places: BlDial[], at?: (p: V) => V): void { b.frame(WORLD).onBone(0);
  places.forEach((D, i) => { const N = unit(D.n as V), U = unit(D.up as V), R: V = [0, -1, 0], c0 = D.c as V, c = at ? at(c0) : c0, a = (-120 + i * 35) * Math.PI / 180, d = add(mul(R, Math.sin(a)), mul(U, Math.cos(a)));
    b.part('gaugeConsoleFace', '#0c0c0e', 0.3).fan(c, ring(c, [0, 1, 0], U, D.R, 10), N);
    b.line('trim', ring(add(c, mul(N, 0.8)), [0, 1, 0], U, D.R * 0.8, 12), { closed: true, w: 0.5 });
    b.part('gaugeNeedle_show', '#ff3a1c', 0.3).panel([[add(c, mul(N, 1.5)), add(add(c, mul(d, D.R * 0.78)), mul(N, 1.5))], [add(add(c, mul(N, 1.5)), mul(U, 1.8)), add(add(c, mul(d, D.R * 0.78)), mul(N, 1.5))]], N); }); }

/** the wheel's frame from the file's anchor (as render/car/interior/build.ts leaning: x up the column toward the driver) */
export function wheelFrame(w: BlCabin['anchors']['wheel'], at?: (p: V) => V): Frame { const a = -w.rake * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), o = w.centre as V; return { o: at ? at(o) : o, x: [c, 0, -s], y: [0, 1, 0], z: [s, 0, c] }; }
