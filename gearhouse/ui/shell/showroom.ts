// One car shown on the shared canvas, framed in a part of the screen (docs/systems/138, 145 §4-5): the viewer's studio
// turntable and the garage's room share it. The car in its close-up model (a Blender package car loaded from its
// package), its hinges (the doors, the bonnet and the boot open, docs/systems/127 §6), its lamps, its body off (the
// chassis alone), the day turning to dusk and night; the camera round it at a heading, a tilt and a zoom, or from the
// driver's seat. The car stands in the middle of the element `area` gives (the screen's free part); the canvas is drawn
// only when something changed. The tuning screen to come (docs/systems/145 §4-5 (14)) turns its camera with presetCam.
import type { ShellCtx } from './ctx';
import type { ViewerCar, Trim } from './viewercars';
import { backdropOpts } from './stage';
import { loadPkg } from '../../render/car/pkg';
import type { Design } from '../../core/design';
import type { Mesh } from '../../render/car/mesh';
import type { LiveRenderer } from '../../render/live/renderer';
import { designMesh } from '../../render/car/design';
import { studioFloor } from '../../render/live/studio';
import { freeGpu, type GpuMesh } from '../../render/live/gpu';
import { hingeRig, panelState, stepPanels, togglePanel, type HingeRig, type PanelState, type PanelKind } from '../../render/car/hinge';
import { restPose, poseCabin } from '../../render/car/interior/rig';
import { meshToWorld, fovTan, CABIN_FOV, CABIN_TILT, CABIN_NEAR } from '../drivecam';
import { bareMesh, bounce } from '../../render/car/suspension/view';
import { garageFloor, garageProps } from './garageroom';

/** the set views: the camera's heading (rad, as LiveView's ang: π looks at the nose, 0 at the tail) and tilt (degrees) */
export const VIEW_PRESETS = { three: { ang: 1.25 * Math.PI, pitch: 14, zoom: 1 }, front: { ang: Math.PI, pitch: 8, zoom: 1.1 }, side: { ang: -Math.PI / 2, pitch: 4, zoom: 1 },
  rear: { ang: 0, pitch: 8, zoom: 1.1 }, top: { ang: -Math.PI / 2, pitch: 82, zoom: 0.95 }, garage: { ang: 1.17 * Math.PI, pitch: 7, zoom: 1 } } as const;
export type Preset = keyof typeof VIEW_PRESETS | 'cabin';
/** the wheels' pose held (pictures: each wheel's travel in m, the front wheels' steer and the wheels' turn in rad) */
export interface WheelPose { travel: number[]; steerL: number; steerR: number; spin: number }
export type LoadState = 'ready' | 'loading' | 'missing' | 'none';

export class Showroom {
  cam = { ang: VIEW_PRESETS.three.ang as number, pitch: VIEW_PRESETS.three.pitch as number, zoom: 1, head: 0, headPitch: 0 };
  preset: Preset = 'three'; spin = false; lamps = false; day = 1; motion = false; held: WheelPose | null = null; frames = 0; /** the car held still while a finger is on it */ touching = false;
  car: ViewerCar | null = null; D: Design | null = null; M: Mesh | null = null; rig: HingeRig | null = null; pan: PanelState | null = null; trim: Trim = 'olympic';
  /** told when a car's mesh is there (or will not be): the screen's data and buttons */
  onMesh: ((c: ViewerCar, state: LoadState) => void) | null = null;
  private g: GpuMesh | null = null; private shownM: Mesh | null = null; private bare_ = false; private empty = false; private dirty = true; private raf = 0; private last = 0;
  constructor(private ctx: ShellCtx, private set: 'studio' | 'garage', private area: () => HTMLElement | null) {}
  private get L(): LiveRenderer | null { return this.ctx.stage.L; }
  get bare() { return this.bare_; } set bare(v: boolean) { this.bare_ = v; this.drop(); this.dirty = true; }
  redraw() { this.dirty = true; }
  private drop() { const R = this.L; if (R && this.g && this.shownM) { try { freeGpu(R.gl, this.g); R.forget(this.shownM); } catch { /* gone with the context */ } } this.g = null; this.shownM = null; }
  /** the shared canvas taken: the set laid (the first time) and the frames begun */
  start() { this.ctx.backdrop.stop(); const set = this.set;
    this.ctx.stage.use(set === 'garage' ? 'garage' : 'viewer', true, R => { R.setGround(set === 'garage' ? garageFloor() : studioFloor()); R.setTrack(1, 30, 12, 0); });
    this.last = performance.now(); cancelAnimationFrame(this.raf); this.raf = requestAnimationFrame(t => this.frame(t)); }
  stop() { cancelAnimationFrame(this.raf); this.raf = 0; this.drop(); this.M = null; }
  /** a car on the floor: its close-up model (and the race one under it), its hinges */
  /** no car: the room alone (the garage's last page) */
  clear() { this.car = null; this.D = null; this.drop(); this.M = null; this.rig = null; this.pan = null; this.empty = true; this.dirty = true; }
  use(c: ViewerCar, trim: Trim = this.trim) { this.empty = false; this.car = c; this.trim = trim; this.D = c.design(trim); this.drop(); this.M = null; this.rig = null; this.pan = null;
    if (c.pkg) { this.onMesh?.(c, 'loading'); loadPkg(c.pkg, { paint: this.D.body.paint }).then(m => { if (this.car !== c) return; if (m) { this.M = m; this.useMesh(c, 'ready'); } else this.onMesh?.(c, 'missing'); })
        .catch(e => { console.warn('car package', e); if (this.car === c) this.onMesh?.(c, 'missing'); }); return; }
    try { this.M = designMesh(this.D, 0, 0, 0, 1); } catch (e) { console.warn('car', e); this.M = null; } this.useMesh(c, this.M ? 'ready' : 'none'); }
  private useMesh(c: ViewerCar, state: LoadState) { this.rig = this.M?.hinges?.length ? hingeRig(this.M.hinges) : null; this.pan = this.rig ? panelState(this.rig) : null;
    if (this.preset === 'cabin' && !this.M?.dials?.cabin && !this.M?.eye) this.view('three'); this.dirty = true; this.onMesh?.(c, state); }
  /** the panels of a kind opened or closed: whether they are open now */
  panel(kind: PanelKind): boolean { const { rig, pan } = this; if (!rig || !pan) return false; togglePanel(pan, rig, kind); this.dirty = true; return rig.hinges.some((h, i) => h.kind === kind && pan.target[i]! > 0.5); }
  has(kind: PanelKind): boolean { return !!this.rig?.hinges.some(h => h.kind === kind); }
  get cabinOk(): boolean { return !!(this.M?.dials?.cabin || this.M?.eye); }
  view(p: Preset) { this.preset = p; if (p !== 'cabin') { const v = VIEW_PRESETS[p]; this.cam.ang = v.ang; this.cam.pitch = v.pitch; this.cam.zoom = v.zoom; } else { this.cam.head = 0; this.cam.headPitch = 0; } this.dirty = true; }
  /** the camera turned by a drag (px) */
  drag(dx: number, dy: number) { const c = this.cam; if (this.preset === 'cabin') { c.head = Math.max(-150, Math.min(150, c.head - dx * 0.3)); c.headPitch = Math.max(-25, Math.min(35, c.headPitch + dy * 0.2)); }
    else { c.ang -= dx * 0.008; c.pitch = Math.max(-4, Math.min(85, c.pitch + dy * 0.25)); } this.dirty = true; }
  zoomBy(k: number) { this.cam.zoom = Math.max(0.45, Math.min(3.2, this.cam.zoom * k)); this.dirty = true; }
  private frame(now: number) { this.raf = requestAnimationFrame(t => this.frame(t)); const dt = Math.min(0.1, (now - this.last) / 1000); this.last = now; const R = this.L, cv = this.ctx.stage.canvas, M = this.M, cam = this.cam; if (!R || (!M && !this.empty)) return;
    if (this.spin && this.preset !== 'cabin' && !this.touching) { cam.ang += dt * (this.set === 'garage' ? 0.05 : 0.25); this.dirty = true; }
    if (this.motion && !this.held) this.dirty = true;   // the suspension working: each wheel through its travel, the fronts from lock to lock (docs/systems/139 §2-3c)
    const { rig, pan } = this; if (rig && pan && pan.v.some((v, k) => v !== pan.target[k])) { stepPanels(pan, rig, dt); this.dirty = true; }
    const k = Math.min(1.5, devicePixelRatio || 1, Math.sqrt(2.4e6 / Math.max(1, cv.clientWidth * cv.clientHeight))), W = Math.max(2, Math.round(cv.clientWidth * k)), H = Math.max(2, Math.round(cv.clientHeight * k));
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; this.dirty = true; } if (!this.dirty) return; this.dirty = false;
    const S = M && (this.bare_ ? bareMesh(M) : M); if (S && !this.g) { this.g = R.car(S); this.shownM = S; }
    const len = (M?.length ?? 4500) / 1000, fov = 28, tz = 0.55, cr = cv.getBoundingClientRect(), sr = this.area()?.getBoundingClientRect() ?? cr, sw = Math.max(80, sr.width), sh = Math.max(80, sr.height);
    // stand off far enough for the car to fill about nine tenths of the free part's width, or half its length its height
    // (the lens's angle spans the whole canvas's height; the free part is a share of it)
    const dist = Math.max(len * 1.1 * cr.height / sw, len * 0.55 * cr.height / sh) / (2 * Math.tan(fov * Math.PI / 360)) / cam.zoom;
    const a = cam.ang, p = cam.pitch * Math.PI / 180, cp = Math.cos(p), sp = Math.sin(p);
    const ox = (sr.left + sr.width / 2) - (cr.left + cr.width / 2), oy = (sr.top + sr.height / 2) - (cr.top + cr.height / 2), mpp = 2 * dist * Math.tan(fov * Math.PI / 360) / Math.max(1, cr.height);
    const rx = Math.sin(a), ry = -Math.cos(a), ux = -sp * Math.cos(a), uy = -sp * Math.sin(a), uz = cp;
    const eye: [number, number, number] = [-Math.cos(a) * cp * dist - rx * ox * mpp + ux * oy * mpp, -Math.sin(a) * cp * dist - ry * ox * mpp + uy * oy * mpp, tz + sp * dist + uz * oy * mpp];
    // the driver's seat: the cabin posed at rest, the head left out, the eye where the driver's is
    let cabin: Float32Array | null = null, cock: { eye: [number, number, number]; fov: number; near: number } | null = null; const C = M?.dials?.cabin;
    const cabFov = Math.atan(fovTan(W / H, CABIN_FOV.def)) * 360 / Math.PI;   /* the race's cockpit lens: a phone held upright still sees 62 degrees across (the dash and the wheel whole) */
    const still = { x: 0, y: 0, z: -0.015, yaw: 0, vx: 0, vy: 0, speed: 0, r: 0, pitch: 0, roll: 0 };
    if (M && this.preset === 'cabin' && C) { const P = restPose(C); P.hideHead = true; cabin = poseCabin(M.dials!, undefined, P); if (P.eye) cock = { eye: meshToWorld(still, M.length, P.eye), fov: cabFov, near: CABIN_NEAR }; }
    else if (M && this.preset === 'cabin' && M.eye) cock = { eye: meshToWorld(still, M.length, M.eye), fov: cabFov, near: CABIN_NEAR };   // a package car: no driver, the eye from its interior anchors
    const wp = this.held ?? (this.motion ? bounce(now / 1000) : null);
    const base = backdropOpts(this.ctx.backdrop.look, k, this.ctx.backdrop.glassRefl), el_ = (this.set === 'garage' ? 52 : 40) * Math.PI / 180, az = (this.set === 'garage' ? 72 : 70) * Math.PI / 180;
    R.render(cock ? { x: 0, y: 0, z: tz, ang: cam.head * Math.PI / 180, pitch: CABIN_TILT + cam.headPitch, mm: len * 1300 / W, W, H, cy: 0.5, ...cock, inkNear: 2.2 }
      : { x: 0, y: 0, z: tz, ang: a, pitch: cam.pitch, mm: len * 1300 / W, W, H, cy: 0.5, eye, fov, near: 0.2 },
      !this.g ? [] : [{ g: this.g, x: 0, y: 0, z: -0.015, yaw: 0, roll: 0, pitch: 0, ...(wp ? { travel: wp.travel, steerL: wp.steerL, steerR: wp.steerR, spin: wp.spin } : { steerL: 0.14, steerR: 0.12, spin: 0 }), player: true, lamps: this.lamps ? 1 : 0, ...(pan ? { panels: pan.v } : {}), ...(cabin ? { cabin } : {}) }],
      this.set === 'garage' ? garageProps(R) : [], [],
      { ...base, closeUp: true, day: this.day, style: { ...('style' in base ? base.style : {}), dpr: k }, sun: [Math.cos(el_) * Math.cos(az), Math.cos(el_) * Math.sin(az), Math.sin(el_)] });
    this.frames++; }
}
