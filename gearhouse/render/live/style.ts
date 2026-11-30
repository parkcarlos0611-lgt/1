// The drift-game style's numbers and pictures (docs/systems/109 §5, docs/systems/108 §2.4 and L1): the widths of its
// lines on the screen, each part's share of the outline, and the atlas its lamps, grilles, wheel faces and gauges are
// painted from. Pure: the renderer (render/live/renderer.ts, look 4) and the style check page (ui/stylecheck.ts) use
// these, and the tests check them.
import { lampSheet } from '../car/lampart';
import { KINDS } from '../car/mesh';
import { interiorSheet } from '../car/interior/atlas';
import type { GaugeCar } from '../car/interior/gauges';
import { crestLevels } from './crest';

/** the style's widths at a picture whose short side is 1080 pixels: the silhouette's outline and the drawn lines (doc 108 L1;
 *  thinned 2026-11-30 to the user's "too thick": character lines 1 px, panel gaps 0.8 px, docs/systems/132 §2; then the
 *  silhouette alone widened to 2.75 px, the drift game's measured outer line, docs/systems/141 finish gap §4 #3) */
export const STYLE = { outlinePx: 2.75, linePx: 1.0, /** door, bonnet and lid gaps: a step thinner than the character lines */ panelPx: 0.8, ref: 1080, /** a line's lift toward the eye (m), so it never fights the surface under it */ lift: 0.004 } as const;
/** a width given at 1080 pixels, in this picture's pixels: by the picture's short side (`W` given; else its height), so a
 *  phone held upright (tall, narrow, dense) draws the car with lines of the same share of its size as a monitor does;
 *  the pixel ratio no longer widens it (`dpr` kept for the callers); never under one pixel */
export function screenPx(px1080: number, H: number, _dpr = 1, W?: number): number { return Math.max(1, px1080 * (W ? Math.min(W, H) : H) / STYLE.ref); }
/** the ink's thinning with distance: a car small on the screen (its length `carPx` pixels against `refPx`, about half the
 *  short side) draws its lines thinner, down to 0.6 of their width, so a far car is not all outline */
export function farThin(carPx: number, refPx: number): number { return refPx > 0 && carPx > 0 ? Math.max(0.6, Math.min(1, Math.sqrt(carPx / refPx))) : 1; }
/** how much of the world (m) one pixel covers at distance `dist` (m) from the eye: a perspective camera of vertical
 *  field `fovDeg` over `H` pixels; or an orthographic one at `mm` millimetres a pixel (then `dist` does not matter) */
export function worldPerPx(view: { H: number; fovDeg?: number; mm?: number }, dist: number): number {
  return view.fovDeg ? 2 * dist * Math.tan(view.fovDeg * Math.PI / 360) / view.H : (view.mm ?? 1) / 1000; }
/** the hull's push (m) for a width of `px` pixels at that distance: the shader does the same in clip space, so the line
 *  stays `px` wide on the screen near or far */
export const hullPush = (px: number, view: { H: number; fovDeg?: number; mm?: number }, dist: number): number => px * worldPerPx(view, dist);
/** how far (m) a package car's hull is set back from the eye (docs/systems/139 §2-3a): the hull `px` pixels wide at
 *  `wpp` metres a pixel reaches that far across the surface beside an edge; on a panel turned up to about 68 degrees from
 *  the screen the body there lies no deeper than 2.5 times that, plus a few mm of gap and flange, so a closed door's,
 *  bonnet's or bumper's edge flush with the body is not inked as a silhouette; an opened panel, the sky or the ground
 *  behind lie far deeper and keep it */
export const hullSetBack = (px: number, wpp: number, deep = false): number => Math.max(0, deep ? px * wpp * 4 + 0.05 : px * wpp * 2.5 + 0.008);
/* deep (the look trial, docs/systems/147 선 규칙): a seal, a lid's edge or a trim strip standing up to about 2 cm proud of
   the body behind it is a seam, not a silhouette; at the shallower set-back such a step lay on the threshold along its
   length and the hull's ink broke into dashes that came and went as the car turned */
/** the characters' kinds (docs/systems/149 §4-2) and their outline: half the cars' (the user's choice, 2026-11-30) */
export const CHAR_KINDS: ReadonlySet<number> = new Set([KINDS.indexOf('facet'), KINDS.indexOf('skin'), KINDS.indexOf('hair')]);
export const CHAR_OUTLINE = 0.5;
/** each part's share of the outline (docs/systems/109 §5.1): the body and the wheels whole, a glass's frame 0.7, the
 *  cabin's insides half; none for the badge and the lettering laid on the skin (doc 116: a black rim would swallow a
 *  badge a dozen pixels high) */
export function outlineShare(name: string, kind: number): number {
  if (/^(badge|badgeEdge|rearLettering)$/.test(name)) return 0;
  if (CHAR_KINDS.has(kind)) return CHAR_OUTLINE;
  if (kind === KINDS.indexOf('glass') || /frame|surround|seal|rubber|pillarTrim/i.test(name)) return 0.7;
  if (/seat|dash|steer(ing)?Wheel|driver|helmet|cage|cockpit|interior|cabin|gauge|pedal|shift|lever|tunnel|harness|console|doorCard/i.test(name)) return 0.5;
  return 1; }

// ---- the atlas (docs/systems/109 §5, shading): one picture for the painted detail. Each cell a square, its pictures
//      drawn to its edge; a corner's coordinates (u, v) run 0..1 over a cell and repeat in it (a grille's mesh tiles) ----
/* 'badge' is the Phorster crest (render/live/crest.ts, docs/systems/116), its far mip levels drawn flat by hand and set
   over the made ones (Atlas.mips); the last cell, 'interior', is the cabin's own sheet (render/car/interior/atlas.ts):
   the atlas's whole lower half, its regions found by the cabin's parts themselves */
/* 'lamps' is the lamps' pictures (render/car/lampart.ts, docs/decisions 2026-11-25): two cells wide in the second row
   (where the unused 'gauge' and 'vent' cells were), its far mip levels drawn in flat colours and set over the made ones */
export const ATLAS_CELLS = ['headLamp', 'tailLamp', 'grille', 'wheelFace', 'lamps', 'badge', 'interior'] as const;
/** each cell's place in the upper half: column, row, cells wide */
const CELL_AT: Record<Exclude<AtlasCell, 'interior'>, [number, number, number]> = { headLamp: [0, 0, 1], tailLamp: [1, 0, 1], grille: [2, 0, 1], wheelFace: [3, 0, 1], lamps: [0, 1, 2], badge: [2, 1, 1] };
export type AtlasCell = typeof ATLAS_CELLS[number];
/** the atlas: four cells a row, each `S / 4` square, and the cabin's sheet across the lower half; RGBA, alpha 0 where a cell shows the surface's own colour */
export interface Atlas { S: number; data: Uint8Array; /** each cell's place (u0, v0, du, dv) in 0..1, in ATLAS_CELLS' order */ rects: Float32Array;
  /** pictures set over a cell's region in the mip levels the renderer makes (level 1 and down), each RGBA */ mips?: AtlasMip[] }
export interface AtlasMip { level: number; x: number; y: number; w: number; h: number; data: Uint8Array }
const sm = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** a cell's picture at (u, v) in -1..1 (y up): [r, g, b, a] 0..1 */
function cellAt(c: Exclude<AtlasCell, 'interior' | 'badge' | 'lamps'>, u: number, v: number): [number, number, number, number] {
  const r = Math.hypot(u, v), a = Math.atan2(v, u), aa = 1.5 / 64;
  switch (c) {
    case 'headLamp': { if (r > 0.98) return [0, 0, 0, 0]; const bowl = 0.62 + 0.3 * (1 - r * r), ring = sm(0.8, 0.8 + aa, r) * (1 - sm(0.88, 0.88 + aa, r)), bulb = 1 - sm(0.16, 0.16 + aa, Math.hypot(u, v + 0.05));
      const flute = Math.abs(((u * 6 + 60) % 1) - 0.5) > 0.44 && v > -0.25 ? 0.82 : 1, k = bowl * flute * (1 - 0.35 * ring); const g = 1 - sm(0.12, 0.12 + aa, Math.hypot(u + 0.32, v - 0.36));
      const base: [number, number, number] = [0.78 * k, 0.83 * k, 0.9 * k]; return [Math.max(base[0], bulb * 0.95, g), Math.max(base[1], bulb * 0.93, g), Math.max(base[2], bulb * 0.86, g), 1]; }
    case 'tailLamp': { if (Math.abs(u) > 0.98 || Math.abs(v) > 0.98) return [0, 0, 0, 0]; const bar = Math.abs(((v * 3 + 30) % 1) - 0.5) > 0.42 ? 0.6 : 1, cell = Math.abs(((u * 4 + 40) % 1) - 0.5) > 0.46 ? 0.7 : 1, edge = 1 - 0.3 * sm(0.86, 0.9, Math.max(Math.abs(u), Math.abs(v)));
      const lens = v > 0.5 && Math.abs(u) < 0.45 ? [0.86, 0.86, 0.84] : [0.68, 0.08, 0.07]; const k = bar * cell * edge; return [lens[0]! * k, lens[1]! * k, lens[2]! * k, 1]; }
    case 'grille': { const gx = Math.abs(((u + 1) * 4) % 1 - 0.5), gy = Math.abs(((v + 1) * 4) % 1 - 0.5), wire = Math.max(sm(0.36, 0.42, gx), sm(0.36, 0.42, gy)); const k = 0.06 + 0.16 * wire; return [k, k, k * 1.05, 1]; }
    case 'wheelFace': { if (r > 0.98) return [0, 0, 0, 0]; const spoke = Math.abs(Math.sin(a * 2.5)) < 0.32 && r > 0.22 && r < 0.86 ? 0 : 1, lip = sm(0.86, 0.86 + aa, r), hub = 1 - sm(0.2, 0.2 + aa, r), nut = r > 0.1 && r < 0.16 && Math.abs(Math.sin(a * 2.5)) > 0.9 ? 1 : 0;
      const metal = 0.72 + 0.18 * (1 - r), dark = 0.08; const k = spoke === 0 ? dark : metal * (1 - 0.25 * lip) * (hub ? 0.85 : 1) * (nut ? 0.6 : 1); return [k, k, k * 1.03, 1]; }
  } }
/** the crest's cell at `n` texels square: its baked level of that size, or the largest one sampled to it (an atlas over 1024) */
function crestAt(n: number): Uint8Array { const L = crestLevels(), k = Math.log2(256 / n); if (Number.isInteger(k) && k >= 0 && k < L.length) return L[k]!;
  const src = L[0]!, out = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const o = (Math.min(255, Math.floor(y * 256 / n)) * 256 + Math.min(255, Math.floor(x * 256 / n))) * 4; out.set(src.subarray(o, o + 4), (y * n + x) * 4); }
  return out; }
/** the placeholder atlas: the cells drawn by rule (a real one, painted, replaces it later; the cells keep their places).
 *  `car`: whose dials the cabin's sheet shows (its red line, its top speed; none: the 959's) */
export function makeAtlas(S = 1024, car?: GaugeCar): Atlas {
  const data = new Uint8Array(S * S * 4), C = S / 4, rects = new Float32Array(ATLAS_CELLS.length * 4), mips: AtlasMip[] = [];
  ATLAS_CELLS.forEach((c, i) => { if (c === 'interior') { rects.set([0, 0.5, 1, 0.5], i * 4); data.set(interiorSheet(S, car), S * (S / 2) * 4); return; }
    const [col, row, wide] = CELL_AT[c], cx = col * C, cy = row * C; rects.set([cx / S, cy / S, wide * C / S, C / S], i * 4);
    if (c === 'lamps') { const W = wide * C, own = lampSheet(W); for (let y = 0; y < C; y++) data.set(own.subarray(y * W * 4, (y + 1) * W * 4), ((cy + y) * S + cx) * 4);
      for (let lv = 2; C >> lv >= 1; lv++) mips.push({ level: lv, x: cx >> lv, y: cy >> lv, w: W >> lv, h: C >> lv, data: lampSheet(W >> lv, true, 3) });   // from a quarter size down: the flat drawings
      return; }
    if (c === 'badge') { const own = crestAt(C); for (let y = 0; y < C; y++) data.set(own.subarray(y * C * 4, (y + 1) * C * 4), ((cy + y) * S + cx) * 4);
      for (let lv = 1; C >> lv >= 1; lv++) { const n = C >> lv; mips.push({ level: lv, x: cx >> lv, y: cy >> lv, w: n, h: n, data: crestAt(n) }); }   // each smaller level over the one the renderer makes
      return; }
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) { const p = cellAt(c, (x + 0.5) / C * 2 - 1, (y + 0.5) / C * 2 - 1), o = ((cy + y) * S + cx + x) * 4; for (let k = 0; k < 4; k++) data[o + k] = Math.round(Math.max(0, Math.min(1, p[k]!)) * 255); } });
  return { S, data, rects, mips }; }
/** atlas coordinates for a mesh's grilles where it brings none (three numbers a corner, as Mesh.uv): each grille face
 *  laid flat along its own normal, the grille cell repeating every `pitch` mm */
export function autoAtlasUV(pos: ArrayLike<number>, kinds: ArrayLike<number>, nt: number, pitch = 90): Float32Array | null {
  const G = KINDS.indexOf('grille'), cell = ATLAS_CELLS.indexOf('grille') + 1, out = new Float32Array(nt * 9); let any = false;
  for (let t = 0; t < nt; t++) { if (kinds[t] !== G) continue; any = true; const q = t * 9, ax = pos[q + 3]! - pos[q]!, ay = pos[q + 4]! - pos[q + 1]!, az = pos[q + 5]! - pos[q + 2]!, bx = pos[q + 6]! - pos[q]!, by = pos[q + 7]! - pos[q + 1]!, bz = pos[q + 8]! - pos[q + 2]!;
    const n = [Math.abs(ay * bz - az * by), Math.abs(az * bx - ax * bz), Math.abs(ax * by - ay * bx)], m = n[0]! >= n[1]! && n[0]! >= n[2]! ? 0 : n[1]! >= n[2]! ? 1 : 2, [i, j] = m === 0 ? [1, 2] : m === 1 ? [0, 2] : [0, 1];
    for (let k = 0; k < 3; k++) out.set([pos[q + k * 3 + i!]! / pitch, pos[q + k * 3 + j!]! / pitch, cell], q + k * 3); }
  return any ? out : null; }

/** the player's line weight (settings, "선 굵기": 얇게 / 보통 / 굵게): one scale on the outline, the character lines and the
 *  panel lines together (a panel line keeps its share of the character line's width), 0.6 .. 1.6 */
export const lineWeight = { k: 1 };
export function setLineWeight(k: number): number { lineWeight.k = Math.max(0.6, Math.min(1.6, Number.isFinite(k) ? k : 1)); return lineWeight.k; }

/** the instruments' night glow (settings, "계기판 야간 조명"; docs/systems/127 §5): on, the dials and dash lights glow as the day goes */
export const dashGlow = { on: true };
export function setDashGlow(on: boolean): boolean { dashGlow.on = on !== false; return dashGlow.on; }
/** the drift look's body shading: 'band' the flat three-tone ramp (the default, docs/systems/141 finish gap), 'soft' the
 *  gradient finish (docs/systems/130, 132 §1), 'toon' the two bands */
export type BodyShade = 'band' | 'soft' | 'toon';
export const bodyShade: { mode: BodyShade } = { mode: 'band' };
export function setBodyShade(m: unknown): BodyShade { bodyShade.mode = m === 'toon' || m === 'soft' ? m : 'band'; return bodyShade.mode; }
/** the picture's edge smoothing (settings, "가장자리 부드럽게"): one FXAA pass over the finished picture */
export const postAA = { on: true };
export function setPostAA(on: boolean): boolean { postAA.on = on !== false; return postAA.on; }
/** 안쪽선 스타일 (docs/systems/132 §2): the body's panel lines (door, bonnet, boot, bumper, panel) as tone only, no ink
 *  ('tone', the default: the groove's shading and a gap a little darker than the paint) or with the old ink core ('ink') */
export const innerLines: { mode: 'tone' | 'ink' } = { mode: 'tone' };
export function setInnerLines(m: unknown): 'tone' | 'ink' { innerLines.mode = m === 'ink' ? 'ink' : 'tone'; return innerLines.mode; }
