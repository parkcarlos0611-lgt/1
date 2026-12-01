// The drive's cameras and touch pedals (alpha 0.12, ui/drivecam.ts) and the camera kept in the game's settings.
import { describe, it, expect } from 'vitest';
import { pedalValue, pedalStep, dialPlace, type PedalState, type PedalIn, spring, angSpring, fovTan, aimPitch, nextView, carEyes, DriveCam, CAM_DEFAULT, RIGS, camShake, shaken, trackCams, pickTrackCam, TrackShot, type CamCar, type CamShot, type CamTrack } from '../ui/drivecam';
import { loadSettings, saveSettings, asSettings, DEFAULTS, SETTINGS_KEY, type KeyStore } from '../ui/shell/settings';
import { Build } from '../render/car/mesh';
import { groundData } from '../render/live/ground';
import { trackDef } from '../race/tracks';

describe('touch pedals', () => {
  it('maps the finger\'s height on the pedal to its opening', () => {
    // a pedal 200 px tall from y 100: the bottom closed, the top wide open, the middle half
    expect(pedalValue(300, 100, 200)).toBe(0); expect(pedalValue(290, 100, 200)).toBe(0);   // the bottom's dead band
    expect(pedalValue(100, 100, 200)).toBe(1); expect(pedalValue(110, 100, 200)).toBe(1);
    expect(pedalValue(200, 100, 200)).toBeCloseTo(0.5, 6);
    expect(pedalValue(250, 100, 200)).toBeCloseTo((0.25 - 0.08) / 0.84, 6);
  });
  it('holds the end a finger slid off by, and a pedal with no size gives nothing', () => {
    expect(pedalValue(-50, 100, 200)).toBe(1); expect(pedalValue(900, 100, 200)).toBe(0); expect(pedalValue(150, 100, 0)).toBe(0);
  });
});

describe('the pedals step by step (analog, keys, reverse)', () => {
  const run = (s: PedalState, i: PedalIn, t: number, dt = 1 / 120) => { const said: string[] = []; for (let k = 0; k < Math.round(t / dt); k++) { const w = pedalStep(s, i, dt); if (w) said.push(w); } return said; };
  const S = (o: Partial<PedalState> = {}): PedalState => ({ throttle: 0, brake: 0, reverse: false, revHold: 0, ...o });
  const none = { gasA: -1, brakeA: -1, gasKey: false, brakeKey: false, speed: 10 };
  it('an analog pedal sets the opening as far as pressed, quickly, and closes when let go', () => {
    const s = S(); run(s, { ...none, gasA: 0.5 }, 0.03); expect(s.throttle).toBeGreaterThan(0.2); expect(s.throttle).toBeLessThan(0.5);
    run(s, { ...none, gasA: 0.5 }, 0.2); expect(s.throttle).toBeCloseTo(0.5, 6);
    run(s, { ...none, gasA: 0.3 }, 0.2); expect(s.throttle).toBeCloseTo(0.3, 6);
    run(s, none, 0.2); expect(s.throttle).toBe(0);
    run(s, { ...none, brakeA: 0.7 }, 0.2); expect(s.brake).toBeCloseTo(0.7, 6); run(s, none, 0.2); expect(s.brake).toBe(0);
  });
  it('a key opens it over time, Shift holds it at half', () => {
    const s = S(); run(s, { ...none, gasKey: true }, 0.2); expect(s.throttle).toBeGreaterThan(0.3); expect(s.throttle).toBeLessThan(0.6);
    run(s, { ...none, gasKey: true }, 0.5); expect(s.throttle).toBe(1);
    run(s, { ...none, gasKey: true, shift: true }, 0.5); expect(s.throttle).toBeCloseTo(0.5, 6);
    const g = S(); run(g, { ...none, gasKey: true, progressive: true }, 0.5); expect(g.throttle).toBeCloseTo(0.275, 2);   // the gauge mode: slower
  });
  it('holding the brake pedal still at a standstill engages reverse; then it drives back and the accelerator brakes', () => {
    const s = S(); expect(run(s, { ...none, brakeA: 0.8, speed: 0 }, 0.4)).toEqual([]); expect(s.reverse).toBe(false);
    expect(run(s, { ...none, brakeA: 0.8, speed: 0 }, 0.2)).toEqual(['후진']); expect(s.reverse).toBe(true);
    run(s, { ...none, brakeA: 0.6, speed: 0 }, 0.3); expect(s.throttle).toBeCloseTo(0.6, 6); expect(s.brake).toBe(0);
    run(s, { ...none, gasA: 0.4, speed: 2 }, 0.3); expect(s.brake).toBeCloseTo(0.4, 6); expect(s.reverse).toBe(true);   // moving: the accelerator brakes
    expect(run(s, { ...none, gasA: 0.4, speed: 0 }, 0.05)).toEqual(['전진']); expect(s.reverse).toBe(false);
  });
  it('a light brake, or the brake while moving, does not engage reverse', () => {
    const s = S(); run(s, { ...none, brakeA: 0.2, speed: 0 }, 2); expect(s.reverse).toBe(false);
    run(s, { ...none, brakeA: 0.9, speed: 3 }, 2); expect(s.reverse).toBe(false);
    run(s, { ...none, brakeA: 0.9, gasA: 0.5, speed: 0 }, 2); expect(s.reverse).toBe(false);   // both pressed: no
    run(s, { ...none, brakeKey: true, speed: 0 }, 0.6); expect(s.reverse).toBe(true);           // the key the same
  });
});

describe('the gauges between the wheel and the pedals', () => {
  it('side by side where they fit, one above the other in a narrow gap, never over the pedals', () => {
    const wide = dialPlace(150, 700, 400, 40); expect(wide.r).toBe(40); expect(wide.speed[1]).toBe(wide.rpm[1]); expect(wide.rpm[0] + 40).toBeLessThanOrEqual(700);
    const narrow = dialPlace(140, 240, 800, 40);   // a phone upright: 100 px between
    expect(narrow.speed[0]).toBe(narrow.rpm[0]); expect(narrow.rpm[1]).toBeLessThan(narrow.speed[1] - 2 * narrow.r);
    expect(narrow.speed[0] - narrow.r).toBeGreaterThanOrEqual(140); expect(narrow.speed[0] + narrow.r).toBeLessThanOrEqual(240); expect(narrow.speed[1] + narrow.r).toBeLessThanOrEqual(800);
    const tight = dialPlace(140, 190, 800, 40); expect(tight.r).toBe(25); expect(tight.speed[0] + tight.r).toBeLessThanOrEqual(190);
    expect(dialPlace(140, 150, 800, 40).r).toBe(18);   // no room at all: the smallest still drawn
  });
});

describe('camera springs', () => {
  it('settles on the target without overshooting, even at a long frame', () => {
    for (const dt of [1 / 120, 1 / 30, 0.1, 0.5]) { let x = 0, v = 0, max = 0; for (let t = 0; t < 6; t += dt) { [x, v] = spring(x, v, 1, 3, dt); max = Math.max(max, x); }
      expect(max).toBeLessThanOrEqual(1 + 1e-9); expect(x).toBeCloseTo(1, 3); }
  });
  it('is the same path whatever the frame rate', () => {
    let a = 0, va = 0, b = 0, vb = 0; for (let k = 0; k < 60; k++) [a, va] = spring(a, va, 5, 4, 1 / 60); for (let k = 0; k < 10; k++) [b, vb] = spring(b, vb, 5, 4, 1 / 10);
    expect(a).toBeCloseTo(b, 6); expect(va).toBeCloseTo(vb, 6);
  });
  it('turns an angle the short way round', () => {
    let x = 3.0, v = 0; for (let k = 0; k < 400; k++) [x, v] = angSpring(x, v, -3.0, 3, 1 / 60);
    expect(Math.cos(x - -3.0)).toBeCloseTo(1, 4); expect(x).toBeGreaterThan(3.0);   // went on past π, not back through 0
  });
});

describe('framing', () => {
  it('keeps the vertical angle in a wide picture and widens it in a tall one', () => {
    expect(fovTan(16 / 9, 62)).toBeCloseTo(Math.tan(31 * Math.PI / 180), 6);
    const tall = fovTan(390 / 844, 62); expect(tall).toBeGreaterThan(Math.tan(31 * Math.PI / 180));
    expect(Math.atan(tall * 390 / 844) * 360 / Math.PI).toBeGreaterThan(40);   // still about the road's width across
    expect(tall).toBeLessThanOrEqual(Math.tan(48 * Math.PI / 180) + 1e-9);
  });
  it('tilts so the car sits where asked on the picture', () => {
    const tv = Math.tan(31 * Math.PI / 180), drop = 2, dist = 8, p = aimPitch(drop, dist, tv, 0.65);
    // the car's ray below the view's axis, projected: (0.65 - 0.5) * 2 of the half-height
    const below = Math.atan2(drop, dist) - p * Math.PI / 180; expect(Math.tan(below) / tv).toBeCloseTo(0.3, 6);
    expect(aimPitch(drop, dist, tv, 0.5)).toBeCloseTo(Math.atan2(drop, dist) * 180 / Math.PI, 6);
  });
});

describe('the views', () => {
  it('goes round the views, skipping those the car cannot have', () => {
    expect(nextView('far')).toBe('near'); expect(nextView('top')).toBe('far');
    expect(nextView('hood', v => v !== 'cabin')).toBe('cine'); expect(CAM_DEFAULT).toBe('near');
  });
  it('finds the bonnet\'s eye and a seat\'s', () => {
    const b = new Build(); b.name('body').mat('#888888').box(0, 4000, -800, 800, 200, 1000); const plain = carEyes(b.mesh(4000));
    expect(plain.seat).toBeNull(); expect(plain.hood[0]).toBeCloseTo(1600); expect(plain.height).toBe(1000);
    b.name('seat').mat('#553322').box(2200, 2700, 100, 600, 300, 900); const e = carEyes(b.mesh(4000));
    expect(e.seat).not.toBeNull(); const [sx, sy, sz] = e.seat!; expect(sx).toBeGreaterThan(2200); expect(sx).toBeLessThan(2700); expect(sy).toBeCloseTo(350); expect(sz).toBeGreaterThan(900);
  });
  it('chases from behind and above, closer, lower and wider at speed, never into the ground', () => {
    const b = new Build(); b.name('body').mat('#888888').box(0, 4000, -400, 400, 200, 1300); const E = carEyes(b.mesh(4000));
    const car = (speed: number): CamCar => ({ x: 0, y: 0, z: 0, yaw: 0, vx: speed, vy: 0, speed, r: 0, pitch: 0, roll: 0 });
    const cam = new DriveCam(), still = cam.step('far', car(0), E, () => 0, 16 / 9, 1 / 60);
    expect(still.eye[0]).toBeLessThan(-2 - 4); expect(still.eye[2]).toBeGreaterThan(1.8); expect(still.pitch).toBeGreaterThan(0); expect(still.pitch).toBeLessThan(20);
    let fast = still; for (let k = 0; k < 600; k++) fast = cam.step('far', car(60), E, () => 0, 16 / 9, 1 / 60);
    expect(fast.eye[0]).toBeGreaterThan(still.eye[0]); expect(fast.eye[2]).toBeLessThan(still.eye[2]); expect(fast.fov).toBeGreaterThan(still.fov);
    const low = new DriveCam().step('near', car(0), E, () => 3, 16 / 9, 1 / 60); expect(low.eye[2]).toBeGreaterThanOrEqual(3.7 - 1e-9);   // a rise behind the car
    const hood = new DriveCam().step('hood', car(0), E, () => 0, 16 / 9, 1 / 60); expect(hood.eye[0]).toBeGreaterThan(0); expect(hood.eye[2]).toBeGreaterThan(1.3); expect(hood.near).toBeLessThan(0.1);
  });
  it('looks back while the mirror is held: the chase from in front, the bonnet over the tail, the driver over the middle', () => {
    const b = new Build(); b.name('body').mat('#888888').box(0, 4000, -400, 400, 200, 1300); const E = carEyes(b.mesh(4000)), Es = { ...E, seat: [2400, 350, 1100] as [number, number, number] };
    const car = (speed: number): CamCar => ({ x: 0, y: 0, z: 0, yaw: 0, vx: speed, vy: 0, speed, r: 0, pitch: 0, roll: 0 });
    const cam = new DriveCam(); cam.back = true; const fwd = new DriveCam();
    for (const v of ['near', 'far'] as const) { const S = cam.step(v, car(20), E, () => 0, 16 / 9, 1 / 60), F = fwd.step(v, car(20), E, () => 0, 16 / 9, 1 / 60);
      expect(S.eye[0]).toBeCloseTo(-F.eye[0], 6); expect(Math.cos(S.ang)).toBeCloseTo(-1, 6); expect(S.eye[2]).toBeCloseTo(F.eye[2], 6); }
    const h = cam.step('hood', car(20), E, () => 0, 16 / 9, 1 / 60); expect(h.eye[0]).toBeLessThan(-1); expect(Math.cos(h.ang)).toBeCloseTo(-1, 6);
    const c = cam.step('cabin', car(20), Es, () => 0, 16 / 9, 1 / 60), c0 = fwd.step('cabin', car(20), Es, () => 0, 16 / 9, 1 / 60);
    expect(Math.cos(c.ang)).toBeCloseTo(-1, 6); expect(Math.abs(c.eye[1])).toBeLessThan(1e-6); expect(c0.eye[1]).toBeCloseTo(0.35, 6); expect(c.eye[0]).toBeCloseTo(c0.eye[0], 6);
    cam.back = false; expect(Math.cos(cam.step('near', car(20), E, () => 0, 16 / 9, 1 / 60).ang)).toBeCloseTo(1, 3);
  });
});

describe('the camera kept in the settings', () => {
  const mem = (): KeyStore & { m: Map<string, string> } => { const m = new Map<string, string>(); return { m, getItem: k => m.get(k) ?? null, setItem: (k, v) => { m.set(k, v); }, removeItem: k => { m.delete(k); } }; };
  it('defaults to the near chase, keeps a choice, and reads rubbish as the default', () => {
    expect(DEFAULTS.camera.view).toBe('near'); const st = mem(), s = loadSettings(st); expect(s.camera.view).toBe('near');
    s.camera.view = 'hood'; expect(saveSettings(st, s)).toBe(true); expect(loadSettings(st).camera.view).toBe('hood');
    expect(asSettings({ camera: { view: 'sideways' } }).camera.view).toBe('near'); expect(asSettings({ graphics: { look: 'toon' } }).camera.view).toBe('near');
    st.m.set(SETTINGS_KEY, '{not json'); expect(loadSettings(st).camera.view).toBe('near');
  });
  it('moves a far chase stored as the old default to the near one once, then keeps a far chase chosen', () => {
    expect(asSettings({ camera: { view: 'far' } }).camera.view).toBe('near');
    const st = mem(), s = loadSettings(st); s.camera.view = 'far'; saveSettings(st, s); expect(loadSettings(st).camera.view).toBe('far');
  });
  it('survives a storage that throws', () => {
    const bad: KeyStore = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('full'); }, removeItem: () => {} };
    expect(loadSettings(bad).camera.view).toBe('near'); expect(saveSettings(bad, loadSettings(null))).toBe(false);
  });
});

describe('the ground under the perspective camera', () => {
  it('lays the fields in cells, none far across, still under the concrete and covering the track\'s surroundings', () => {
    // one quad kilometres across lost its depth's precision near the chase camera and showed over the straight
    const TD = trackDef('millbrook'), T = TD.make(), S = { ...TD.scenery(T), areas: [], lines: [], trees: [], detail: [] }, g = groundData(T, S, T.spec.landmarks.find(l => l.kind === 'line')!.s, TD.groundStep);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity; for (const n of T.nodes) { x0 = Math.min(x0, n.x); x1 = Math.max(x1, n.x); y0 = Math.min(y0, n.y); y1 = Math.max(y1, n.y); }
    let area = 0, cells = 0;
    for (let t = 0; t < g.n / 3; t++) { if (g.flag[t * 3] !== 1 || [2, 5, 8].some(k => Math.abs(g.pos[t * 9 + k]! + 0.03) > 1e-6)) continue;   // the fields' sheet: grass at 3 cm below
      const [a, b, c] = [0, 1, 2].map(k => [g.pos[t * 9 + k * 3]!, g.pos[t * 9 + k * 3 + 1]!] as [number, number]) as [[number, number], [number, number], [number, number]];
      const w = Math.max(a[0], b[0], c[0]) - Math.min(a[0], b[0], c[0]), h = Math.max(a[1], b[1], c[1]) - Math.min(a[1], b[1], c[1]);
      const mx = (a[0] + b[0] + c[0]) / 3, my = (a[1] + b[1] + c[1]) / 3, inner = mx > x0 - 200 && mx < x1 + 200 && my > y0 - 200 && my < y1 + 200;
      expect(Math.max(w, h)).toBeLessThanOrEqual(inner ? 50.01 : 250.01); area += Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2; cells++; }
    expect(cells).toBeGreaterThan(100); expect(area).toBeCloseTo((x1 - x0 + 3000) * (y1 - y0 + 3000), -2);
  });
});

// docs/systems/142 items 1, 2, 6
describe('the chase at speed (docs/systems/142 item 1)', () => {
  const b = new Build(); b.name('body').mat('#888888').box(0, 4400, -870, 870, 150, 1300); const E = carEyes(b.mesh(4400));
  const car = (speed: number): CamCar => ({ x: 0, y: 0, z: 0, yaw: 0, vx: speed, vy: 0, speed, r: 0, pitch: 0, roll: 0 });
  const settle = (view: 'far' | 'near', v: number, A = 844 / 390) => { const cam = new DriveCam(); let S = cam.step(view, car(v), E, () => 0, A, 1 / 60); for (let k = 0; k < 900; k++) S = cam.step(view, car(v), E, () => 0, A, 1 / 60); return S; };
  // a point on the picture (x across, y down, both -1..1) as the renderer's perspective camera puts it (ang the heading, pitch down)
  const proj = (S: CamShot, A: number, p: [number, number, number]): [number, number] => { const a = S.ang, P = S.pitch * Math.PI / 180, f = [Math.cos(a) * Math.cos(P), Math.sin(a) * Math.cos(P), -Math.sin(P)], r = [Math.sin(a), -Math.cos(a), 0], u = [Math.cos(a) * Math.sin(P), Math.sin(a) * Math.sin(P), Math.cos(P)];
    const d = [p[0] - S.eye[0], p[1] - S.eye[1], p[2] - S.eye[2]], dot = (q: number[]) => q[0]! * d[0]! + q[1]! * d[1]! + q[2]! * d[2]!, ty = Math.tan(S.fov * Math.PI / 360), z = dot(f); return [dot(r) / z / (ty * A), -dot(u) / z / ty]; };
  // the car's width on the picture: its tail's corners
  const size = (S: CamShot, A = 844 / 390) => { const a = proj(S, A, [-2.2, 0.87, 0.6]), c = proj(S, A, [-2.2, -0.87, 0.6]); return Math.abs(a[0] - c[0]); };
  // the road's flow where speed is felt most (docs/systems/142 §1: the picture's lower corners, beside the car): the ground
  // seen at (±0.8, 0.8), the car (and the camera with it) a step on, how far that ground moved across the picture (in
  // half-heights a second)
  const flow = (S: CamShot, v: number, A = 844 / 390) => { const a = S.ang, P = S.pitch * Math.PI / 180, ty = Math.tan(S.fov * Math.PI / 360), f = [Math.cos(a) * Math.cos(P), Math.sin(a) * Math.cos(P), -Math.sin(P)], r = [Math.sin(a), -Math.cos(a), 0], u = [Math.cos(a) * Math.sin(P), Math.sin(a) * Math.sin(P), Math.cos(P)];
    let sum = 0; for (const sx of [-0.8, 0.8]) { const d = [0, 1, 2].map(i => f[i]! + r[i]! * sx * ty * A - u[i]! * 0.8 * ty), t = S.eye[2] / -d[2]!, g: [number, number, number] = [S.eye[0] + d[0]! * t, S.eye[1] + d[1]! * t, 0];
      const p0 = proj(S, A, g), dt = 0.005, p1 = proj(S, A, [g[0] - Math.cos(a) * v * dt, g[1] - Math.sin(a) * v * dt, 0]); sum += Math.hypot((p1[0] - p0[0]) * A, p1[1] - p0[1]) / dt; } return sum / 2; };
  // the old rig (before 142): 1.6 m further, 0.35 m higher, 7° wider at about 200 km/h
  const old = (v: number): CamShot => { const R = RIGS.far, fw = Math.min(1, v / 55), A = 844 / 390, dist = 2.2 + R.back + 1.6 * fw, z = R.up + 0.35 * fw, tv = fovTan(A, R.fov + 7 * fw);
    return { eye: [-dist, 0, z], ang: 0, pitch: aimPitch(z - 0.55, dist, tv, R.carY), fov: Math.atan(tv) * 360 / Math.PI, near: 0.6, at: [0, 0, 0] }; };
  it('keeps the car the same size at 0, 100 and 200 km/h, in both rigs', () => {
    for (const view of ['far', 'near'] as const) { const s0 = size(settle(view, 0)); for (const kmh of [100, 200]) { const k = size(settle(view, kmh / 3.6)) / s0; expect(k).toBeGreaterThanOrEqual(0.97); expect(k).toBeLessThanOrEqual(1.1); } }
  });
  it('streams the road faster than the old far chase did (near half again, far a third)', () => {
    const v = 170 / 3.6, was = flow(old(v), v); expect(flow(settle('far', v), v) / was).toBeGreaterThanOrEqual(1.3);   /* the far chase widens less at speed (user: a wide view makes the middle look slower) */ expect(flow(settle('near', v), v) / was).toBeGreaterThanOrEqual(1.5);
  });
});

describe('the camera shake (docs/systems/142 item 2)', () => {
  const calm = { t: 3.3, kmh: 0, kerb: 0, heave: 0, crash: 0 };
  it('is nothing standing on a smooth road, or with the setting off', () => {
    expect(camShake(calm, 1, 'near')).toEqual({ x: 0, z: 0, yaw: 0, pitch: 0 }); expect(camShake({ ...calm, kmh: 100 }, 1, 'near').z).toBe(0);
    const hard = { t: 3.3, kmh: 250, kerb: 4, heave: 2, crash: 4 }; expect(camShake(hard, 0, 'near')).toEqual({ x: 0, z: 0, yaw: 0, pitch: 0 });
  });
  it('trembles finely past 120 km/h, more on kerbs and at a crash, more on the bonnet than in the far chase, always small', () => {
    const amp = (i: typeof calm, k: number, v: 'far' | 'near' | 'hood') => { let m = 0; for (let t = 0; t < 2; t += 0.013) { const d = camShake({ ...i, t }, k, v); m = Math.max(m, Math.abs(d.z), Math.abs(d.pitch) / 10); } return m; };
    const fast = amp({ ...calm, kmh: 220 }, 1, 'near'); expect(fast).toBeGreaterThan(0.004); expect(fast).toBeLessThan(0.05);
    expect(amp({ ...calm, kmh: 220, kerb: 2 }, 1, 'near')).toBeGreaterThan(fast); expect(amp({ ...calm, crash: 4 }, 1, 'near')).toBeGreaterThan(0.05);
    expect(amp({ ...calm, kmh: 220 }, 1, 'hood')).toBeGreaterThan(amp({ ...calm, kmh: 220 }, 1, 'far')); expect(amp({ ...calm, kmh: 220 }, 0.5, 'near')).toBeCloseTo(fast / 2, 6);
    expect(amp({ t: 0, kmh: 250, kerb: 4, heave: 3, crash: 9 }, 1, 'hood')).toBeLessThan(0.4);
  });
  it('keeps the driver\'s seat calm: well under the chase\'s shake, a trace of road feel left', () => {
    const peak = (v: 'near' | 'cabin') => { let m = 0; for (let t = 0; t < 2; t += 0.013) m = Math.max(m, Math.abs(camShake({ t, kmh: 220, kerb: 2, heave: 1, crash: 0 }, 1, v).pitch)); return m; };
    expect(peak('cabin')).toBeLessThan(peak('near') * 0.6); expect(peak('cabin')).toBeGreaterThan(0);
  });
  it('moves the eye across the view and turns it', () => { const S: CamShot = { eye: [0, 0, 2], ang: 0, pitch: 5, fov: 60, near: 0.5, at: [0, 0, 0] };
    const q = shaken(S, { x: 0.1, z: 0.05, yaw: 0.01, pitch: 0.5 }); expect(q.eye[1]).toBeCloseTo(-0.1, 9); expect(q.eye[0]).toBeCloseTo(0, 9); expect(q.eye[2]).toBeCloseTo(2.05, 9); expect(q.pitch).toBeCloseTo(5.5, 9); expect(shaken(S, { x: 0, z: 0, yaw: 0, pitch: 0 })).toBe(S); });
});

describe('the television\'s trackside cameras (docs/systems/142 item 6)', () => {
  // a 2 km lap: a 500 m straight, a half circle of 159 m radius, another straight, another half circle (k = 1/159 on the bends)
  const R = 1000 / (2 * Math.PI) * 1, Ls = 500, Lb = Math.PI * 159, L = 2 * Ls + 2 * Lb;
  const node = (s0: number) => { const s = ((s0 % L) + L) % L; if (s < Ls) return { x: s, y: 0, h: 0, k: 0 }; if (s < Ls + Lb) { const a = (s - Ls) / 159; return { x: Ls + Math.sin(a) * 159, y: 159 - Math.cos(a) * 159, h: a, k: 1 / 159 }; }
    if (s < 2 * Ls + Lb) { const d = s - Ls - Lb; return { x: Ls - d, y: 318, h: Math.PI, k: 0 }; } const a = (s - 2 * Ls - Lb) / 159; return { x: -Math.sin(a) * 159, y: 159 + Math.cos(a) * 159, h: Math.PI + a, k: 1 / 159 }; };
  const T: CamTrack = { length: L, spec: { width: 12 }, at: s => node(s), point: (s, off) => { const n = node(s); return { x: n.x - Math.sin(n.h) * off, y: n.y + Math.cos(n.h) * off }; }, height: () => 0 };
  const gap = (a: number, b: number) => { let d = ((b - a) % L + L) % L; if (d > L / 2) d -= L; return d; };
  void R;
  it('stands cameras on the outside of each bend and along the straights, a few metres off the edge, at heights in turn', () => {
    const C = trackCams(T); expect(C.length).toBeGreaterThanOrEqual(8); expect(C.length).toBeLessThan(20);
    for (let i = 0; i < C.length; i++) { const a = C[i]!, b = C[(i + 1) % C.length]!; expect(gap(a.s, b.s) > 0 || C.length === 1).toBe(true); expect(((b.s - a.s) % L + L) % L || L).toBeLessThanOrEqual(300); }
    for (const c of C) { const n = node(c.s), off = (c.x - n.x) * -Math.sin(n.h) + (c.y - n.y) * Math.cos(n.h); expect(Math.abs(off)).toBeGreaterThan(8); expect(Math.abs(off)).toBeLessThan(15); expect(c.z).toBeGreaterThan(1.5); expect(c.z).toBeLessThan(9); }
    const bend = C.filter(c => node(c.s).k > 0); expect(bend.length).toBeGreaterThanOrEqual(2); for (const c of bend) expect(c.side).toBe(-1);   // left-hand bends: the outside is the right
    expect(new Set(C.map(c => c.z)).size).toBeGreaterThan(2);
  });
  it('holds a camera until the car has gone past it, then cuts to the next one ahead', () => {
    const C = trackCams(T); let cur = pickTrackCam(C, 10, -1, gap, 40); expect(gap(10, C[cur]!.s)).toBeGreaterThan(12);
    const first = cur, seen = [cur]; for (let s = 10; s < L + 10; s += 2) { const n = pickTrackCam(C, s, cur, gap, 40); if (n !== cur) { expect(gap(C[cur]!.s, s)).toBeGreaterThan(20); seen.push(n); cur = n; } }
    expect(seen.length).toBeGreaterThanOrEqual(C.length); expect(new Set(seen).size).toBe(C.length); void first;
    expect(pickTrackCam([], 0, -1, gap, 10)).toBe(-1);
  });
  it('pans and zooms with the car and says when it cuts', () => {
    const C = trackCams(T), op = new TrackShot(); const car = (s: number): CamCar => { const n = node(s); return { x: n.x, y: n.y, z: 0, yaw: n.h, vx: Math.cos(n.h) * 40, vy: Math.sin(n.h) * 40, speed: 40, r: 0, pitch: 0, roll: 0 }; };
    let cuts = 0, last: CamShot | null = null; for (let s = 20; s < 900; s += 40 / 60) { const q = op.step(C, car(s), s, gap, 844 / 390, 1 / 60)!; if (q.cut) cuts++; last = q.shot;
      const c = car(s), a = Math.atan2(c.y - q.shot.eye[1], c.x - q.shot.eye[0]); if (!q.cut) expect(Math.abs(Math.atan2(Math.sin(a - q.shot.ang), Math.cos(a - q.shot.ang)))).toBeLessThan(Math.atan(Math.tan(q.shot.fov * Math.PI / 360) * 844 / 390)); }   // the car stays in the picture
    expect(cuts).toBeGreaterThanOrEqual(3); expect(last!.fov).toBeGreaterThan(4); expect(last!.fov).toBeLessThanOrEqual(56);
  });
});
