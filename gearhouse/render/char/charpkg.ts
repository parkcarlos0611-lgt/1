// A character made in Blender (docs/systems/149): the car package's conventions (render/car/pkg.ts) for a person. An
// index (char.json) names part files, each { positions, normals, uvs, indices } in mm on the cars' axes (x back from the
// face, y to the left, z up); the materials map onto the renderer's character kinds: 'facet' (one normal a triangle,
// five steps of light) and 'skin' (the face: smooth, two tones), both outlined at half the cars' width.
//
// The face is painted, not modelled: one picture (the expression atlas) holds the cells, each a whole face; a face
// part is either the eyes' half ('eyes': brows, eyes) or the mouth's ('mouth'), and an expression picks a cell for
// each, so blinking and talking are the eyes' and the mouth's own cells over any expression (docs/systems/149 §5-2).
// The part files' uvs are in a cell's own 0..1 (v down the picture); the cell is put on when the mesh is built.
import { Build, type Kind, type Mesh, type V } from '../car/mesh';
import type { PkgGeom } from '../car/pkg';

export interface CharPart { name: string; file: string; mat: string; /** a face part's half: which cell set it takes */ region?: 'eyes' | 'mouth' }
export interface CharLod { parts: CharPart[] }
export interface CharPkg extends CharLod { char: string; /** the model's extent along x (mm): its middle is set on the place given */ length: number;
  /** the expression atlas beside char.json, and its grid of cells */ texture: string; cells: { cols: number; rows: number };
  /** each expression's cells: [eyes, mouth] (cell numbers, row by row) */ expressions: Record<string, [number, number]>;
  /** the blink's eyes and the talk's mouth */ blink: number; talk: number; close?: CharLod;
  /** the materials' colours (the face's is white: the atlas gives its colour) */ colours?: Record<string, string> }

/** a character material's look: colour, gloss, the renderer's kind */
export const CHAR_MATS: Record<string, [string, number, Kind]> = {
  face: ['#ffffff', 0.1, 'skin'], skin: ['#f6b47a', 0.1, 'facet'], hair: ['#4a3f46', 0.15, 'hair'],
  shirt: ['#f3eee4', 0.1, 'facet'], jeans: ['#3f5f9c', 0.1, 'facet'], seam: ['#2c4474', 0.1, 'facet'], shoe: ['#f1f1ee', 0.1, 'facet'], sole: ['#c4c0b8', 0.1, 'facet'], lace: ['#9e9c97', 0.1, 'facet'] };

/** where the part's cell lies: the cell for its region under this expression (blink and talk over it) */
export function cellOf(pkg: CharPkg, region: 'eyes' | 'mouth', o: { expr?: string; blink?: boolean; talk?: boolean } = {}): number {
  const e = pkg.expressions[o.expr ?? 'neutral'] ?? pkg.expressions.neutral ?? [0, 0];
  return region === 'eyes' ? (o.blink ? pkg.blink : e[0]) : (o.talk ? pkg.talk : e[1]); }
/** a cell's uv (0..1 inside it, v down the picture) on the whole atlas, as Mesh.skinUV takes it (v up the picture) */
export function atlasUV(pkg: CharPkg, cell: number, u: number, v: number): [number, number] {
  const { cols, rows } = pkg.cells, c = cell % cols, r = Math.floor(cell / cols);
  return [(c + Math.min(1, Math.max(0, u))) / cols, 1 - (r + Math.min(1, Math.max(0, v))) / rows]; }

type Xf = (p: V) => V;
/** a corner's skinned place: two bones and the first one's weight */
type Skin = (i: number, p: V) => V;
function addParts(b: Build, pkg: { colours?: Record<string, string> }, parts: CharPart[], files: Record<string, PkgGeom>, cellFor: (p: CharPart) => number, cellUV: (cell: number, u: number, v: number) => [number, number],
  place: (f: PkgGeom & { bones?: number[]; w?: number[] }) => { at: Skin; turn?: (i: number, n: V) => V }) {
  for (const p of parts) { const f = files[p.file] as (PkgGeom & { bones?: number[]; w?: number[] }) | undefined; if (!f) continue; const m = CHAR_MATS[p.mat] ?? ['#808080', 0.1, 'facet' as Kind];
    const colour = pkg.colours?.[p.mat] ?? m[0]; b.name(p.name).mat(colour, m[1], m[2]);
    const P = f.positions, N = f.normals, U = f.uvs, I = f.indices ?? Array.from({ length: P.length / 3 }, (_, i) => i), X = place(f);
    const cell = cellFor(p), v = (i: number): V => X.at(i, [P[i * 3]!, P[i * 3 + 1]!, P[i * 3 + 2]!]);
    for (let t = 0; t + 2 < I.length; t += 3) { const q = [I[t]!, I[t + 1]!, I[t + 2]!]; b.tri(v(q[0]!), v(q[1]!), v(q[2]!));
      if (N && N.length === P.length) b.normals(q.flatMap(k => { const n: V = [N[k * 3]!, N[k * 3 + 1]!, N[k * 3 + 2]!]; return X.turn ? X.turn(k, n) : n; }));
      if (cell >= 0 && U && U.length * 3 === P.length * 2) b.skinUV(q.flatMap(k => cellUV(cell, U[k * 2]!, U[k * 2 + 1]!))); } } }

/** a character package as a mesh: the race (world) model, or the close one; the face in the expression asked */
export function charMesh(pkg: CharPkg, files: Record<string, PkgGeom>, o: { expr?: string; blink?: boolean; talk?: boolean; close?: boolean; base?: string; /** the atlas's address in place of base + texture (a page with it inline) */ texture?: string } = {}): Mesh {
  const L = o.close && pkg.close?.parts.length ? pkg.close : pkg, b = new Build();
  addParts(b, pkg, L.parts, files, p => p.region ? cellOf(pkg, p.region, o) : -1, (c, u, v) => atlasUV(pkg, c, u, v), () => ({ at: (_i, p) => p }));
  const M = b.mesh(pkg.length); M.lines = []; M.skin = { url: o.texture ?? (o.base ?? '') + pkg.texture }; return M; }

// ---- the body (docs/systems/149 §8-4, S2): its parts carry two bones a corner and the first one's weight; the package
//      holds the skeleton (each bone's joint, in the model's mm) and named poses (a rotation a bone, in its parent's
//      frame; every bone's rest frame lines up with the model's axes); the head package goes on the head bone ----
export interface CharBone { name: string; parent: number; /** the joint (mm, the model's axes) */ head: V }
export interface CharBody extends CharLod { char: string; length: number; close?: CharLod;
  skeleton: { bones: CharBone[]; poses: Record<string, Record<string, number[][]>> };
  /** where the head package sits: its neck's foot on this point (mm), carried by this bone */ head: { pkg: string; bone: string; neckFoot: V };
  colours?: Record<string, string> }
/** a 3 x 4 transform: rotation rows r and the offset */
export interface Xform { r: number[][]; t: V }
const apply = (m: Xform, p: V): V => [m.r[0]![0]! * p[0] + m.r[0]![1]! * p[1] + m.r[0]![2]! * p[2] + m.t[0], m.r[1]![0]! * p[0] + m.r[1]![1]! * p[1] + m.r[1]![2]! * p[2] + m.t[1], m.r[2]![0]! * p[0] + m.r[2]![1]! * p[1] + m.r[2]![2]! * p[2] + m.t[2]];
const turnBy = (m: Xform, p: V): V => [m.r[0]![0]! * p[0] + m.r[0]![1]! * p[1] + m.r[0]![2]! * p[2], m.r[1]![0]! * p[0] + m.r[1]![1]! * p[1] + m.r[1]![2]! * p[2], m.r[2]![0]! * p[0] + m.r[2]![1]! * p[1] + m.r[2]![2]! * p[2]];
const mulR = (a: number[][], b: number[][]): number[][] => a.map(row => [0, 1, 2].map(j => row[0]! * b[0]![j]! + row[1]! * b[1]![j]! + row[2]! * b[2]![j]!));
const I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
/** each bone's whole transform in a pose (rest: identity): its parent's, then its own rotation about its joint */
export function poseBones(body: CharBody, pose = 'apose'): Xform[] { const P = body.skeleton.poses[pose] ?? {}, out: Xform[] = [];
  body.skeleton.bones.forEach((bn, i) => { const r = P[bn.name] ?? I3, j = bn.head, rj = turnBy({ r, t: [0, 0, 0] }, j), own: Xform = { r, t: [j[0] - rj[0], j[1] - rj[1], j[2] - rj[2]] };
    const par = bn.parent >= 0 ? out[bn.parent]! : null; out[i] = par ? { r: mulR(par.r, own.r), t: apply(par, own.t) } : own; });
  return out; }
/** a skinned corner: its two bones' transforms blended by the weight */
export function skinPoint(X: Xform[], b0: number, b1: number, w: number, p: V): V { const a = apply(X[b0]!, p); if (b1 === b0 || w >= 1) return a; const c = apply(X[b1]!, p);
  return [a[0] * w + c[0] * (1 - w), a[1] * w + c[1] * (1 - w), a[2] * w + c[2] * (1 - w)]; }
/** the head package's neck foot (mm, its own axes): the middle of its lowest ring (z 0) */
export function neckFoot(files: Record<string, PkgGeom>, parts: CharPart[]): V { let x = 0, y = 0, n = 0;
  for (const p of parts) { const P = files[p.file]?.positions; if (!P) continue; for (let i = 0; i < P.length; i += 3) if (Math.abs(P[i + 2]!) < 0.5) { x += P[i]!; y += P[i + 1]!; n++; } }
  return n ? [x / n, y / n, 0] : [0, 0, 0]; }
/** the whole figure as one mesh: the body in the pose asked, the head (its expression) set on the neck and carried by
 *  the head bone; world or close models */
export function figureMesh(body: CharBody, bodyFiles: Record<string, PkgGeom>, head: CharPkg, headFiles: Record<string, PkgGeom>,
  o: { pose?: string; expr?: string; blink?: boolean; talk?: boolean; close?: boolean; base?: string; texture?: string } = {}): Mesh {
  const b = new Build(), X = poseBones(body, o.pose), BL = o.close && body.close?.parts.length ? body.close : body, HL = o.close && head.close?.parts.length ? head.close : head;
  addParts(b, body, BL.parts, bodyFiles, () => -1, () => [0, 0], f => ({ at: (i, p) => f.bones && f.w ? skinPoint(X, f.bones[i * 2]!, f.bones[i * 2 + 1]!, f.w[i]!, p) : p }));
  const hb = Math.max(0, body.skeleton.bones.findIndex(x => x.name === body.head.bone)), H = X[hb]!, foot = neckFoot(headFiles, HL.parts), at = body.head.neckFoot;
  addParts(b, head, HL.parts, headFiles, p => p.region ? cellOf(head, p.region, o) : -1, (c, u, v) => atlasUV(head, c, u, v),
    () => ({ at: (_i, p) => apply(H, [p[0] - foot[0] + at[0], p[1] - foot[1] + at[1], p[2] - foot[2] + at[2]]), turn: (_i, n) => turnBy(H, n) }));
  const M = b.mesh(body.length); M.lines = []; M.skin = { url: o.texture ?? (o.base ?? '') + head.texture }; return M; }
