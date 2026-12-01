// The opening panels finished (docs/systems/127 §6): what a door or a lid needs so that, swung open, it shows no void.
// Generic and small, for a body whose panels are only skins: the panel's edge closed by a shut face (a strip turned in
// along its outline, in its own colour) and an inner skin behind it (its own faces a little in, darker), both turning
// with it; a dark floor under a lid when the hinge asks for one (`bay`); two plain hinge brackets on the hinge line.
// A model that brings its own shut faces (PanelHinge.shutParts) gets only the brackets. Also the hinges a body's named
// panels imply (autoHinges), for a car whose model gives none: a door on its front edge, a bonnet on its rear edge
// (by the screen), a boot lid on its front edge. A shape agent's own hinge lines replace these.
import { Build, KINDS, type Mesh, type V } from './mesh';
import { PANEL_TRAVEL, panelBones, type PanelHinge, type PanelKind } from './hinge';
import { CABIN_CLOSURE } from './closure';

const GLASS = KINDS.indexOf('glass'), SHINE = KINDS.indexOf('shine'), PAINT = KINDS.indexOf('paint');
/** the parts that ride on a panel without being its skin: the interior's door card and its pieces, the cabin closure's
 *  lining, seal and sill cap (render/car/closure.ts) */
const CARRIED = /(Card|Lining|Seal|Belt)/;
/** how a panel's inside is finished: its inner skin's colour by kind (none: the panel's colour darkened) */
export interface PanelFinish { inner?: Partial<Record<PanelKind, string>> }
/** how deep a panel's edge is turned in (mm): a door's skin to its inner panel, a lid's */
export const PANEL_DEPTH: Record<PanelKind, number> = { door: 20, bonnet: 24, boot: 24, hatch: 24 };
const key = (p: ArrayLike<number>, i: number) => `${Math.round(p[i]! * 2)},${Math.round(p[i + 1]! * 2)},${Math.round(p[i + 2]! * 2)}`;

/** the faces that finish each panel (a mesh to join after the car's), and the hinges with those faces among their parts */
export function panelExtras(M: Mesh, hinges: readonly PanelHinge[], o: PanelFinish = {}): { extra: Mesh; hinges: PanelHinge[] } {
  const bone = panelBones(M, hinges), b = new Build(), out: PanelHinge[] = [], N = M.names ?? [];
  hinges.forEach((h, k) => { const all: number[] = []; for (let t = 0; t < M.n; t++) if (bone[t] === k + 1) all.push(t);
    // the panel's own skin: its painted faces (docs/systems/134: not the door card, the glass's seal or the sill cap
    // riding with it, whose copies 20 mm in stood in front of the card as a flat grey sheet); a panel with no paint, its faces less those
    const skin = CABIN_CLOSURE.on ? all.filter(t => !CARRIED.test(N[M.part[t]!] ?? '')) : all, painted = skin.filter(t => M.kind[t] === PAINT), tris = painted.length && CABIN_CLOSURE.on ? painted : skin;
    const own = !!h.shutParts?.length, d = PANEL_DEPTH[h.kind], names = [...h.parts];
    if (tris.length && !own) {
      // each welded point's normal (the faces' sum) and the panel's outline (edges one face uses)
      const nrm = new Map<string, V>(), P = new Map<string, V>(), use = new Map<string, number>(), dir = new Map<string, [string, string, number]>();
      for (const t of tris) { const q = t * 9, a = [0, 1, 2].map(i => key(M.pos, q + i * 3)), A = [0, 1, 2].map(i => [M.pos[q + i * 3]!, M.pos[q + i * 3 + 1]!, M.pos[q + i * 3 + 2]!] as V);
        const u = [A[1]![0] - A[0]![0], A[1]![1] - A[0]![1], A[1]![2] - A[0]![2]], v = [A[2]![0] - A[0]![0], A[2]![1] - A[0]![1], A[2]![2] - A[0]![2]], n: V = [u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, u[0]! * v[1]! - u[1]! * v[0]!];
        a.forEach((s, i) => { P.set(s, A[i]!); const o = nrm.get(s) ?? [0, 0, 0]; nrm.set(s, [o[0] + n[0], o[1] + n[1], o[2] + n[2]]); const e = a[(i + 1) % 3]!, ek = s < e ? `${s}|${e}` : `${e}|${s}`; use.set(ek, (use.get(ek) ?? 0) + 1); dir.set(ek, [s, e, t]); }); }
      // inward: against the skin's outward side, which faces away from the car's middle (its normals are wound either way)
      const mid: V = [M.length / 2, 0, 500], inward = (s: string): V => { const n = nrm.get(s)!, p = P.get(s)!, l = Math.hypot(...n) || 1, out = n[0] * (p[0] - mid[0]) + n[1] * (p[1] - mid[1]) + n[2] * (p[2] - mid[2]) > 0 ? -1 : 1; return [n[0] / l * out * d, n[1] / l * out * d, n[2] / l * out * d]; };
      const inner = (s: string): V => { const p = P.get(s)!, w = inward(s); return [p[0] + w[0], p[1] + w[1], p[2] + w[2]]; };
      const sh = (t: number, k2: number): string => { const c = M.col; const r = Math.round(c[t * 3]! * k2), g = Math.round(c[t * 3 + 1]! * k2), bb = Math.round(c[t * 3 + 2]! * k2); return '#' + [r, g, bb].map(x => Math.max(0, Math.min(255, x)).toString(16).padStart(2, '0')).join(''); };
      const t0 = tris.find(t => M.kind[t] !== GLASS && M.kind[t] !== SHINE) ?? tris[0]!;
      b.name(`${h.id}Shut`).mat(sh(t0, 0.92), 0.4, M.kind[t0] === KINDS.indexOf('paint') ? 'paint' : 'plain');
      for (const [ek, n] of use) { if (n !== 1) continue; const [s, e] = dir.get(ek)!; const A = P.get(s)!, B = P.get(e)!, Bi = inner(e), Ai = inner(s); b.tri(B, A, Ai).tri(B, Ai, Bi); }
      b.name(`${h.id}Inner`).mat((CABIN_CLOSURE.on ? o.inner?.[h.kind] : undefined) ?? sh(t0, 0.62), 0.2, 'plain');   // a door's inside in the cabin's trim when the car has one
      for (const t of tris) { if (M.kind[t] === GLASS || M.kind[t] === SHINE) continue; const q = t * 9, a = [0, 1, 2].map(i => key(M.pos, q + i * 3)); b.tri(inner(a[0]!), inner(a[2]!), inner(a[1]!)); }
      names.push(`${h.id}Shut`, `${h.id}Inner`);
      // the floor under a lid: the panel's own outline dropped by `bay`, dark, staying with the body
      if (h.bay) { b.name(`${h.id}Bay`).mat('#1b1c1e', 0.05, 'plain'); for (const t of tris) { const q = t * 9, A = [0, 1, 2].map(i => [M.pos[q + i * 3]!, M.pos[q + i * 3 + 1]!, M.pos[q + i * 3 + 2]! - h.bay!] as V); b.tri(A[0]!, A[1]!, A[2]!); } } }
    // two brackets on the hinge line, a fifth of the way in from each end: plain dark steel blocks (a shape agent models the real ones)
    const [a, c] = h.axis; b.name('hingeBracket').mat('#2a2b2d', 0.3, 'plain');
    for (const f of [0.2, 0.8]) { const p: V = [a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f, a[2] + (c[2] - a[2]) * f]; b.box(p[0] - 18, p[0] + 18, p[1] - 12, p[1] + 12, p[2] - 18, p[2] + 18); }
    out.push({ ...h, parts: names }); });
  return { extra: b.mesh(M.length), hinges: out }; }

/** a part's points (mm) on a side (1 left, -1 right, 0 both) */
function pointsOf(M: Mesh, parts: readonly string[], side: 1 | -1 | 0): V[] { const want = new Set(parts), out: V[] = [];
  for (let t = 0; t < M.n; t++) { if (!want.has(M.names?.[M.part[t]!] ?? '')) continue; for (let i = 0; i < 3; i++) { const q = t * 9 + i * 3, p: V = [M.pos[q]!, M.pos[q + 1]!, M.pos[q + 2]!]; if (!side || p[1] * side > 0) out.push(p); } }
  return out; }
/** the hinges a body's named panels imply: `door` (both doors, one part a side), `bonnet`, `boot` (the part names are
 *  the model's own; `card` the interior's door card parts by side, which swing with the doors). None where the mesh has no such part */
export function autoHinges(M: Mesh, o: { door?: readonly string[]; bonnet?: readonly string[]; boot?: readonly string[]; card?: (side: 1 | -1) => string[]; bay?: { bonnet?: number; boot?: number } } = {}): PanelHinge[] {
  const out: PanelHinge[] = [];
  if (o.door) for (const s of [1, -1] as const) { const Q = pointsOf(M, [o.door[0]!], s); if (Q.length < 3) continue; const x0 = Math.min(...Q.map(p => p[0])), front = Q.filter(p => p[0] < x0 + 40);
    const y = front.reduce((a, p) => a + p[1], 0) / front.length, z0 = Math.min(...Q.map(p => p[2])), z1 = Math.max(...front.map(p => p[2]));
    out.push({ id: s > 0 ? 'doorL' : 'doorR', kind: 'door', parts: [...o.door, ...(o.card?.(s) ?? [])], side: s, axis: [[x0 + 10, y, z0 + 60], [x0 + 10, y, z1]], open: s * PANEL_TRAVEL.door }); }
  for (const [kind, parts] of [['bonnet', o.bonnet], ['boot', o.boot]] as const) { if (!parts) continue; const Q = pointsOf(M, parts, 0); if (Q.length < 3) continue;
    const xs = Q.map(p => p[0]), xa = Math.max(...xs), xb = Math.min(...xs), mid = (xa + xb) / 2, rearHinge = mid < M.length / 2;   // a lid hinges on its edge toward the cabin: a front lid on its rear edge, a rear one on its front edge
    const x = rearHinge ? xa : xb, edge = Q.filter(p => Math.abs(p[0] - x) < 40), z = Math.max(...edge.map(p => p[2])), w = Math.max(...Q.map(p => Math.abs(p[1])));
    const bay = o.bay?.[kind]; out.push({ id: kind, kind, parts, axis: [[x + (rearHinge ? -12 : 12), -w * 0.8, z - 6], [x + (rearHinge ? -12 : 12), w * 0.8, z - 6]], open: (rearHinge ? 1 : -1) * PANEL_TRAVEL[kind], ...(bay ? { bay } : {}) }); }
  return out; }
