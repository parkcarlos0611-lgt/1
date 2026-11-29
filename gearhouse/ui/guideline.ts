// The player's driving guideline (docs/systems/133 §5): the racing line and speed profile worked out for the player's
// own car (the AI's: race/ai/pilot.ts lineFor, race/ai/profile.ts), drawn on the road ahead as a band coloured by what
// the player's speed now asks for there (green on the power, yellow a lift, red the brakes, deeper the harder), and a
// board at each braking zone's start with that corner's least speed, moved earlier when the player comes in faster
// than the plan. Pure: the drive asks for the data (worked out once a track, car and setup, in an idle moment), keeps a
// GuideState, and hands the renderer the vertices this builds (render/live/guideline.ts, GUIDE_FLOATS a vertex).
import type { Track } from '../race/track';
import type { Vehicle } from '../race/vehicle';
import type { Skill } from '../race/race';
import { lineFor } from '../race/ai/pilot';
import { speedProfile, type CarLimits, type SpeedProfile } from '../race/ai/profile';
import type { RacingLine } from '../race/ai/line';

/** the setting (설정 > 주행 보조 "주행 가이드라인"): by the difficulty (default), off, the brake boards only, the whole line */
export type GuideSetting = 'auto' | 'off' | 'markers' | 'full';
export const GUIDE_SETTINGS: readonly GuideSetting[] = ['auto', 'off', 'markers', 'full'];
/** what is drawn: nothing, the boards, the line near the corners and the boards, the line all round and the boards */
export type GuideMode = 'off' | 'markers' | 'corners' | 'full';
/** the setting made into what is drawn: 'auto' by the difficulty (easy the whole line, normal near the corners, hard the boards) */
export function guideMode(set: GuideSetting, skill: Skill): GuideMode {
  if (set === 'off' || set === 'markers' || set === 'full') return set;
  return skill === 'easy' ? 'full' : skill === 'normal' ? 'corners' : 'markers'; }

/** the tuning */
export const GUIDE = {
  /** the share of grip and of the brakes the plan uses, the grip left in a bend for braking (a safe, quick plan) */ grip: 0.92, brake: 0.9, trail: 0.35,
  /** m/s²: what a lift alone takes off (engine braking and drag); a braking zone starts where the plan's ax falls below −this */ lift: 3,
  /** s of travel shown ahead, and its bounds (m) */ ahead: 4, minM: 60, maxM: 400,
  /** the band's half width (m), its height over the road (m) */ halfW: 0.35, lift0: 0.03,
  /** 'corners': the line shown from this far before a zone (m) to this far past its least speed */ before: 100, after: 40,
  /** a corner fades once taken this many times in a row within [lo, hi] of its least speed; each further one takes `step` off, down to `floor` */
  hits: 3, lo: 0.95, hi: 1.08, step: 0.25, floor: 0.15,
  /** a mistake: through the corner under this share of its least speed, or over this (overcooked), or this far off the line (m) */ slow: 0.8, fast: 1.15, wide: 3,
} as const;

const clamp01 = (x: number) => x < 0 ? 0 : x > 1 ? 1 : x;
/** the slowing (m/s², + slowing) the speed vNow asks for to be at vPlan d metres on */
export function needed(vNow: number, vPlan: number, d: number): number { return (vNow * vNow - vPlan * vPlan) / (2 * Math.max(5, d)); }
export type Act = 'go' | 'lift' | 'brake';
/** what a point asks for, from the slowing needed (needed) and the car's brakes (m/s²): its kind and how hard (0..1; red's depth) */
export function act(a: number, brakeA: number): { act: Act; k: number } {
  if (a <= 0) return { act: 'go', k: 0 };
  if (a < GUIDE.lift) return { act: 'lift', k: a / GUIDE.lift };
  return { act: 'brake', k: clamp01((a - GUIDE.lift) / Math.max(1, brakeA - GUIDE.lift)) }; }
/** the colour of a point (linear 0..1 rgb): green, yellow, red from light to deep */
export function actColour(a: number, brakeA: number): [number, number, number] { const q = act(a, brakeA);
  if (q.act === 'go') return [0.15, 0.85, 0.3];
  if (q.act === 'lift') return [1, 0.85, 0.1];
  return [1 - 0.35 * q.k, 0.32 * (1 - q.k), 0.12 * (1 - q.k)]; }

/** a braking zone: where it starts (station), its least speed (m/s) and where (station), the plan's average slowing in it (m/s²) */
export interface BrakeZone { i0: number; iMin: number; vMin: number; aPlan: number }
/** the braking zones of a profile: a zone starts where ax falls below −GUIDE.lift and ends at the least speed after it */
export function brakeZones(P: SpeedProfile, ds: number): BrakeZone[] { const n = P.v.length, out: BrakeZone[] = [];
  for (let i = 0; i < n; i++) { const a = P.ax[i]!, b = P.ax[(i - 1 + n) % n]!; if (!(a < -GUIDE.lift && b >= -GUIDE.lift)) continue;
    let j = i; for (let q = 0; q < n; q++) { const k = (i + q) % n, nx = (k + 1) % n; j = k; if (P.v[nx]! > P.v[k]! + 1e-4) break; }
    const len = (((j - i) % n + n) % n) * ds, v0 = P.v[i]!, vm = P.v[j]!; out.push({ i0: i, iMin: j, vMin: vm, aPlan: len > 0 ? Math.max(GUIDE.lift, (v0 * v0 - vm * vm) / (2 * len)) : GUIDE.lift * 2 }); }
  return out; }

/** what the guideline holds for a track and car */
export interface GuideData { L: RacingLine; C: CarLimits; P: SpeedProfile; zones: BrakeZone[]; /** per station: the corner it belongs to for the fading (−1 none), its weight in the 'corners' mode (0..1) */ corner: Int16Array; near: Float32Array }
/** the data from a line and car (pure; the zones, the corners' stretches) */
export function guideData(L: RacingLine, C: CarLimits): GuideData { const P = speedProfile(L, C, GUIDE.grip, GUIDE.brake, undefined, GUIDE.trail), zones = brakeZones(P, L.ds), n = L.n;
  const corner = new Int16Array(n).fill(-1), near = new Float32Array(n), b = Math.round(GUIDE.before / L.ds), a = Math.round(GUIDE.after / L.ds), ramp = Math.round(20 / L.ds);
  zones.forEach((z, c) => { const span = ((z.iMin - z.i0) % n + n) % n;
    for (let q = -b; q <= span + a; q++) { const i = ((z.i0 + q) % n + n) % n, e = Math.min(q + b, span + a - q); near[i] = Math.max(near[i]!, clamp01(e / ramp)); if (q >= -b / 2) corner[i] = c; } });
  return { L, C, P, zones, corner, near }; }

/** the cache: by the line lineFor hands out (itself cached by the track, the car's figures and its tyres), so a car
 *  with other parts, tyres or setup gets its own */
const CACHE = new WeakMap<RacingLine, GuideData>();
/** the guideline for the player's car on T (works the line out if no one has: half a second or so; call it when idle) */
export function guideFor(T: Track, car: Vehicle): GuideData { const { L, C } = lineFor(T, car); let g = CACHE.get(L); if (!g) { g = guideData(L, C); CACHE.set(L, g); } return g; }

/** the player's own record a corner at a time: how many in a row taken to plan, and the band's strength there (1 full) */
export class GuideState { hits: number[] = []; fade: number[] = []; private last = -1; private best = Infinity; private wide = 0; private zone = -1;
  /** the strength of corner c's band */
  alpha(c: number): number { return c < 0 ? 1 : this.fade[c] ?? 1; }
  /** one frame: the car at station i (from its track distance), its speed, how far off the line; judged as it leaves a corner's least-speed point */
  step(G: GuideData, i: number, v: number, offLine: number): void { const c = G.corner[i]!;
    if (c >= 0 && c === this.zone) { const z = G.zones[c]!, n = G.L.n, past = ((i - z.iMin) % n + n) % n;
      if (past < n / 2) { this.best = Math.min(this.best, v); this.wide = Math.max(this.wide, Math.abs(offLine)); }   /* about the least-speed point */
      if (past > 4 && past < n / 2 && this.last !== c) { this.judge(c, this.best / z.vMin, this.wide); this.last = c; } }
    if (c !== this.zone) { this.zone = c; this.best = Infinity; this.wide = 0; if (c >= 0) this.last = -1; } }
  /** a pass through corner c at `ratio` of its least speed, `wide` m off the line at most */
  judge(c: number, ratio: number, wide: number): void { const h = this.hits[c] ?? 0;
    if (ratio < GUIDE.slow || ratio > GUIDE.fast || wide > GUIDE.wide) { this.hits[c] = 0; this.fade[c] = 1; return; }   // a mistake: the band back in full
    if (ratio >= GUIDE.lo && ratio <= GUIDE.hi) { this.hits[c] = h + 1; if (h + 1 >= GUIDE.hits) this.fade[c] = Math.max(GUIDE.floor, 1 - GUIDE.step * (h + 2 - GUIDE.hits)); } }
  reset(): void { this.hits = []; this.fade = []; this.last = -1; this.zone = -1; } }

/** floats a vertex has: place (3), colour premultiplied (4) */
export const GUIDE_FLOATS = 7;
const push = (o: number[], x: number, y: number, z: number, r: number, g: number, b: number, a: number) => { o.push(x, y, z, r * a, g * a, b * a, a); };
const quad = (o: number[], p: number[][], c: [number, number, number, number]) => { for (const k of [0, 1, 2, 0, 2, 3]) { const q = p[k]!; push(o, q[0]!, q[1]!, q[2]!, c[0], c[1], c[2], c[3]); } };

/** the seven segments of a digit (a..g) as [x0, y0, x1, y1] in a 1 × 2 cell, y up */
const SEG: number[][] = [[0, 2, 1, 2], [1, 2, 1, 1], [1, 1, 1, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 2, 0, 1], [0, 1, 1, 1]];
const DIGIT = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'];

/** where a marker board stands: the brake point's track distance for the speed v (m/s) from track distance s: the plan's,
 *  or earlier when v is over the plan's speed there (the brakes from v down to the corner's least speed at the plan's slowing) */
export function markerS(G: GuideData, z: BrakeZone, v: number, len: number): number {
  const ds = G.L.ds, sMin = z.iMin * ds, s0 = z.i0 * ds, plan = ((sMin - s0) % len + len) % len;
  const dB = v > G.P.v[z.i0]! ? Math.max(plan, (v * v - z.vMin * z.vMin) / (2 * z.aPlan)) : plan;
  return sMin - dB; }

/** the vertices for this frame into `out` (how many added): the band from just ahead of the car at track distance s
 *  (speed v) about v × GUIDE.ahead metres on, fading with distance, and the boards of the zones ahead */
export function guideVerts(G: GuideData, T: Track, s: number, v: number, mode: GuideMode, state: GuideState, out: number[]): number {
  if (mode === 'off') return 0; const start = out.length, L = G.L, n = L.n, ds = L.ds, len = n * ds, range = Math.max(GUIDE.minM, Math.min(GUIDE.maxM, v * GUIDE.ahead));
  const brakeA = G.C.brakeA * GUIDE.brake, wrap = (x: number) => ((x % len) + len) % len, s0 = wrap(s);
  if (mode === 'full' || mode === 'corners') {
    const at = (d: number) => { const ss = s0 + d, t = wrap(ss) / ds, i = Math.floor(t) % n, f = t - Math.floor(t), j = (i + 1) % n, lerp = (A: Float32Array) => A[i]! * (1 - f) + A[j]! * f;
      const off = lerp(L.off), x = lerp(L.cx) + lerp(L.nx) * off, y = lerp(L.cy) + lerp(L.ny) * off, nx = lerp(L.nx), ny = lerp(L.ny), vp = lerp(G.P.v);
      const c = actColour(needed(v, vp, d), brakeA), w = (mode === 'corners' ? lerp(G.near) : 1) * state.alpha(G.corner[f < 0.5 ? i : j]!);
      const a = 0.75 * w * clamp01((d - 2) / 4) * (1 - d / range), h = GUIDE.halfW;
      return { l: [x + nx * h, y + ny * h, T.height(ss, off + h) + GUIDE.lift0], r: [x - nx * h, y - ny * h, T.height(ss, off - h) + GUIDE.lift0], c, a }; };
    let p = at(2); for (let d = 2 + ds; d <= range; d += ds) { const q = at(d);
      if (p.a > 0.004 || q.a > 0.004) { const P4 = [p.r, p.l, q.l, q.r]; for (const k of [0, 1, 2, 0, 2, 3]) { const pt = P4[k]!, src = k < 2 ? p : q; push(out, pt[0]!, pt[1]!, pt[2]!, src.c[0], src.c[1], src.c[2], src.a); } }
      p = q; } }
  // the boards: a chevron across the line on the road, and a board at the road's side with the least speed (km/h)
  for (const z of G.zones) { const sm = markerS(G, z, v, len), d = wrap(sm - s0); if (d < 4 || d > Math.max(range, 160) + 60) continue;
    const a = clamp01((Math.max(range, 160) + 60 - d) / 60), off = L.off[z.i0]!, p = T.at(sm), nx = -Math.sin(p.h), ny = Math.cos(p.h), tx = Math.cos(p.h), ty = Math.sin(p.h);
    const on = (o: number, f: number, up: number) => [p.x + nx * o + tx * f, p.y + ny * o + ty * f, T.height(sm, o) + up];
    // the chevron (a V pointing along the way) in red and white
    for (const side of [-1, 1]) for (let k = 0; k < 2; k++) { const o0 = off + side * k * 0.6, o1 = off + side * (k + 1) * 0.6, f0 = -k * 0.5, f1 = -(k + 1) * 0.5, col: [number, number, number, number] = k % 2 ? [1, 1, 1, 0.85 * a] : [0.9, 0.08, 0.06, 0.9 * a];
      quad(out, [on(o0, f0, 0.035), on(o1, f1, 0.035), on(o1, f1 - 0.45, 0.035), on(o0, f0 - 0.45, 0.035)], col); }
    // the board: on the side the line is on, just off the road, facing the way the cars come
    const side = off >= 0 ? 1 : -1, ob = side * (T.spec.width / 2 + 1.1), bw = 0.9, bz = T.height(sm, side * T.spec.width / 2) + 0.35, H = 1.1;
    const B = (o: number, z: number, f = 0) => [p.x + nx * o - tx * f, p.y + ny * o - ty * f, bz + z];
    for (const po of [ob - bw * 0.7, ob + bw * 0.7]) quad(out, [B(po - 0.04, -0.4), B(po - 0.04, 0, 0.005), B(po + 0.04, 0, 0.005), B(po + 0.04, -0.4)], [0.3, 0.3, 0.32, a]);   // its posts
    quad(out, [B(ob - bw, 0), B(ob - bw, H), B(ob + bw, H), B(ob + bw, 0)], [0.07, 0.07, 0.09, 0.92 * a]);
    quad(out, [B(ob - bw, H - 0.16, 0.01), B(ob - bw, H, 0.01), B(ob + bw, H, 0.01), B(ob + bw, H - 0.16, 0.01)], [0.92, 0.1, 0.07, a]);
    const txt = String(Math.round(z.vMin * 3.6)), cw = 0.36, ch = 0.36, gap = 0.14, sw = 0.065, total = txt.length * cw + (txt.length - 1) * gap;
    // left to right as seen from the coming car: along +normal is to its left, so the digits run toward −normal
    [...txt].forEach((dch, q) => { const segs = DIGIT[+dch]!, o0 = ob + total / 2 - q * (cw + gap);
      for (const sg of segs) { const [x0, y0, x1, y1] = SEG['abcdefg'.indexOf(sg)]!; const ox0 = o0 - Math.min(x0!, x1!) * cw + sw, ox1 = o0 - Math.max(x0!, x1!) * cw - sw, z0 = 0.12 + Math.min(y0!, y1!) * ch - sw, z1 = 0.12 + Math.max(y0!, y1!) * ch + sw;
        quad(out, [B(ox0, z0, 0.02), B(ox0, z1, 0.02), B(ox1, z1, 0.02), B(ox1, z0, 0.02)], [1, 1, 1, a]); } }); }
  return (out.length - start) / GUIDE_FLOATS; }
