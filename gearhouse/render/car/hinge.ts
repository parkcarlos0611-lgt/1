// Opening panels (docs/systems/127 §6): the doors, the bonnet, the boot lid and a hatch each turn about a hinge line
// between two angle limits. A model body says which of its mesh's parts make each panel and where its hinge line is
// (PanelHinge); the renderer turns those triangles on a bone of their own (render/live/gpu.ts, renderer.ts), the panel's
// edge is closed with a shut face and the hinge carries a small generic bracket (finishPanels), and the builder and the
// garage open and close them (PanelState, stepPanels). A body that gives no hinges simply has nothing to open.
//
// What a shape agent exports with a car's door, bonnet and boot meshes (the interface; keep it stable):
//   - each panel as its own parts in the mesh (Mesh.names), e.g. 'doorL', 'doorGlassL', 'doorCardL' for a left door;
//     a part shared by both sides (one 'door' part) is split by `side`
//   - the hinge line as two points on it (mm, the mesh's axes: x back from the nose, y to the left, z up), `a` to `b`
//   - the angle at full open (degrees, turning about a -> b by the right-hand rule; the sign says which way it swings)
//   - optionally the shut faces it brings itself (`shut`: parts of the panel's own edge), else finishPanels makes them
import type { Mesh, V } from './mesh';

/** what a panel is (it sets the default limits, the bracket's look and the builder's button) */
export type PanelKind = 'door' | 'bonnet' | 'boot' | 'hatch';
/** one opening panel of a car */
export interface PanelHinge {
  /** its id, unique on the car: 'doorL', 'doorR', 'bonnet', 'boot', 'hatch' */ id: string;
  kind: PanelKind;
  /** the mesh parts (Mesh.names) that turn with it: the skin, its glass, its card, its handle */ parts: readonly string[];
  /** only the triangles on this side of the car (y > 0: 1, the left; y < 0: -1): for a part both doors share */ side?: 1 | -1;
  /** the hinge line, two points on it (mm, the mesh's axes) */ axis: readonly [V, V];
  /** the angle at full open (degrees about a -> b, right-hand rule) and when shut (default 0) */ open: number; shut?: number;
  /** the parts of the panel's own edge the model brings (its shut faces); none: finishPanels closes the edge itself */ shutParts?: readonly string[];
  /** the opening's floor behind a lid (mm below the panel), drawn dark so no void shows through it (default none: an engine bay has its engine) */ bay?: number }
/** the panels as the renderer poses them: each panel's bone (1 up: bone 0 is the body), how many bones */
export interface HingeRig { hinges: (PanelHinge & { bone: number })[]; bones: number }
/** each panel's opening now, 0 shut .. 1 full open, in HingeRig.hinges' order; and where each is going */
export interface PanelState { v: Float32Array; target: Float32Array }

/** the usual travel of a panel kind (degrees; the sign is the hinge's own, set by its axis's direction) */
export const PANEL_TRAVEL: Record<PanelKind, number> = { door: 65, bonnet: 55, boot: 60, hatch: 75 };
/** the seconds a panel takes from shut to open (a door swung by hand, a lid on its struts) */
export const PANEL_TIME: Record<PanelKind, number> = { door: 0.9, bonnet: 1.3, boot: 1.2, hatch: 1.4 };

export const panelState = (rig: HingeRig): PanelState => ({ v: new Float32Array(rig.hinges.length), target: new Float32Array(rig.hinges.length) });
/** one step of the panels (dt seconds): each eases toward its target over its kind's time, slowing into its stops */
export function stepPanels(st: PanelState, rig: HingeRig, dt: number): Float32Array {
  rig.hinges.forEach((h, k) => { const d = st.target[k]! - st.v[k]!; if (!d) return; const rate = Math.max(0, dt) / PANEL_TIME[h.kind] * (0.35 + 1.3 * Math.sin(Math.PI * Math.min(1, Math.max(0, st.v[k]!)) * 0.5 + 0.6));
    st.v[k] = Math.abs(d) <= rate ? st.target[k]! : st.v[k]! + Math.sign(d) * rate; });
  return st.v; }
/** open or close a panel (by id, or every panel of a kind; `to` 0..1, default: the other way from where it is going) */
export function togglePanel(st: PanelState, rig: HingeRig, which: string, to?: number): void {
  rig.hinges.forEach((h, k) => { if (h.id !== which && h.kind !== which) return; st.target[k] = to ?? (st.target[k]! > 0.5 ? 0 : 1); }); }

/** the bones for the panels' openings (three rows a bone, as the renderer's shaders take them; bone 0 the body) */
export function poseHinges(rig: HingeRig, v?: ArrayLike<number> | null, out = new Float32Array(Math.max(rig.bones, 1) * 12)): Float32Array {
  for (let b = 0; b < Math.max(rig.bones, 1); b++) out.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0], b * 12);
  rig.hinges.forEach((h, k) => { const t = Math.max(0, Math.min(1, v?.[k] ?? 0)), deg = (h.shut ?? 0) + (h.open - (h.shut ?? 0)) * t; if (!deg) return;
    const [a, b] = h.axis, d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(d[0]!, d[1]!, d[2]!) || 1, x = d[0]! / l, y = d[1]! / l, z = d[2]! / l, r = deg * Math.PI / 180, c = Math.cos(r), s = Math.sin(r), C = 1 - c;
    const R = [[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]];
    for (let i = 0; i < 3; i++) out.set([R[i]![0]!, R[i]![1]!, R[i]![2]!, a[i]! - (R[i]![0]! * a[0] + R[i]![1]! * a[1] + R[i]![2]! * a[2])], h.bone * 12 + i * 4); });
  return out; }

/** which panel's bone a triangle of the mesh turns on (0: none) */
export function panelBones(M: Mesh, hinges: readonly PanelHinge[]): Uint8Array {
  const out = new Uint8Array(M.n), byName = new Map<string, number[]>(); hinges.forEach((h, k) => { for (const p of h.parts) (byName.get(p) ?? byName.set(p, []).get(p)!).push(k); });
  for (let t = 0; t < M.n; t++) { const ks = byName.get(M.names?.[M.part[t]!] ?? ''); if (!ks) continue; const y = (M.pos[t * 9 + 1]! + M.pos[t * 9 + 4]! + M.pos[t * 9 + 7]!) / 3;
    for (const k of ks) { const s = hinges[k]!.side; if (!s || y * s > 0) { out[t] = k + 1; break; } } }
  return out; }
/** the rig of a list of panels (their bones in order) */
export const hingeRig = (hinges: readonly PanelHinge[]): HingeRig => ({ hinges: hinges.map((h, k) => ({ ...h, bone: k + 1 })), bones: hinges.length + 1 });
