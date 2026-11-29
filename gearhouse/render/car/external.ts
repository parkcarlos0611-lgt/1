// Parts made outside the game (docs/systems/129 §5, 132 §3): a part file from Blender (JSON: each triangle's corners,
// its corner normals, its corners on the part's picture, its material; the picture beside it as PNG) built into a mesh
// with its own normals and picture, and laid into a car's body in place of the parts it replaces.
import { Build, type Mesh, type MeshLine, type SkinTex, type V } from './mesh';

/** one triangle of a part file: its material's name, corners (mm, the car's axes), corner normals, corners on the picture (u, v up) */
export interface ExtTri { m: string; p: number[]; n: number[]; uv: number[] }
/** a part file (tools/blender/*.py writes them) */
export interface ExtPart { texture: string; tris: ExtTri[] }

/** a part file as a mesh: the triangles of its paint material in the car's paint (`paint`, gloss), the rest white so its
 *  picture gives their colour; each part named `name` (paint) or `name_<material>`; its normals and picture coordinates kept */
export function extPartMesh(part: ExtPart, o: { length: number; name: string; paint: string; gloss?: number }): Mesh {
  const b = new Build(), sorted = [...part.tris].sort((x, y) => x.m < y.m ? -1 : x.m > y.m ? 1 : 0); let last = '';
  for (const t of sorted) { if (t.m !== last) { last = t.m; if (t.m === 'paint') b.name(o.name).mat(o.paint, o.gloss ?? 0.6, 'paint'); else b.name(o.name + '_' + t.m).mat('#ffffff', 0.2, 'plain'); }
    const q = t.p, v = (k: number): V => [q[k * 3]!, q[k * 3 + 1]!, q[k * 3 + 2]!]; b.tri(v(0), v(1), v(2)).normals(t.n).skinUV(t.uv); }
  return b.mesh(o.length); }

/** a mesh without the triangles of the named parts (each per-triangle layer kept in step) */
export function dropParts(M: Mesh, hide: (name: string) => boolean): Mesh {
  const keep: number[] = []; for (let t = 0; t < M.n; t++) if (!hide(M.names?.[M.part[t]!] ?? '')) keep.push(t);
  const pick = <A extends Float32Array | Uint8Array | Int16Array>(a: A | undefined, w: number): A | undefined => { if (!a || a.length !== M.n * w) return undefined; const o = new (a.constructor as new (n: number) => A)(keep.length * w); keep.forEach((t, j) => o.set(a.subarray(t * w, t * w + w), j * w)); return o; };
  const out: Mesh = { ...M, n: keep.length, pos: pick(M.pos, 9)!, col: pick(M.col, 3)!, gloss: pick(M.gloss, 1)!, part: pick(M.part, 1)!, kind: pick(M.kind, 1)!, tex: pick(M.tex, 1)! };
  for (const [k, w] of [['uv', 9], ['shade', 9], ['skinUV', 6], ['bone', 1], ['dial', 1]] as const) { const a = pick(M[k] as Float32Array | Uint8Array | undefined, w); if (a) (out as unknown as Record<string, unknown>)[k] = a; else delete (out as unknown as Record<string, unknown>)[k]; }
  return out; }

/** a body with some of its parts replaced by a part made elsewhere: `hide` the parts it replaces, `dropLine` the drawn
 *  lines that went with them; the new part's picture becomes the body's own (Mesh.skin) */
export function withExtPart(body: Mesh, add: Mesh, skin: SkinTex, o: { hide: (name: string) => boolean; dropLine?: (l: MeshLine) => boolean }): Mesh {
  const kept = dropParts(body, o.hide), names = [...(kept.names ?? [])], off = names.length, n = kept.n + add.n;
  const cat = <A extends Float32Array | Uint8Array | Int16Array>(a: A, b: A): A => { const r = new (a.constructor as new (n: number) => A)(a.length + b.length); r.set(a); r.set(b, a.length); return r; };
  const layer = (a: Float32Array | undefined, b: Float32Array | undefined, w: number, fill = 0) => { if (!a && !b) return undefined; const r = new Float32Array(n * w).fill(fill); if (a) r.set(a); if (b) r.set(b, kept.n * w); return r; };
  const part = new Int16Array(n); part.set(kept.part); for (let t = 0; t < add.n; t++) part[kept.n + t] = add.part[t]! + off; names.push(...(add.names ?? []));
  const uv = layer(kept.uv, add.uv, 9), shade = layer(kept.shade, add.shade, 9), skinUV = layer(kept.skinUV, add.skinUV, 6, NaN);
  const out: Mesh = { ...kept, n, names, part, pos: cat(kept.pos, add.pos), col: cat(kept.col, add.col), gloss: cat(kept.gloss, add.gloss), kind: cat(kept.kind, add.kind), tex: cat(kept.tex, add.tex), skin,
    ...(uv ? { uv } : {}), ...(shade ? { shade } : {}), ...(skinUV ? { skinUV } : {}), ...(kept.lines ? { lines: kept.lines.filter(l => !o.dropLine?.(l)) } : {}) };
  if (kept.bone) { const b = new Uint8Array(n); b.set(kept.bone); out.bone = b; } if (kept.dial) { const d = new Uint8Array(n); d.set(kept.dial); out.dial = d; }
  return out; }

/** the part files a page has loaded, by slot, and whether to use them (a flag: `?blender=1`; never the default) */
export const EXT_PARTS: { on: boolean; parts: Record<string, { part: ExtPart; skin: SkinTex }> } = { on: false, parts: {} };

/** the front bumper made in Blender (docs/systems/129) on the front-engined coupe's stock body: its paint, fog and grille
 *  parts out, the arch lip and the floor in front of it kept; null when the flag is off or the file not loaded */
export function coupeBumperF(body: Mesh): Mesh | null { const x = EXT_PARTS.on ? EXT_PARTS.parts.coupeBumperF : undefined; if (!x) return null;
  const pi = body.names?.indexOf('bumperF') ?? -1; let t0 = -1; for (let t = 0; t < body.n && pi >= 0; t++) if (body.part[t] === pi) { t0 = t; break; }
  const paint = t0 >= 0 ? '#' + [0, 1, 2].map(k => body.col[t0 * 3 + k]!.toString(16).padStart(2, '0')).join('') : '#b9bdc3', gloss = t0 >= 0 ? body.gloss[t0]! : 0.6;
  const HIDE = new Set(['bumperF', 'duct', 'intake', 'lipTray', 'lipF', 'pocket', 'pocketMesh', 'lipSlot', 'sideDuct', 'intakeRim', 'pocketRim', 'ductRim', 'sideDuctRim', 'lipSlotRim', 'pocketBar', 'fogLampRim', 'turnF']);
  const add = extPartMesh(x.part, { length: body.length, name: 'bumperF', paint, gloss });
  return withExtPart(body, add, x.skin, { hide: n => HIDE.has(n), dropLine: l => l.kind === 'bumper' && !/bumperR/.test((l as { name?: string }).name ?? '') }); }
