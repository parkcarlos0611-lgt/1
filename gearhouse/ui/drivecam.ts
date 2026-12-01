// The drive's cameras (alpha 0.12, the players' "the camera feels cramped"): a perspective chase from behind the car,
// near (the default) or far, the bonnet's view, the driver's seat and the television's trackside cameras (docs/systems/142
// item 6), beside the older orthographic view from above. The cameras' shake (docs/systems/142 item 2). Pure: the drive gives each frame the car's state and a ground height,
// and gets back an eye, a heading, a tilt and a field of view for the live renderer (render/live/renderer.ts LiveView).
// Also the touch pedals' mapping (a finger's height on the pedal to its opening) and the cycle of the views.
import type { Mesh } from '../render/car/mesh';

export type CamView = 'far' | 'near' | 'hood' | 'cabin' | 'cine' | 'top';
/** the views in the order the C key and the camera button go through them (the cabin only for a car with a seat) */
export const CAM_VIEWS: readonly { id: CamView; name: string }[] = [
  { id: 'far', name: '추격 (멀리)' }, { id: 'near', name: '추격 (가까이)' }, { id: 'hood', name: '보닛' }, { id: 'cabin', name: '운전석' },
  { id: 'cine', name: '시네마틱 (TV 중계)' }, { id: 'top', name: '위에서 (기존)' }];
/** the near chase (docs/systems/142 item 1, the user's choice) */
export const CAM_DEFAULT: CamView = 'near';
export const isCamView = (v: unknown): v is CamView => CAM_VIEWS.some(c => c.id === v);
/** the perspective views (the one from above is the orthographic renderer's own) */
export const perspective = (v: CamView) => v !== 'top';
/** the next view after v, skipping those the car cannot have */
export function nextView(v: CamView, ok: (v: CamView) => boolean = () => true): CamView {
  const i = CAM_VIEWS.findIndex(c => c.id === v); for (let k = 1; k <= CAM_VIEWS.length; k++) { const c = CAM_VIEWS[(i + k) % CAM_VIEWS.length]!.id; if (ok(c)) return c; } return v; }

// ---- the touch pedals ----
/** a finger's place on an upright pedal as its opening 0..1: the bottom (dead) 0, the top 1, straight between. y is the
 *  finger's height on the screen (down +), top and h the pedal's; a finger that slides off it holds the end it left by */
export function pedalValue(y: number, top: number, h: number, dead = 0.08): number {
  if (!(h > 0)) return 0; const t = (top + h - y) / h; return Math.max(0, Math.min(1, (t - dead) / (1 - 2 * dead))); }

/** the pedals' state carried from step to step: the throttle and brake the car gets (0..1), the gear's direction, how long
 *  the brake has been held at a standstill */
export interface PedalState { throttle: number; brake: number; reverse: boolean; revHold: number }
/** one step's pedals: the analog amounts (a touch pedal's or a gamepad trigger's, -1 none), the keys held, Shift (half
 *  throttle from the keyboard), the gauge mode (a key opens it slowly) and the car's speed (m/s) */
export interface PedalIn { gasA: number; brakeA: number; gasKey: boolean; brakeKey: boolean; shift?: boolean; progressive?: boolean; speed: number }
/** the pedals for one step (review 169's reverse, alpha 0.12's analog pedals): an analog pedal sets its opening as far as
 *  it is pressed (quickly, not in one step), a key opens and closes it over time. Holding the brake (a key, or a pedal past
 *  a quarter) at a standstill for half a second engages reverse; then the brake drives backwards and the accelerator
 *  brakes; the accelerator (past an eighth) at a standstill puts it back in first. Changes s; returns what to tell the
 *  driver when the direction changes */
export function pedalStep(s: PedalState, i: PedalIn, dt: number): '후진' | '전진' | null {
  const gasK = i.gasKey || i.gasA > 0.12, brakeK = i.brakeKey || i.brakeA > 0.25; let said: '후진' | '전진' | null = null;
  if (!s.reverse) { s.revHold = brakeK && !gasK && i.speed < 0.4 ? s.revHold + dt : 0; if (s.revHold > 0.5) { s.reverse = true; s.revHold = 0; said = '후진'; } }
  else if (gasK && i.speed < 0.4) { s.reverse = false; said = '전진'; }
  const r = s.reverse, fwdK = r ? brakeK : gasK, stopK = r ? gasK : brakeK, fwdA = r ? i.brakeA : i.gasA, stopA = r ? i.gasA : i.brakeA, fwdKey = r ? i.brakeKey : i.gasKey, stopKey = r ? i.gasKey : i.brakeKey;
  const toward = (x: number, to: number, up: number, dn: number) => x < to ? Math.min(to, x + up * dt) : Math.max(to, x - dn * dt);
  if (fwdA >= 0 && !fwdKey) s.throttle = toward(s.throttle, fwdA, 8, 10);
  else if (fwdK && i.shift) s.throttle = toward(s.throttle, 0.5, i.progressive ? 0.55 : 2.2, 6);
  else s.throttle = Math.max(0, Math.min(1, s.throttle + (fwdK ? (i.progressive ? 0.55 : 2.2) : (i.progressive ? -3 : -6)) * dt));   /* review 147: a key opens the throttle over about half a second */
  if (stopA >= 0 && !stopKey) s.brake = toward(s.brake, stopA, 10, 12); else s.brake = Math.max(0, Math.min(1, s.brake + (stopK ? 5 : -8) * dt));
  return said; }

// ---- the gauges' place ----
/** where the two dials go (picture pixels): from x0 (right of the on-screen wheel) to right (left of the pedals, or the
 *  picture's edge), their foot at bottom, r their wanted radius. Side by side where they fit; else one above the other (a
 *  phone held upright: the wheel and the pedals leave a narrow gap), smaller if even one does not fit; never under 18 */
export function dialPlace(x0: number, right: number, bottom: number, r: number): { r: number; speed: [number, number]; rpm: [number, number] } {
  const room = right - x0; if (room >= 4 * r + 8) return { r, speed: [x0 + r, bottom - r], rpm: [x0 + 3 * r + 8, bottom - r] };
  const rr = Math.max(18, Math.min(r, Math.floor(room / 2))), cx = x0 + Math.max(rr, room / 2);
  return { r: rr, speed: [cx, bottom - rr], rpm: [cx, bottom - 3 * rr - 6] }; }

// ---- springs ----
/** one step of a critically damped spring (natural frequency w, rad/s) from x moving at v toward target: [x, v]. Exact
 *  for a still target, so it neither overshoots nor goes unstable at a long frame */
export function spring(x: number, v: number, target: number, w: number, dt: number): [number, number] {
  const d = x - target, e = Math.exp(-w * dt), a = v + w * d; return [target + (d + a * dt) * e, (v - w * a * dt) * e]; }
/** the same for an angle: the short way round */
export function angSpring(x: number, v: number, target: number, w: number, dt: number): [number, number] {
  const d = Math.atan2(Math.sin(target - x), Math.cos(target - x)); const [y, u] = spring(0, v, d, w, dt); return [x + y, u]; }

// ---- the field of view ----
/** the vertical half-angle's tangent for a picture of this aspect (width / height): the base vertical angle in a wide
 *  picture, widened in a tall one so the picture is at least minH degrees across (a phone held upright still shows the
 *  road beside the car), never past maxV */
export function fovTan(aspect: number, baseV: number, minH = 62, maxV = 96): number {
  const t = Math.tan(baseV * Math.PI / 360), tH = Math.tan(minH * Math.PI / 360) / Math.max(0.2, aspect); return Math.min(Math.tan(maxV * Math.PI / 360), Math.max(t, tH)); }
/** the tilt (degrees down) that puts a point drop metres below the eye and dist ahead at carY of the picture's height
 *  (0 top .. 1 bottom), the vertical half-angle's tangent being tv */
export function aimPitch(drop: number, dist: number, tv: number, carY: number): number {
  return (Math.atan2(drop, dist) - Math.atan((2 * carY - 1) * tv)) * 180 / Math.PI; }

// ---- where on a car the bonnet's and the driver's eyes are (mesh millimetres: x back from the nose, y to the left, z up) ----
export interface CarEyes { len: number; height: number; /** the bonnet's eye: x back from the nose, z */ hood: [number, number]; /** the driver's eye (none: no seat in the mesh) */ seat: [number, number, number] | null }
export function carEyes(M: Mesh): CarEyes {
  const P = M.pos, n = M.n, len = M.length; let top = 0; for (let i = 2; i < n * 9; i += 3) top = Math.max(top, P[i]!);
  // the bonnet: the highest point of the car's front 40 % within 45 cm of the middle (its mascot, its scuttle), the eye a little above it at its back end
  const hx = len * 0.4; let hz = 0; for (let i = 0; i < n * 9; i += 3) { const x = P[i]!, y = P[i + 1]!, z = P[i + 2]!; if (x <= hx && Math.abs(y) < 450) hz = Math.max(hz, z); }
  if (!hz) for (let i = 0; i < n * 9; i += 3) if (P[i]! <= hx) hz = Math.max(hz, P[i + 2]!);   /* nothing near the middle (a plain box): the front's top */
  // the seat: the triangles of a part named so; the eye over its back half, the height of a sitting driver's eyes, under the roof
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, z0 = Infinity;
  if (M.names) for (let t = 0; t < n; t++) { if (M.names[M.part[t]!] !== 'seat') continue; for (let k = 0; k < 3; k++) { const j = t * 9 + k * 3, x = P[j]!, y = P[j + 1]!, z = P[j + 2]!; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); z0 = Math.min(z0, z); } }
  let seat: CarEyes['seat'] = null;
  if (x0 < x1) { const sx = x0 + (x1 - x0) * 0.62, sy = y1 - y0 > 700 ? y1 - 260 : (y0 + y1) / 2; let sz = z0 + 840, roof = Infinity;
    for (let i = 0; i < n * 9; i += 3) { const x = P[i]!, y = P[i + 1]!, z = P[i + 2]!; if (Math.abs(x - sx) < 250 && Math.abs(y - sy) < 200 && z > z0 + 500) roof = Math.min(roof, z); }
    if (roof < Infinity) sz = Math.min(sz, roof - 90); seat = [sx, sy, sz]; }
  const rig = M.dials?.cabin?.driver.eye; if (rig) seat = [rig[0], rig[1], rig[2]];   /* a cabin with a driver: his eye (docs/systems/118 D1) */
  else if (M.eye) seat = [M.eye[0], M.eye[1], M.eye[2]];   /* a Blender package: its interior's eye anchor (docs/systems/139 §2-3b) */
  return { len, height: top, hood: [hx, hz + 170], seat }; }

// ---- the camera rig ----
export interface CamCar { x: number; y: number; /** the body's foot (m) */ z: number; yaw: number; /** the world velocity */ vx: number; vy: number; speed: number; /** yaw rate (rad/s, left +) */ r: number; pitch: number; roll: number }
export interface CamShot { eye: [number, number, number]; /** heading up the picture (rad), tilt down (deg), vertical field of view (deg), near plane (m) */ ang: number; pitch: number; fov: number; near: number;
  /** the point the shadows gather round */ at: [number, number, number] }
/** the chase rigs: distance behind the car's middle beyond its half length, height over its foot, the base vertical
 *  field of view, how quickly the heading and the height follow (rad/s), where the car sits on the picture */
/** the cockpit's field of view setting (vertical degrees) */
export const CABIN_FOV = { min: 50, max: 75, def: 60 } as const;
/** the cockpit's tilt (degrees down) at rest: the eye looks a little down the road, the screen's header still in view */
export const CABIN_TILT = 4;
/** the cockpit's near plane (m; docs/systems/134): the nearest thing the eye sees is the headliner about 16 cm over it
 *  and the seat's back 20 cm behind it, so 7 cm cuts nothing and buys the depth half again its precision over 5 cm
 *  (the cabin's lining 10 mm in from the skin, its seals 3 mm over that, stay apart on the cars ahead) */
export const CABIN_NEAR = 0.07;
/** the driver's head as the cockpit's camera takes it (docs/systems/118 D1): the eye where the rig posed it (mesh mm: x
 *  back from the nose, y left, z up), the head's turn (left +) and nod (forward +), rad */
export interface CabinHead { eye: [number, number, number]; yaw: number; pitch: number }
/** a point of the car's mesh (mm) in the world as the renderer places the body: rolled and pitched about the mesh's
 *  middle at its foot, then set on the car's place and heading (render/live/renderer.ts carParts, gpu.ts placeMesh) */
export function meshToWorld(c: CamCar, len: number, p: readonly [number, number, number]): [number, number, number] {
  const d0 = p[0] - len / 2, cp = Math.cos(c.pitch), sp = Math.sin(c.pitch), cr = Math.cos(c.roll), sr = Math.sin(c.roll);
  const x1 = cp * d0 + sp * p[2], z1 = -sp * d0 + cp * p[2], y2 = cr * p[1] - sr * z1, z2 = sr * p[1] + cr * z1, mx = x1 + len / 2, ch = Math.cos(c.yaw), sh = Math.sin(c.yaw);
  return [c.x + (ch * len / 2 - ch * mx - sh * y2) / 1000, c.y + (sh * len / 2 - sh * mx + ch * y2) / 1000, c.z + z2 / 1000]; }
/** docs/systems/142 item 1: at speed the chase comes closer, lower and wider (dUp metres, dFov degrees at about 200 km/h);
 *  the distance follows the field of view so the car keeps its size on the picture while the road beside it widens and
 *  streams faster under the lower eye */
export const RIGS = { far: { back: 6.2, up: 2.45, fov: 62, wYaw: 3.0, wZ: 3.6, carY: 0.64, dUp: -0.55, dFov: 9 }, near: { back: 3.4, up: 1.6, fov: 66, wYaw: 4.2, wZ: 4.8, carY: 0.68, dUp: -0.3, dFov: 6 } } as const;
export class DriveCam {
  yaw = 0; yawV = 0; z = 0; zV = 0; dist = 0; distV = 0; fov = 62; fovV = 0; /** a drag's turn round the car (rad), and its tilt (deg) */ orbit = 0; tilt = 0; private held = 0;
  private fresh = true;
  /** the look back (the HUD's mirror button, the V key; held): the chase from in front of the car looking back at it,
   *  the bonnet's eye over the tail looking back, the driver's eye turned round through the rear window */
  back = false;
  /** put straight behind the car (a new car, a jump back on the track) */
  reset() { this.fresh = true; }
  /** a drag on the picture: turn round the car and tilt; let go, it comes back after a moment */
  drag(dx: number, dy: number) { this.orbit = Math.max(-Math.PI, Math.min(Math.PI, this.orbit - dx * 0.008)); this.tilt = Math.max(-8, Math.min(25, this.tilt + dy * 0.12)); this.held = 1.2; }
  /** the cockpit's vertical field of view (degrees, the setting 운전석 시야: 50..75) */ cabinFov: number = CABIN_FOV.def;
  step(view: CamView, c: CamCar, E: CarEyes, ground: (x: number, y: number) => number, aspect: number, dt: number, carY?: number, head?: CabinHead): CamShot {
    const L = E.len / 1000, fw = Math.min(1, c.speed / 55);   // fw: how fast, 0 standing .. 1 about 200 km/h
    const heading = c.speed > 2 ? Math.atan2(c.vy, c.vx) : c.yaw;
    if (this.held > 0) this.held -= dt; else { this.orbit *= Math.exp(-2.5 * dt); this.tilt *= Math.exp(-2.5 * dt); }
    if (view === 'cabin' && E.seat) return this.cockpit(c, E, aspect, head);
    if (view === 'hood' || view === 'cabin') {   // on the car: its heading, a little of its pitch and roll's swing
      const [ex, ez] = E.hood, b = this.back, f = b ? -L * 0.42 : (E.len / 2 - ex) / 1000, ch = Math.cos(c.yaw), sh = Math.sin(c.yaw);
      const eye: [number, number, number] = [c.x + ch * f, c.y + sh * f, c.z + (b ? E.height + 120 : ez) / 1000]; this.fresh = true;   /* looking back: just over the tail */
      const fov = 64 + 6 * fw, tv = fovTan(aspect, fov);
      return { eye, ang: c.yaw + this.orbit + (b ? Math.PI : 0), pitch: 4.5 + (b ? 1 : -1) * c.pitch * 180 / Math.PI * 0.5 + this.tilt, fov: Math.atan(tv) * 360 / Math.PI, near: 0.06, at: [c.x + ch * 25, c.y + sh * 25, c.z] }; }
    const R = view === 'near' ? RIGS.near : RIGS.far;
    // the heading: where the car goes, a little ahead into a turn (by the yaw rate), followed on a spring
    const lead = Math.max(-0.32, Math.min(0.32, c.r * 0.22)), want = heading + lead;
    const zWant = c.z + R.up + R.dUp * fw, fov = R.fov + R.dFov * fw;
    if (this.fresh) { this.yaw = want; this.yawV = 0; this.z = zWant; this.zV = 0; this.fov = fov; this.fovV = 0; this.fresh = false; }
    [this.yaw, this.yawV] = angSpring(this.yaw, this.yawV, want, R.wYaw, dt);
    [this.fov, this.fovV] = spring(this.fov, this.fovV, fov, 2.6, dt);
    // the distance by the field of view now: a wider lens, a nearer eye, the car (its tail) the same size, on the spring's way too
    this.dist = L / 2 + R.back * fovTan(aspect, R.fov) / fovTan(aspect, this.fov); this.distV = 0;   /* the gap behind the tail scaled: the tail the same size */
    const a = this.yaw + this.orbit + (this.back ? Math.PI : 0), ex = c.x - Math.cos(a) * this.dist, ey = c.y - Math.sin(a) * this.dist;
    // the height on its own spring over the car's, never nearer the ground there than 70 cm (a banking's slope behind the car)
    [this.z, this.zV] = spring(this.z, this.zV, zWant, R.wZ, dt); const gz = ground(ex, ey) + 0.7; if (this.z < gz) { this.z = gz; this.zV = Math.max(0, this.zV); }
    const tv = fovTan(aspect, this.fov), drop = this.z - (c.z + 0.55);
    const pitch = aimPitch(drop, this.dist, tv, carY ?? R.carY) + this.tilt;
    return { eye: [ex, ey, this.z], ang: a, pitch, fov: Math.atan(tv) * 360 / Math.PI, near: 0.6, at: [c.x + Math.cos(a) * 30, c.y + Math.sin(a) * 30, c.z] }; }
  /** the driver's own eye (docs/systems/118 D1): in the head the rig posed (else the seat's), carried with the body's roll
   *  and pitch, looking where the head turns; the field of view the setting's; the near plane 5 cm so the dash is whole */
  private cockpit(c: CamCar, E: CarEyes, aspect: number, head?: CabinHead): CamShot { this.fresh = true;
    const b = this.back, p0 = head?.eye ?? E.seat!, p: [number, number, number] = b ? [p0[0], 0, p0[2] + 40] : [p0[0], p0[1], p0[2]];   /* looking back: the head turned round over the car's middle, clear of the seat's back */
    const eye = meshToWorld(c, E.len, p), ang = c.yaw + this.orbit + (b ? Math.PI : head?.yaw ?? 0), tv = fovTan(aspect, Math.max(CABIN_FOV.min, Math.min(CABIN_FOV.max, this.cabinFov)));
    const pitch = CABIN_TILT + (b ? 1 : -1) * c.pitch * 180 / Math.PI * 0.85 + (b ? 0 : (head?.pitch ?? 0) * 180 / Math.PI) + this.tilt;   /* the head keeps a little of the horizon against the body's pitch */
    return { eye, ang, pitch, fov: Math.atan(tv) * 360 / Math.PI, near: CABIN_NEAR, at: [c.x + Math.cos(c.yaw) * 25, c.y + Math.sin(c.yaw) * 25, c.z] }; }
}

// ---- the camera's shake (docs/systems/142 item 2) ----
export type ShakeLevel = 'off' | 'weak' | 'mid';
/** the setting 카메라 흔들림's strength */
export const SHAKE_K: Record<ShakeLevel, number> = { off: 0, weak: 0.5, mid: 1 };
/** what shakes the camera this frame: the time (s), the speed (km/h), how many wheels run on a kerb (0..4), the body's
 *  vertical speed (m/s: a bump, a load change), a crash's blow still ringing (0 none .. about 4, the drive lets it die) */
export interface ShakeIn { t: number; kmh: number; kerb: number; heave: number; crash: number }
/** the shake's share by view: the chase small, the bonnet larger, the trackside tripod little. The driver's seat little
 *  (the user's "운전석 흔들림 줄여주고": the head already rides the body's pitch and roll; a trace of road feel kept) */
export const SHAKE_VIEW: Record<CamView, number> = { far: 0.7, near: 1, hood: 1.6, cabin: 0.45, cine: 0.3, top: 0 };
/** the camera's shake: the eye moved x metres to the picture's right and z up, the view turned yaw (rad, left +) and
 *  tilted pitch (deg, down +). A fine fast tremble from about 120 km/h, a rattle on the kerbs, a jolt with the body's
 *  bumps and a heavy shudder at a crash, each of a few unrelated sines so it never repeats in a way the eye notices.
 *  Nothing at a standstill on a smooth road, nothing with the setting off */
export function camShake(i: ShakeIn, k: number, view: CamView): { x: number; z: number; yaw: number; pitch: number } {
  const K = k * SHAKE_VIEW[view]; if (!(K > 0)) return { x: 0, z: 0, yaw: 0, pitch: 0 };
  const t = i.t, n = (a: number, b: number, c: number) => (Math.sin(t * a) + Math.sin(t * b + 1.7) * 0.7 + Math.sin(t * c + 4.1) * 0.5) / 2.2;   // about -1..1
  const sp = Math.max(0, Math.min(1, (i.kmh - 120) / 100)) ** 1.5, kb = Math.max(0, Math.min(4, i.kerb)) / 4 * Math.min(1, i.kmh / 40), hv = Math.min(1, Math.abs(i.heave) / 1.5), cr = Math.min(1, Math.max(0, i.crash) / 4);
  const x = (sp * 0.012 * n(151, 197, 233) + kb * 0.01 * n(97, 131, 173) + cr * 0.09 * n(53, 71, 89)) * K;
  const z = (sp * 0.015 * n(167, 211, 257) + kb * 0.016 * n(113, 149, 191) + hv * 0.02 * n(61, 83, 109) + cr * 0.11 * n(47, 67, 97)) * K;
  const yaw = (sp * 0.0016 * n(139, 181, 229) + kb * 0.0016 * n(103, 157, 199) + cr * 0.02 * n(41, 59, 79)) * K;
  const pitch = (sp * 0.15 * n(173, 223, 271) + kb * 0.3 * n(119, 163, 211) + hv * 0.25 * n(67, 89, 113) + cr * 1.2 * n(43, 61, 83)) * K;
  return { x, z, yaw, pitch }; }
/** a shot with the shake laid on (the eye moved across the view and up, the view turned and tilted) */
export function shaken(S: CamShot, d: { x: number; z: number; yaw: number; pitch: number }): CamShot {
  if (!d.x && !d.z && !d.yaw && !d.pitch) return S; const rx = Math.sin(S.ang), ry = -Math.cos(S.ang);
  return { ...S, eye: [S.eye[0] + rx * d.x, S.eye[1] + ry * d.x, S.eye[2] + d.z], ang: S.ang + d.yaw, pitch: S.pitch + d.pitch }; }

// ---- the television's trackside cameras (docs/systems/142 item 6) ----
/** what the trackside cameras need of a track (race/track.ts Track has these) */
export interface CamTrack { length: number; spec: { width: number }; at(s: number): { k: number }; point(s: number, off: number): { x: number; y: number }; height(s: number, off: number): number; bankAt?(s: number): { b: unknown } }
/** a camera on its stand: where along the track it looks from (s), its place (m) and its lens's height */
export interface TrackCam { s: number; x: number; y: number; z: number; side: -1 | 1 }
/** the stands' heights in turn: a low one at the fence, a scaffold, a tower */
const CAM_HEIGHTS = [1.9, 4.5, 2.7, 7.5] as const;
/** the trackside cameras of a track: one on the outside of each bend a little before its apex (on a banking's inside,
 *  where the infield is flat), then the straights filled so none is more than about 240 m from the next, on alternate
 *  sides; each a few metres off the edge (behind the fence), at heights in turn. Sorted along the track */
export function trackCams(T: CamTrack): TrackCam[] {
  const L = Math.round(T.length), W2 = T.spec.width / 2, out: { s: number; side: -1 | 1 }[] = []; let last = -1e9;
  for (let s = 0; s < L; s += 5) { const k = T.at(s).k; if (Math.abs(k) < 1 / 900 || s - last < 200) continue; let peak = s;
    for (let q = s; q < s + 200 && q < L; q += 5) if (Math.abs(T.at(q).k) > Math.abs(T.at(peak).k)) peak = q;
    const at = ((peak - 30) % L + L) % L, outside: -1 | 1 = T.at(at).k >= 0 ? -1 : 1, banked = !!T.bankAt?.(at).b; out.push({ s: at, side: banked ? (-outside as -1 | 1) : outside }); last = peak; }
  out.sort((a, b) => a.s - b.s);
  // the straights: a camera wherever the gap to the next is long
  const fill: typeof out = []; const all = out.length ? out : [{ s: 0, side: 1 as const }];
  for (let i = 0; i < all.length; i++) { const a = all[i]!, b = all[(i + 1) % all.length]!, gap = ((b.s - a.s) % L + L) % L || L, n = Math.floor(gap / 240);
    for (let j = 1; j <= n; j++) fill.push({ s: (a.s + gap * j / (n + 1)) % L, side: ((fill.length % 2) ? 1 : -1) as -1 | 1 }); }
  const cams = [...(out.length ? out : []), ...fill].sort((a, b) => a.s - b.s);
  return cams.map((c, i) => { const off = c.side * (W2 + 5.5), p = T.point(c.s, off), h = CAM_HEIGHTS[i % CAM_HEIGHTS.length]!;
    return { s: c.s, x: p.x, y: p.y, z: T.height(c.s, Math.max(-W2, Math.min(W2, off))) + h, side: c.side }; }); }
/** which camera has the car (an index into cams, -1 none): the one it holds until the car has gone past it by a second or
 *  so (30 m and more with speed) or is still too far off, then the next one ahead of the car. gap(a, b) is the way along
 *  the track from a to b (race/track.ts Track.gap: signed, the short way round), speed m/s */
export function pickTrackCam(cams: readonly TrackCam[], carS: number, cur: number, gap: (a: number, b: number) => number, speed: number): number {
  if (!cams.length) return -1; const past = (i: number) => gap(cams[i]!.s, carS);   // > 0: the car has gone by
  if (cur >= 0 && cur < cams.length) { const d = past(cur); if (d < 30 + 0.9 * speed && d > -420) return cur; }
  let best = -1, bd = Infinity; for (let i = 0; i < cams.length; i++) { const a = -past(i); if (a > 12 && a < bd) { bd = a; best = i; } }   // the nearest ahead
  if (best >= 0 && bd < 700) return best;
  let near = 0; for (let i = 1; i < cams.length; i++) if (Math.abs(past(i)) < Math.abs(past(near))) near = i; return near; }
/** the trackside camera's operator: he pans with the car (a little behind it, on a spring) and zooms so the car keeps
 *  about a third of the picture's width; a new camera cuts at once */
export class TrackShot {
  cam = -1; private aim = 0; private rate = 0; private yaw = 0; private yawV = 0; private tilt = 0; private tiltV = 0; private fov = 30; private fovV = 0;
  /** the shot for this frame and whether it is a cut (the renderer then leaves the last frame's motion out) */
  step(cams: readonly TrackCam[], c: CamCar, carS: number, gap: (a: number, b: number) => number, aspect: number, dt: number): { shot: CamShot; cut: boolean } | null {
    const i = pickTrackCam(cams, carS, this.cam, gap, c.speed); if (i < 0) return null; const cut = i !== this.cam; this.cam = i; const K = cams[i]!;
    const tx = c.x + c.vx * 0.05, ty = c.y + c.vy * 0.05, tz = c.z + 0.6, dx = tx - K.x, dy = ty - K.y, dh = Math.max(1, Math.hypot(dx, dy)), d = Math.hypot(dh, K.z - tz);
    const yaw = Math.atan2(dy, dx), tilt = Math.atan2(K.z - tz, dh) * 180 / Math.PI;
    const tanH = 4.6 / (0.68 * d), fov = Math.max(5, Math.min(55, Math.atan(tanH / Math.max(0.3, aspect)) * 360 / Math.PI));   // the car's length about a third of the width
    // the pan leads its target by the target's own turning (2/w of it): a critically damped head on a steady pan then has no lag
    const rate = cut || !(dt > 0) ? 0 : Math.atan2(Math.sin(yaw - this.aim), Math.cos(yaw - this.aim)) / dt; this.aim = yaw;
    this.rate += (Math.max(-6, Math.min(6, rate)) - this.rate) * Math.min(1, dt * 12);
    if (cut) { this.yaw = yaw; this.yawV = 0; this.tilt = tilt; this.tiltV = 0; this.fov = fov; this.fovV = 0; this.rate = 0; }
    else { [this.yaw, this.yawV] = angSpring(this.yaw, this.yawV, yaw + this.rate * 2 / 10, 10, dt);
      // a long frame (a slow phone): never let the car drift past half of the half-width off the middle
      const half = Math.atan(Math.tan(this.fov * Math.PI / 360) * Math.max(0.3, aspect)) * 0.4, off = Math.atan2(Math.sin(this.yaw - yaw), Math.cos(this.yaw - yaw)); if (Math.abs(off) > half) { this.yaw = yaw + Math.sign(off) * half; this.yawV = 0; } [this.tilt, this.tiltV] = spring(this.tilt, this.tiltV, tilt, 7, dt); [this.fov, this.fovV] = spring(this.fov, this.fovV, fov, 3.2, dt); }
    return { cut, shot: { eye: [K.x, K.y, K.z], ang: this.yaw, pitch: this.tilt, fov: Math.atan(fovTan(aspect, this.fov, 0)) * 360 / Math.PI, near: 0.5, at: [c.x, c.y, c.z] } }; }
}
