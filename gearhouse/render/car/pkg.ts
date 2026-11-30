// A whole car made in Blender (docs/systems/139 §2): a package of part files and one index (car.json) built into a
// mesh as it is: its parts by name, its materials mapped onto the renderer's kinds, its own corner normals, its opening
// panels on the hinge system's bones (render/car/hinge.ts), its close-up model as Mesh.close. Nothing generic is added
// (no closure, no found hinges, no panel extras): what the package brings is what is drawn.
//
// car.json: { parts: [{ name, file, mat, hinge?, socket? }], hinges: [{ name, a, b, open }], close?: { parts, hinges }, texture?, sockets?, stylize? }
// each part file: { positions, normals?, uvs?, indices? } (mm, the car's axes: x back from the nose, y left, z up), or
// the triangle format of render/car/external.ts ({ texture, tris }).
import { Build, type Kind, type Mesh, type V } from './mesh';
import type { PanelHinge, PanelKind } from './hinge';
import type { ExtPart } from './external';

export interface PkgPart { name: string; file: string; mat: string; hinge?: string; /** the socket this part sits in (a tuning kit's part may take its place); none: the base chassis */ socket?: string }
/** a socket: the Blender object that fills it as built, and that object's parts (one a material) */
export interface PkgSocket { object: string; parts: string[] }
export interface PkgHinge { name: string; a: V; b: V; open: number; kind?: PanelKind; shut?: number }
export interface PkgLod { parts: PkgPart[]; hinges?: PkgHinge[] }
export interface CarPkg extends PkgLod { close?: PkgLod; /** the car's picture beside car.json (its parts' uvs on it) */ texture?: string; length?: number; sockets?: Record<string, PkgSocket>;
  /** the stylized proportions already put on the package's numbers (factors of the real car; drop: mm lower on its wheels) */ stylize?: { length: number; wheelbase: number; height: number; width: number; drop?: number } | null }
export interface PkgGeom { positions: number[]; normals?: number[]; uvs?: number[]; indices?: number[] }
export type PkgFile = PkgGeom | ExtPart;

/** a package material's look: colour, gloss, the renderer's kind ('paint' takes the car's paint) */
export const PKG_MATS: Record<string, [string, number, Kind]> = {
  paint: ['#b9bdc3', 0.6, 'paint'], glass: ['#3b4650', 0.9, 'glass'], rubber: ['#1b1b1d', 0.08, 'plain'], tyre: ['#1d1d1f', 0.1, 'tyre'],
  chrome: ['#d6d9dd', 0.95, 'chrome'], metal: ['#9da1a6', 0.6, 'metal'], lamp: ['#d9dde1', 0.8, 'lens'], lamp_red: ['#a8221d', 0.7, 'lens'],
  lamp_amber: ['#d8891c', 0.7, 'lens'], dark: ['#26272a', 0.25, 'plain'], trim_black: ['#1e1f21', 0.3, 'plain'], grille: ['#1f2023', 0.3, 'grille'],
  interior: ['#38383b', 0.15, 'plain'], leather: ['#3a3532', 0.2, 'leather'],
  /* white under the car's picture, which gives its colour (lamp interiors, meshes: nothing drawn by rule on them) */ painted: ['#ffffff', 0.45, 'plain'],
  /* a lamp's clear cover over its modelled inside: glass at a gloss under 0.5, which the renderer draws as a clearer pane */ lens: ['#dfe6ea', 0.12, 'glass'],
  /* alpha-tested, both sides drawn (docs/systems/139 §2-2a): white under the car's picture, cut where its alpha is under 0.5 (a wheel's spokes) */ cutout: ['#ffffff', 0.35, 'plain'] };
/** the material slots whose triangles are cut by the picture's alpha */
const CUT_MATS = new Set(['cutout']);

/** a panel's kind from its hinge's name (doorL, bonnet, boot, hatch; hood and trunk read as bonnet and boot) */
export function hingeKind(h: PkgHinge): PanelKind {
  if (h.kind) return h.kind; const n = h.name.toLowerCase();
  return /door/.test(n) ? 'door' : /bonnet|hood/.test(n) ? 'bonnet' : /hatch|tailgate/.test(n) ? 'hatch' : 'boot'; }

const look = (mat: string, paint?: string): [string, number, Kind] => { const m = PKG_MATS[mat] ?? (/^#[0-9a-f]{6}$/i.test(mat) ? [mat, 0.3, 'plain'] : ['#808080', 0.2, 'plain']);
  return m[2] === 'paint' && paint ? [paint, m[1], 'paint'] : m; };

/** one level of detail of a package as a mesh (`files`: each part file by its name in car.json) */
function lodMesh(L: PkgLod, files: Record<string, PkgFile>, o: { paint?: string; skin?: boolean; length?: number }): Mesh {
  const b = new Build(); let x0 = Infinity, x1 = -Infinity;
  for (const p of L.parts) { const f = files[p.file]; if (!f) continue;
    if ('tris' in f) { for (const t of f.tris) { const [c, g, k] = look(t.m === 'paint' ? 'paint' : PKG_MATS[t.m] ? t.m : p.mat, o.paint); b.name(p.name).mat(c, g, k);
        const q = t.p, v = (i: number): V => [q[i * 3]!, q[i * 3 + 1]!, q[i * 3 + 2]!]; b.tri(v(0), v(1), v(2)).normals(t.n); if (o.skin) b.skinUV(t.uv, CUT_MATS.has(t.m)); for (let i = 0; i < 9; i += 3) { x0 = Math.min(x0, q[i]!); x1 = Math.max(x1, q[i]!); } }
      continue; }
    const P = f.positions, N = f.normals, U = f.uvs, I = f.indices ?? Array.from({ length: P.length / 3 }, (_, i) => i), [c, g, k] = look(p.mat, o.paint), cut = CUT_MATS.has(p.mat); b.name(p.name).mat(c, g, k);
    const v = (i: number): V => [P[i * 3]!, P[i * 3 + 1]!, P[i * 3 + 2]!];
    for (let t = 0; t + 2 < I.length; t += 3) { const [i, j, l] = [I[t]!, I[t + 1]!, I[t + 2]!]; b.tri(v(i), v(j), v(l));
      if (N && N.length === P.length) b.normals([i, j, l].flatMap(q => [N[q * 3]!, N[q * 3 + 1]!, N[q * 3 + 2]!]));
      if (o.skin && U && U.length * 3 === P.length * 2) b.skinUV([i, j, l].flatMap(q => [U[q * 2]!, U[q * 2 + 1]!]), cut); }
    for (let i = 0; i < P.length; i += 3) { x0 = Math.min(x0, P[i]!); x1 = Math.max(x1, P[i]!); } }
  const M = b.mesh(o.length ?? (x1 > x0 ? x1 - x0 : 4500));
  const hinges: PanelHinge[] = (L.hinges ?? []).map(h => ({ id: h.name, kind: hingeKind(h), parts: L.parts.filter(p => p.hinge === h.name).map(p => p.name), axis: [h.a, h.b] as const, open: h.open, ...(h.shut !== undefined ? { shut: h.shut } : {}) }))
    .filter(h => h.parts.length);
  if (hinges.length) M.hinges = hinges;
  return M; }

/** a package as the car's mesh: its race model, its close-up one on it (Mesh.close) when it has one */
export function pkgMesh(pkg: CarPkg, files: Record<string, PkgFile>, o: { paint?: string; base?: string } = {}): Mesh {
  const skin = !!pkg.texture, M = lodMesh(pkg, files, { ...o, skin, ...(pkg.length ? { length: pkg.length } : {}) });
  if (pkg.close?.parts.length) { const C = lodMesh({ ...pkg.close, hinges: pkg.close.hinges ?? pkg.hinges ?? [] }, files, { ...o, skin, length: M.length });
    // the panels open by one state (the viewer's, in the race model's hinge order): the close model's hinges in that order
    const order = (M.hinges ?? C.hinges ?? []).map(h => h.id);
    if (C.hinges) C.hinges.sort((a, b) => (order.indexOf(a.id) + 1 || 99) - (order.indexOf(b.id) + 1 || 99)); if (!M.hinges && C.hinges) M.hinges = C.hinges.map(h => ({ ...h, parts: [] }));
    M.close = C; }
  if (pkg.texture) { const s = { url: (o.base ?? '') + pkg.texture }; M.skin = s; if (M.close) M.close.skin = s; }
  return M; }

/** where a package may be beside the page: the published preview's copy first, then the source tree (dev server) */
const bases = (id: string) => [`pkg/${id}/`, `render/car/${id}/pkg2/`, `../render/car/${id}/pkg2/`, `/render/car/${id}/pkg2/`];
export const PKG_BASES: Record<string, string[]> = { n33: bases('n33'), e46: bases('e46') };

type Fetch = (url: string) => Promise<{ ok: boolean; json(): Promise<unknown> }>;
const found = new Map<string, Promise<{ base: string; pkg: CarPkg } | null>>();
/** the package's index and where it was found (null: not there); asked once a page */
export function pkgIndex(id: string, get: Fetch = u => fetch(u)): Promise<{ base: string; pkg: CarPkg } | null> {
  let p = found.get(id); if (p) return p;
  p = (async () => { for (const base of PKG_BASES[id] ?? []) { try { const r = await get(base + 'car.json'); if (!r.ok) continue; const pkg = await r.json() as CarPkg; if (Array.isArray(pkg?.parts)) return { base, pkg }; } catch { /* try the next place */ } } return null; })();
  found.set(id, p); return p; }

/** the package's mesh, its part files fetched (null: the package is not there or a file is missing) */
export async function loadPkg(id: string, o: { paint?: string; get?: Fetch } = {}): Promise<Mesh | null> {
  const get: Fetch = o.get ?? (u => fetch(u)), at = await pkgIndex(id, get); if (!at) return null;
  const names = [...new Set([...at.pkg.parts, ...(at.pkg.close?.parts ?? [])].map(p => p.file))], files: Record<string, PkgFile> = {};
  try { await Promise.all(names.map(async f => { const r = await get(at.base + f); if (!r.ok) throw new Error(f); files[f] = await r.json() as PkgFile; })); }
  catch (e) { console.warn('car package', id, e); return null; }
  return pkgMesh(at.pkg, files, { ...(o.paint ? { paint: o.paint } : {}), base: at.base }); }
