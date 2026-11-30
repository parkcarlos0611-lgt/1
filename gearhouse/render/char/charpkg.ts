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
  face: ['#ffffff', 0.1, 'skin'], skin: ['#efbd95', 0.1, 'facet'], hair: ['#363a47', 0.15, 'facet'],
  shirt: ['#f3eee4', 0.1, 'facet'], jeans: ['#3f5f9c', 0.1, 'facet'], shoe: ['#f1f1ee', 0.1, 'facet'], sole: ['#d8d6d0', 0.1, 'facet'] };

/** where the part's cell lies: the cell for its region under this expression (blink and talk over it) */
export function cellOf(pkg: CharPkg, region: 'eyes' | 'mouth', o: { expr?: string; blink?: boolean; talk?: boolean } = {}): number {
  const e = pkg.expressions[o.expr ?? 'neutral'] ?? pkg.expressions.neutral ?? [0, 0];
  return region === 'eyes' ? (o.blink ? pkg.blink : e[0]) : (o.talk ? pkg.talk : e[1]); }
/** a cell's uv (0..1 inside it, v down the picture) on the whole atlas, as Mesh.skinUV takes it (v up the picture) */
export function atlasUV(pkg: CharPkg, cell: number, u: number, v: number): [number, number] {
  const { cols, rows } = pkg.cells, c = cell % cols, r = Math.floor(cell / cols);
  return [(c + Math.min(1, Math.max(0, u))) / cols, 1 - (r + Math.min(1, Math.max(0, v))) / rows]; }

/** a character package as a mesh: the race (world) model, or the close one; the face in the expression asked */
export function charMesh(pkg: CharPkg, files: Record<string, PkgGeom>, o: { expr?: string; blink?: boolean; talk?: boolean; close?: boolean; base?: string; /** the atlas's address in place of base + texture (a page with it inline) */ texture?: string } = {}): Mesh {
  const L = o.close && pkg.close?.parts.length ? pkg.close : pkg, b = new Build();
  for (const p of L.parts) { const f = files[p.file]; if (!f) continue; const m = CHAR_MATS[p.mat] ?? ['#808080', 0.1, 'facet' as Kind];
    const colour = pkg.colours?.[p.mat] ?? m[0]; b.name(p.name).mat(colour, m[1], m[2]);
    const P = f.positions, N = f.normals, U = f.uvs, I = f.indices ?? Array.from({ length: P.length / 3 }, (_, i) => i);
    const cell = p.region ? cellOf(pkg, p.region, o) : -1, v = (i: number): V => [P[i * 3]!, P[i * 3 + 1]!, P[i * 3 + 2]!];
    for (let t = 0; t + 2 < I.length; t += 3) { const q = [I[t]!, I[t + 1]!, I[t + 2]!]; b.tri(v(q[0]!), v(q[1]!), v(q[2]!));
      if (N && N.length === P.length) b.normals(q.flatMap(k => [N[k * 3]!, N[k * 3 + 1]!, N[k * 3 + 2]!]));
      if (cell >= 0 && U && U.length * 3 === P.length * 2) b.skinUV(q.flatMap(k => atlasUV(pkg, cell, U[k * 2]!, U[k * 2 + 1]!))); } }
  const M = b.mesh(pkg.length); M.lines = []; M.skin = { url: o.texture ?? (o.base ?? '') + pkg.texture }; return M; }
