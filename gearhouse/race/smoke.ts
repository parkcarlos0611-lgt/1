// Tyre smoke in the FR Legends way (docs/systems/143 §4): each puff a camera-facing opaque card, a few overlapping
// circles cut hard at a wobbled edge (the renderer's SMOKE_FS), two flat tones, no outline. The simulation is small and
// fixed: a puff grows fast then slowly toward its full size, rises a little and then hangs low over the road, drifts
// with a light wind and a share of its car's speed, and after 70 % of its life shrinks and is eaten away at its edge (it
// never fades); in its last second it sheds two or three small bits that float up and vanish. The cars bore through it:
// a puff whose middle the back of a car's body passes through is shoved out sideways or over the roof and shrunk, so a
// gap opens behind the car while what is ahead of it stays and hides it. All puffs live in a fixed buffer (no garbage),
// the oldest recycled when it is full. Dust, steam and the exhaust's smoke use the same puffs with their own sizes and
// palettes. World axes, metres, seconds.
export type SmokeKind = 'tyre' | 'dust' | 'steam' | 'exhaust' | 'flame';
/** 연기 품질: 끔, 낮게, 보통 */
export type SmokeSetting = 'off' | 'low' | 'normal';
export const SMOKE_SETTINGS: readonly [SmokeSetting, string][] = [['off', '끔'], ['low', '낮게'], ['normal', '보통']];
/** a saved setting read back: the old ones (덩어리 'parcels', 부피 보통 'mid', 부피 높음 'high') and anything unknown are 보통 */
export function smokeSetting(v: unknown): SmokeSetting { return v === 'off' || v === 'low' || v === 'normal' ? v : 'normal'; }
/** how many puffs a setting keeps on a device (a phone: a coarse pointer), and whether each pixel takes its sphere's
 *  depth (the desktop's 보통 only: it turns the early depth test off) */
export function smokeCap(s: SmokeSetting, phone: boolean): { max: number; sphere: boolean } {
  if (s === 'off') return { max: 0, sphere: false }; const max = phone ? 180 : 400; return s === 'low' ? { max: Math.round(max * 0.6), sphere: false } : { max, sphere: !phone }; }

/** each kind's two tones (lit, shade) as 0..1 RGB: swap a kind's pair for coloured smoke */
export type Palette = Record<SmokeKind, [[number, number, number], [number, number, number]]>;
const hex = (h: string): [number, number, number] => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
export const SMOKE_PALETTE: Palette = { tyre: [hex('#F8F8F8'), hex('#E6E6EA')], dust: [hex('#C9B48E'), hex('#A8946E')], steam: [hex('#FAFAFA'), hex('#E4E6EA')], exhaust: [hex('#B4B4B8'), hex('#96969C')], flame: [hex('#FFE066'), hex('#FF8C2E')] };
export const KIND_CODE: Record<SmokeKind, number> = { tyre: 0, dust: 1, steam: 2, exhaust: 3, flame: 4 };
/** the kinds in their codes' order (the renderer's palette) */ export const SMOKE_KINDS: readonly SmokeKind[] = ['tyre', 'dust', 'steam', 'exhaust', 'flame'];

/** the puffs' sizes and lives by kind: r0 its start (by the amount, low..high), rMax its full size (low..high, times the
 *  size setting), life (s, low..high) */
const KIND: Record<SmokeKind, { r0: [number, number]; rMax: [number, number]; life: [number, number] }> = {
  tyre: { r0: [0.22, 0.3], rMax: [1.0, 1.3], life: [6, 8] },
  dust: { r0: [0.25, 0.35], rMax: [0.9, 1.3], life: [4, 5.5] },
  steam: { r0: [0.12, 0.18], rMax: [0.45, 0.65], life: [2, 3] },
  exhaust: { r0: [0.08, 0.12], rMax: [0.35, 0.55], life: [1.6, 2.4] },
  flame: { r0: [0.1, 0.16], rMax: [0.1, 0.16], life: [0.05, 0.07] } };
/** a puff's growth: r0 at once, then toward rMax, three quarters of the way in a second, nearly all in two */
export const GROW_T = 0.7;
export function puffRadius(t: number, r0: number, rMax: number): number { return r0 + (rMax - r0) * (1 - Math.exp(-Math.max(0, t) / GROW_T)); }
/** puffs a second from a wheel sliding by `a` (0..1): none under 0.12, then 14·a^1.5; half for a car far from the camera */
export function spawnRate(a: number, far = false): number { if (a < 0.12) return 0; return 14 * Math.pow(Math.min(1, a), 1.5) * (far ? 0.5 : 1); }
/** how far a puff is into its end (0 hanging .. 1 gone): it hangs for 70 % of its life, then is eaten away */
export function decayOf(age: number, life: number): number { return Math.min(1, Math.max(0, (age / life - 0.7) / 0.3)); }
/** a tyre puff's rise (m/s): 0.3 at first, down to 0.05 over 1.5 s (it stays low over the road) */
export function riseOf(age: number): number { return 0.05 + 0.25 * Math.max(0, 1 - age / 1.5); }
/** the bits' life (s) and their size (m) */
const BIT_LIFE = 0.6, BIT_R: [number, number] = [0.06, 0.15];
/** how near the camera a puff is cut back (m past its radius), and the veil's strength and spring (s) */
export const CAM_CUT = 0.6, VEIL_MAX = 0.35, VEIL_T = 0.3;
/** the instance's floats: centre (3), drawn radius, decay, kind code (+8 a bit), seed, the centre's height over its ground in radii */
export const PUFF_FLOATS = 8;

export interface Puff { live: boolean; x: number; y: number; z: number; vx: number; vy: number; vz: number; r: number; r0: number; rMax: number; k: number; age: number; life: number; kind: SmokeKind; seed: number; floor: number; bit: boolean; own: boolean; shed: number }
/** a car as the smoke sees it: where (its ground), heading, velocity (world), size (m) */
export interface SmokeCar { x: number; y: number; z: number; yaw: number; vx: number; vy: number; len: number; width: number; height: number }
const blank = (): Puff => ({ live: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, r: 0, r0: 0, rMax: 0, k: 1, age: 0, life: 1, kind: 'tyre', seed: 0, floor: 0, bit: false, own: false, shed: 0 });

export class Smoke {
  /** the fixed buffer of puffs (live or not) */ puffs: Puff[] = [];
  /** the air's own motion (m/s): a light wind */ wind: [number, number] = [0.37, 0.15]; time = 0; private n = 0;
  /** 연기 크기: the puffs' full size against the big one */ size = 1;
  /** each pixel at its sphere's depth (the desktop's 보통) */ sphere = false;
  /** the bits shed at a puff's end (off at 낮게) */ bits = true;
  /** the cars this step, boring through the puffs */ cars: readonly SmokeCar[] = [];
  /** the camera's eye (last packed): puffs near it cut back, the far cars' smoke halved */ eye: readonly [number, number, number] | null = null;
  /** the screen's white veil (0..VEIL_MAX): the camera inside other cars' smoke */ veil = 0;
  /** the drawing's instances and their count (pack) */ inst = new Float32Array(0); drawn = 0;
  constructor(max = 400) { this.cap = max; }
  get cap(): number { return this.puffs.length; }
  /** the buffer's size: the puffs kept as far as they fit */
  set cap(m: number) { if (m === this.puffs.length) return; const keep = this.puffs.filter(p => p.live).slice(-m); this.puffs = Array.from({ length: m }, (_, i) => keep[i] ?? blank()); this.inst = new Float32Array(m * PUFF_FLOATS); }
  /** how many are live */ get count(): number { let c = 0; for (const p of this.puffs) if (p.live) c++; return c; }
  /** a free slot, else a bit, else the oldest puff, recycled */
  private slot(): Puff | null { let best: Puff | null = null, worst = -1; for (const p of this.puffs) { if (!p.live) return p; const f = p.bit ? 1e9 : p.age; if (f > worst) { worst = f; best = p; } } return best; }
  /** puffs a second for a wheel at (x, y) sliding by `a` (the camera's distance from the last frame) */
  rate(a: number, x: number, y: number): number { const e = this.eye; return spawnRate(a, !!e && Math.hypot(x - e[0], y - e[1]) > 70); }
  /** a puff of `kind` at (x, y, z) over the ground at `floor`, moving at (vx, vy, vz); `amount` 0..1 sets its start and
   *  full size (a tyre's: the slip), `own` the player's (no veil from it), `big` a scale (a burnout's slow, fat smoke) */
  emit(kind: SmokeKind, x: number, y: number, z: number, vx: number, vy: number, vz: number, amount = 1, floor = 0, own = false, big = 1): void {
    const p = this.slot(); if (!p) return; const K = KIND[kind], a = Math.min(1, Math.max(0, amount)), j = Math.random(), sd = (this.n++ * 0.6180339) % 1;
    p.live = true; p.kind = kind; p.bit = false; p.own = own; p.seed = sd; p.age = 0; p.k = 1; p.floor = floor;
    p.r0 = (K.r0[0] + (K.r0[1] - K.r0[0]) * a) * big; p.rMax = Math.max(p.r0, (K.rMax[0] + (K.rMax[1] - K.rMax[0]) * (0.5 * a + 0.5 * j)) * this.size * big); p.r = p.r0;
    p.life = K.life[0] + (K.life[1] - K.life[0]) * Math.random(); p.shed = kind === 'tyre' || kind === 'dust' ? 2 + (Math.random() < 0.5 ? 1 : 0) : 0;
    p.x = x; p.y = y; p.z = Math.max(z, floor + p.r * 0.45); p.vx = vx; p.vy = vy; p.vz = vz; }
  /** a backfire's flame this frame at an exhaust tip (docs/systems/128): a short-lived puff in the flame's two tones */
  flame(x: number, y: number, z: number): void { this.emit('flame', x, y, z, 0, 0, 0, Math.random(), z - 0.3); }
  /** a small bit off puff `q`, floating up from its top side */
  private bit(q: Puff): void { const p = this.slot(); if (!p || p === q) return; const a = Math.random() * 6.283, u = 0.3 + 0.6 * Math.random(), R = q.r * 0.8;
    p.live = true; p.bit = true; p.kind = q.kind; p.own = q.own; p.seed = Math.random(); p.age = 0; p.life = BIT_LIFE; p.k = 1; p.floor = q.floor;
    p.r0 = p.rMax = p.r = BIT_R[0] + (BIT_R[1] - BIT_R[0]) * Math.random(); p.shed = 0;
    p.x = q.x + Math.cos(a) * Math.sqrt(1 - u * u) * R; p.y = q.y + Math.sin(a) * Math.sqrt(1 - u * u) * R; p.z = q.z + u * R; p.vx = q.vx + Math.cos(a) * 0.3; p.vy = q.vy + Math.sin(a) * 0.3; p.vz = 0.5 + 0.3 * Math.random(); }
  step(dt: number): void { if (dt <= 0) return; this.time += dt; const drag = 1 - Math.exp(-1.5 * dt), lift = 1 - Math.exp(-3 * dt);
    for (const p of this.puffs) { if (!p.live) continue; p.age += dt;
      if (p.age >= p.life) { p.live = false; continue; }
      if (p.bit) { p.vz *= Math.exp(-0.8 * dt); p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; const f = p.age / p.life; p.r = p.r0 * (1 - f * f * f); continue; }
      p.vx += (this.wind[0] - p.vx) * drag; p.vy += (this.wind[1] - p.vy) * drag;
      const up = p.kind === 'flame' ? 0 : p.kind === 'dust' ? (p.age < 0.5 ? 0.3 : -0.12) : p.kind === 'tyre' ? riseOf(p.age) : 0.25; p.vz += (up - p.vz) * lift;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      const d = decayOf(p.age, p.life); p.k += (1 - p.k) * (1 - Math.exp(-0.4 * dt));   /* a shove's squeeze slowly let go */
      p.r = puffRadius(p.age, p.r0, p.rMax) * p.k * (1 - 0.45 * d);
      if (p.z < p.floor + p.r * 0.45) { p.z = p.floor + p.r * 0.45; if (p.vz < 0) p.vz = 0; }
      if (p.age > 0.4) for (const c of this.cars) bore(p, c, dt);   // not a puff just made (a drifting car's own smoke starts at its wheels)
      if (p.shed > 0 && p.age > p.life - 1 && (Math.random() < dt * 3.5 || p.age > p.life - 0.2)) { p.shed--; if (this.bits) this.bit(p); } } }
  /** the drawing's instances (this.inst, this.drawn) for a camera at `eye` (null: an orthographic view): puffs whose
   *  middle is within their radius + CAM_CUT of the eye drawn back to keep CAM_CUT clear of it; the veil from how deep
   *  the eye is in other cars' smoke, sprung over VEIL_T */
  pack(eye: readonly [number, number, number] | null, dt = 0): { p: Float32Array; n: number; time: number; sphere: boolean } { this.eye = eye; let n = 0, deep = 0; const I = this.inst;
    for (const p of this.puffs) { if (!p.live) continue; let r = p.r;
      if (eye) { const d = Math.hypot(p.x - eye[0], p.y - eye[1], p.z - eye[2]); if (d < r + CAM_CUT) { if (!p.own && !p.bit) deep += Math.min(1, (r + CAM_CUT - d) / Math.max(0.3, r)); r = d - CAM_CUT; if (r < 0.05) continue; } }
      const o = n * PUFF_FLOATS; I[o] = p.x; I[o + 1] = p.y; I[o + 2] = p.z; I[o + 3] = r; I[o + 4] = p.bit ? 0 : decayOf(p.age, p.life); I[o + 5] = KIND_CODE[p.kind] + (p.bit ? 8 : 0); I[o + 6] = p.seed; I[o + 7] = Math.min(1, (p.z - p.floor) / Math.max(0.05, r)); n++; }
    const want = Math.min(1, deep * 0.6) * VEIL_MAX; this.veil += (want - this.veil) * (dt > 0 ? 1 - Math.exp(-dt / VEIL_T) : 1); if (this.veil < 1e-3) this.veil = 0;
    this.drawn = n; return { p: I, n, time: this.time, sphere: this.sphere }; }
  /** every puff gone */ clear(): void { for (const p of this.puffs) p.live = false; this.veil = 0; }
}
/** a puff whose middle is in the back part of a car's body (from a fifth ahead of its middle to its tail) shoved out of
 *  the nearer side or over the roof, given the car's speed outward and a little lift, and shrunk: the wake a car bores
 *  through a cloud (the front part left alone, so the smoke the car drives into covers it) */
export function bore(p: Puff, c: SmokeCar, dt: number): void { const sp = Math.hypot(c.vx, c.vy); if (sp < 2 || dt <= 0) return;
  const hx = c.len / 2, hy = c.width / 2, top = c.z + c.height, cs = Math.cos(c.yaw), sn = Math.sin(c.yaw), dx = p.x - c.x, dy = p.y - c.y;
  const lx = dx * cs + dy * sn, ly = -dx * sn + dy * cs; if (lx > hx * 0.2 || lx < -hx || Math.abs(ly) > hy || p.z > top || p.z < c.z - 0.3) return;
  const side = ly !== 0 ? Math.sign(ly) : p.seed < 0.5 ? -1 : 1, outY = hy - Math.abs(ly), outZ = top - p.z, push = hy + p.r * 0.3;
  if (outZ < outY * 0.6) { p.z = top + p.r * 0.3; p.vz = Math.max(p.vz, sp * 0.25); }   // nearer the roof: over it
  else { const ny = side * push; p.x = c.x + lx * cs - ny * sn; p.y = c.y + lx * sn + ny * cs; p.vx += -sn * side * sp * 0.3; p.vy += cs * side * sp * 0.3; p.vz += sp * 0.1; }
  p.vx += c.vx * 0.2; p.vy += c.vy * 0.2; p.r *= 0.75; p.k *= 0.75; }
