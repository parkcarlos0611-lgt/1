// The vehicle viewer (차량 둘러보기, docs/systems/138): one car at a time on the studio floor, in its close-up model, for
// looking round freely: drag to turn the camera round it, the wheel or a pinch to come closer, a double click or a
// double tap to go back to the first view, a slow turn of its own that can be switched off, and the set views (front,
// side, rear, top, the driver's seat). Its doors, bonnet and boot open on their hinges (docs/systems/127 §6), its lamps
// switch on, its body comes off (차체 끄기: the wheels, the brakes, the linkage and the powertrain left, docs/systems/139 §2-3c), the large saloon changes trim, the day turns to dusk and night. Beside it the car's data (ui/shell
// viewercars.ts). The shared canvas is drawn by this screen while it shows (ui/shell/stage.ts: the backdrop stops).
import type { Screen } from './router';
import type { ShellCtx } from './ctx';
import { el, button, chips, toggle, topbar } from './ui';
import { backdropOpts } from './stage';
import { viewerCars, carInfo, pkgFlag, type ViewerCar, type Trim } from './viewercars';
import { loadPkg, pkgIndex } from '../../render/car/pkg';
import type { Design } from '../../core/design';
import type { Mesh } from '../../render/car/mesh';
import type { LiveRenderer } from '../../render/live/renderer';
import { designMesh } from '../../render/car/design';
import { studioFloor } from '../../render/live/studio';
import { freeGpu, type GpuMesh } from '../../render/live/gpu';
import { hingeRig, panelState, stepPanels, togglePanel, type HingeRig, type PanelState, type PanelKind } from '../../render/car/hinge';
import { restPose, poseCabin } from '../../render/car/interior/rig';
import { meshToWorld, fovTan, CABIN_FOV, CABIN_TILT, CABIN_NEAR } from '../drivecam';
import { meshBox } from '../builder_thumbs';
import { bareMesh, bounce } from '../../render/car/suspension/view';

/** the set views: the camera's heading (rad, as LiveView's ang: π looks at the nose, 0 at the tail) and tilt (degrees) */
export const VIEW_PRESETS = { three: { ang: 1.25 * Math.PI, pitch: 14, zoom: 1 }, front: { ang: Math.PI, pitch: 8, zoom: 1.1 }, side: { ang: -Math.PI / 2, pitch: 4, zoom: 1 },
  rear: { ang: 0, pitch: 8, zoom: 1.1 }, top: { ang: -Math.PI / 2, pitch: 82, zoom: 0.95 } } as const;
type Preset = keyof typeof VIEW_PRESETS | 'cabin';
const PRESET_NAME: [Preset, string][] = [['three', '3/4'], ['front', '앞'], ['side', '옆'], ['rear', '뒤'], ['top', '위'], ['cabin', '운전석']];
const DAYS: [number, string][] = [[1, '낮'], [0.45, '해질녘'], [0.08, '밤']];
const PANEL_KO: Record<PanelKind, string> = { door: '문', bonnet: '보닛', boot: '트렁크', hatch: '해치' };

const CSS = `
.gh-viewer { background: transparent; overflow: hidden; display: flex; flex-direction: column; }
.gh-viewer .gh-bar { margin-bottom: 0; }
.gh-vwrap { flex: 1; min-height: 0; display: grid; grid-template-columns: 210px 1fr 370px; gap: 0; padding-top: 8px; }
.gh-vlist { display: flex; flex-direction: column; gap: 6px; padding: 10px; overflow-y: auto; }
.gh-vcar { text-align: left; padding: 8px 10px; border: var(--gk-bw) solid var(--gk-ink); border-radius: 3px; background: var(--gk-t0); color: var(--gh-ink); font: inherit; cursor: pointer; transform: skewX(-8deg); }
.gh-vcar > span { display: block; transform: skewX(8deg); } .gh-vcar small { display: block; opacity: 0.7; font-size: 0.78rem; }
.gh-vcar[aria-pressed="true"] { background: linear-gradient(var(--gk-y0) 0 62%, var(--gk-y1) 62%); color: #141414; }
.gh-vstage { position: relative; min-height: 0; touch-action: none; cursor: grab; display: flex; flex-direction: column; }
.gh-vpic { flex: 1; min-height: 0; }
.gh-vstage:active { cursor: grabbing; }
.gh-vtools { position: absolute; left: 8px; right: 8px; bottom: 10px; display: flex; flex-wrap: wrap; gap: 6px 12px; align-items: center; justify-content: center; padding: 8px 10px; cursor: default; }
.gh-vtools .gh-row { margin: 0; } .gh-vtools .gh-label { display: none; }
.gh-vtools .gk-btn { min-height: 36px; padding: 4px 10px; }
.gh-vhint { position: absolute; top: 8px; left: 0; right: 0; text-align: center; font-size: 0.8rem; opacity: 0.75; pointer-events: none; }
.gh-vinfo { margin: 10px; padding: 12px 14px; overflow-y: auto; align-self: start; max-height: calc(100% - 20px); }
.gh-vinfo h2 { margin: 0 0 8px; font-size: 1.25rem; }
.gh-vinfo dl { display: grid; grid-template-columns: auto 1fr; gap: 3px 12px; margin: 0; font-size: 0.9rem; }
.gh-vinfo dt { opacity: 0.7; white-space: nowrap; font-size: 0.82rem; } .gh-vinfo dd { margin: 0; font-variant-numeric: tabular-nums; }
.gh-vinfo .gh-vdev { margin: 10px 0 0; font-size: 0.75rem; opacity: 0.6; }
.gh-vtrim { margin-top: 10px; }
@media (max-width: 760px) {
  .gh-vwrap { grid-template-columns: 1fr; grid-template-rows: auto minmax(330px, 1fr) auto; padding-top: 6px; }
  .gh-vpic { min-height: 190px; }
  .gh-vlist { flex-direction: row; overflow-x: auto; overflow-y: hidden; padding: 6px 12px; scrollbar-width: none; }
  .gh-vcar { flex: 0 0 auto; padding: 6px 10px; }
  .gh-vtools { position: static; margin: 0 8px; gap: 4px 6px; padding: 6px; }
  .gh-vtools .gk-btn { min-height: 34px; padding: 2px 8px; font-size: 0.85rem; }
  .gh-vinfo { margin: 8px 12px 12px; max-height: 30vh; }
  .gh-vinfo dl { grid-template-columns: auto 1fr; font-size: 0.84rem; }
  /* the driver's seat on a phone: the picture is the whole screen (the dash and the wheel sit in its lower half), the
     list and the data put away, the tools folded behind one small button over the picture */
  .gh-viewer.gh-vcab .gh-vlist, .gh-viewer.gh-vcab .gh-vinfo, .gh-viewer.gh-vcab .gh-vhint { display: none; }
  .gh-viewer.gh-vcab .gh-vwrap { grid-template-rows: 1fr; }
  .gh-viewer.gh-vcab .gh-vtools { display: none; position: absolute; top: 50px; bottom: auto; margin: 0; }
  .gh-viewer.gh-vcab.gh-vopen .gh-vtools { display: flex; }
  .gh-viewer.gh-vcab .gh-vtog { display: block; }
}
.gh-viewer .gh-vtog { display: none; position: absolute; top: 8px; right: 8px; z-index: 2; min-height: 36px; padding: 4px 12px; }`;

/** the wheels' pose the viewer holds (pictures: each wheel's travel in m, the front wheels' steer and the wheels' turn in rad); null: the slow bounce when its switch is on, else the resting steer */
export interface WheelPose { travel: number[]; steerL: number; steerR: number; spin: number }
export interface ViewerApi { car: string; preset: Preset; zoom: number; frames: number; spin: boolean; /** the body off: the chassis alone */ bare: boolean; select(id: string): void; view(p: Preset): void; panel(kind: PanelKind): void; pose(p: WheelPose | null): void }

export function viewerScreen(ctx: ShellCtx): Screen<never> & { root: HTMLElement; api: ViewerApi } {
  const root = el('section', 'gh-screen gh-viewer'); root.dataset.screen = 'viewer';
  if (!document.getElementById('gh-viewer-css')) { const s = el('style'); s.id = 'gh-viewer-css'; s.textContent = CSS; document.head.append(s); }
  const cam = { ang: VIEW_PRESETS.three.ang as number, pitch: VIEW_PRESETS.three.pitch as number, zoom: 1, head: 0, headPitch: 0 };
  let cars: ViewerCar[] = [], car: ViewerCar | null = null, trim: Trim = 'olympic', D: Design | null = null, M: Mesh | null = null, g: GpuMesh | null = null;
  let rig: HingeRig | null = null, pan: PanelState | null = null, motion = false, bare = false, shownM: Mesh | null = null, held: WheelPose | null = null, lamps = false, day = 1, spin = true, preset: Preset = 'three', dirty = true, raf = 0, last = 0, frames = 0;
  let picEl: HTMLElement, stageEl: HTMLElement, infoEl: HTMLElement, listEl: HTMLElement, panelBtns: HTMLElement, trimBox: HTMLElement, presetChips: HTMLElement & { set(v: Preset): void };
  const L = (): LiveRenderer | null => ctx.stage.L;
  const drop = () => { const R = L(); if (R && g && shownM) { try { freeGpu(R.gl, g); R.forget(shownM); } catch { /* gone with the context */ } } g = null; shownM = null; };
  /** the mesh drawn: the car, or with its body off only its chassis (a car without a suspension rig stays whole) */
  const shown = (): Mesh | null => M && (bare ? bareMesh(M) : M);
  /** the car on the floor: its close-up model (and the race one under it), its hinges, its data */
  function useCar(c: ViewerCar) { car = c; D = c.design(trim); drop(); M = null;
    if (c.pkg) { const id = c.pkg; setMeta(c, '불러오는 중'); loadPkg(id, { paint: D.body.paint }).then(m => { if (car !== c) return; setMeta(c, m ? '블렌더 시험' : '아직 없음'); if (m) { M = m; useMesh(c); } }).catch(e => { console.warn('car package', e); if (car === c) setMeta(c, '아직 없음'); }); }
    else { try { M = designMesh(D, 0, 0, 0, 1); } catch (e) { console.warn('viewer car', e); M = null; } }
    useMesh(c); }
  /** a list button's second line (a package car: whether its files are there) */
  const setMeta = (c: ViewerCar, t: string) => { const s = listEl.querySelector(`.gh-vcar[data-id="${c.id}"] small`); if (s) s.textContent = t; };
  function useMesh(c: ViewerCar) {
    rig = M?.hinges?.length ? hingeRig(M.hinges) : null; pan = rig ? panelState(rig) : null; if (preset === 'cabin' && !M?.dials?.cabin && !M?.eye) setPreset('three');
    for (const b of Array.from(listEl.querySelectorAll<HTMLElement>('.gh-vcar'))) b.setAttribute('aria-pressed', String(b.dataset.id === c.id));
    trimBox.textContent = ''; if (c.trims) trimBox.append(chips('트림', c.trims, trim, v => { trim = v; useCar(c); }));
    panelBtns.textContent = ''; for (const k of ['door', 'bonnet', 'boot', 'hatch'] as PanelKind[]) { const has = !!rig?.hinges.some(h => h.kind === k); if (!has && k === 'hatch') continue;
      const b = button(`${PANEL_KO[k]} 열기`, () => { if (!rig || !pan) return; togglePanel(pan, rig, k); const open = rig.hinges.some((h, i) => h.kind === k && pan!.target[i]! > 0.5); b.textContent = `${PANEL_KO[k]} ${open ? '닫기' : '열기'}`; b.setAttribute('aria-pressed', String(open)); dirty = true; },
        { kind: 'ghost', disabled: !has, title: has ? `${PANEL_KO[k]}을(를) 여닫습니다` : '이 차체에는 따로 열리는 패널이 없습니다' }); b.dataset.panel = k; panelBtns.append(b); }
    infoEl.textContent = ''; const box = M ? meshBox(M) : null;
    const rows = D ? carInfo(D, box ? { l: box[1][0] - box[0][0], w: box[1][1] - box[0][1], h: box[1][2] - box[0][2] } : undefined) : [];
    infoEl.append(el('h2', 'gk-head', c.name), el('dl', '', ...rows.flatMap(([k, v]) => [el('dt', '', k), el('dd', '', v)])),
      el('p', 'gh-vdev', M ? `개발: 삼각형 주행 ${M.n.toLocaleString()} · 근접 ${(M.close?.n ?? M.n).toLocaleString()}${M.close ? '' : ' (근접 모델 없음: 주행 모델)'}${c.pkg ? ' · 블렌더 패키지' : ''}` : c.pkg ? '블렌더 패키지: 아직 없음 (또는 불러오는 중)' : '이 차를 그릴 수 없습니다'));
    dirty = true; }
  function setPreset(p: Preset) { preset = p; if (p !== 'cabin') { const v = VIEW_PRESETS[p]; cam.ang = v.ang; cam.pitch = v.pitch; cam.zoom = v.zoom; } else { cam.head = 0; cam.headPitch = 0; }
    root.classList.toggle('gh-vcab', p === 'cabin'); root.classList.remove('gh-vopen'); presetChips?.set(p); dirty = true; }
  const reset = () => { setPreset('three'); };
  // ---- the hand on the picture: drag turns, two fingers pinch, the wheel zooms, a double tap resets ----
  const pts = new Map<number, [number, number]>(); let pinch = 0, tapAt = 0;
  const spread = () => { const [a, b] = [...pts.values()]; return a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0; };
  const zoomBy = (k: number) => { cam.zoom = Math.max(0.45, Math.min(3.2, cam.zoom * k)); dirty = true; };
  function wire(s: HTMLElement) {
    s.addEventListener('pointerdown', e => { if ((e.target as HTMLElement).closest('.gh-vtools, .gh-vtog')) return; s.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); pinch = spread();
      if (e.pointerType !== 'mouse' && pts.size === 1) { const now = performance.now(); if (now - tapAt < 320) reset(); tapAt = now; } });
    s.addEventListener('pointermove', e => { const p = pts.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY;
      if (pts.size >= 2) { const d = spread(); if (pinch > 0 && d > 0) zoomBy(d / pinch); pinch = d; return; }
      if (preset === 'cabin') { cam.head = Math.max(-150, Math.min(150, cam.head - dx * 0.3)); cam.headPitch = Math.max(-25, Math.min(35, cam.headPitch + dy * 0.2)); }
      else { cam.ang -= dx * 0.008; cam.pitch = Math.max(-4, Math.min(85, cam.pitch + dy * 0.25)); }
      if (Math.abs(dx) + Math.abs(dy) > 2) tapAt = 0; dirty = true; });
    const up = (e: PointerEvent) => { pts.delete(e.pointerId); pinch = spread(); }; s.addEventListener('pointerup', up); s.addEventListener('pointercancel', up);
    s.addEventListener('wheel', e => { e.preventDefault(); if (preset !== 'cabin') zoomBy(e.deltaY > 0 ? 1 / 1.1 : 1.1); }, { passive: false });
    s.addEventListener('dblclick', e => { if (!(e.target as HTMLElement).closest('.gh-vtools, .gh-vtog')) reset(); }); }
  function build() { root.textContent = ''; const pk = typeof location === 'undefined' ? null : pkgFlag(location.search); cars = viewerCars(ctx.store, { pkg: pk });
    listEl = el('nav', 'gh-vlist'); listEl.setAttribute('aria-label', '차 목록');
    for (const c of cars) { const b = el('button', 'gh-vcar', el('span', '', c.name, el('small', '', c.pkg ? '블렌더 시험' : c.kind === 'stock' ? '순정 모델' : '내 설계'))); b.type = 'button'; b.dataset.id = c.id; b.addEventListener('click', () => useCar(c)); listEl.append(b); }
    panelBtns = el('div', 'gh-vpanels'); trimBox = el('div', 'gh-vtrim');
    presetChips = chips<Preset>('시점', PRESET_NAME, preset, setPreset);
    const bareT = toggle('차체 끄기', bare, v => { bare = v; drop(); dirty = true; }); bareT.dataset.bare = '';
    const tools = el('div', 'gh-vtools gk-panel', presetChips, toggle('자동 회전', spin, v => { spin = v; dirty = true; }), toggle('라이트', lamps, v => { lamps = v; dirty = true; }), toggle('서스펜션 움직임', motion, v => { motion = v; dirty = true; }), bareT,
      chips('시간', DAYS, day, v => { day = v; dirty = true; }), panelBtns);
    const tog = button('보기 설정', () => { const o = root.classList.toggle('gh-vopen'); tog.setAttribute('aria-expanded', String(o)); tog.textContent = o ? '설정 접기' : '보기 설정'; }, { kind: 'ghost', title: '시점·조명·패널 단추를 펼치거나 접습니다' }); tog.classList.add('gh-vtog');
    picEl = el('div', 'gh-vpic'); stageEl = el('div', 'gh-vstage', el('p', 'gh-vhint', '끌어서 돌리기 · 휠/두 손가락으로 확대 · 두 번 눌러 처음 시점'), picEl, tools, tog); wire(stageEl);
    infoEl = el('div', 'gh-vinfobody'); const info = el('aside', 'gh-vinfo gk-panel', infoEl, trimBox);
    root.append(topbar('차량 둘러보기', () => ctx.router.back()), el('div', 'gh-vwrap', listEl, stageEl, info));
    listEl.querySelector<HTMLElement>('.gh-vcar')?.setAttribute('data-first', '');
    for (const c of cars) if (c.pkg) void pkgIndex(c.pkg).then(at => { if (!at) setMeta(c, '아직 없음'); }); }
  // ---- the frame: the camera round the car, the car framed in the picture's free part (between the list and the data) ----
  function frame(now: number) { raf = requestAnimationFrame(frame); const dt = Math.min(0.1, (now - last) / 1000); last = now; const R = L(), cv = ctx.stage.canvas; if (!R || !M) return;
    if (spin && preset !== 'cabin' && !pts.size) { cam.ang += dt * 0.25; dirty = true; }
    if (motion && !held) dirty = true;   // the suspension working: each wheel through its travel, the fronts from lock to lock (docs/systems/139 §2-3c)
    if (rig && pan && pan.v.some((v, k) => v !== pan!.target[k])) { stepPanels(pan, rig, dt); dirty = true; }
    const k = Math.min(1.5, devicePixelRatio || 1, Math.sqrt(2.4e6 / Math.max(1, cv.clientWidth * cv.clientHeight))), W = Math.max(2, Math.round(cv.clientWidth * k)), H = Math.max(2, Math.round(cv.clientHeight * k));
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; dirty = true; } if (!dirty) return; dirty = false;
    const S = shown()!; if (!g) { g = R.car(S); shownM = S; }
    const len = M.length / 1000, fov = 28, tz = 0.55, sr = picEl.getBoundingClientRect(), cr = cv.getBoundingClientRect(), sw = Math.max(80, sr.width), sh = Math.max(80, sr.height);
    // stand off far enough for the car to fill about nine tenths of the free part's width, or half its length its height
    // (the lens's angle spans the whole canvas's height; the free part is a share of it)
    const dist = Math.max(len * 1.1 * cr.height / sw, len * 0.55 * cr.height / sh) / (2 * Math.tan(fov * Math.PI / 360)) / cam.zoom;
    const a = cam.ang, p = cam.pitch * Math.PI / 180, cp = Math.cos(p), sp = Math.sin(p);
    const ox = (sr.left + sr.width / 2) - (cr.left + cr.width / 2), oy = (sr.top + sr.height / 2) - (cr.top + cr.height / 2), mpp = 2 * dist * Math.tan(fov * Math.PI / 360) / Math.max(1, cr.height);
    const rx = Math.sin(a), ry = -Math.cos(a), ux = -sp * Math.cos(a), uy = -sp * Math.sin(a), uz = cp;
    const eye: [number, number, number] = [-Math.cos(a) * cp * dist - rx * ox * mpp + ux * oy * mpp, -Math.sin(a) * cp * dist - ry * ox * mpp + uy * oy * mpp, tz + sp * dist + uz * oy * mpp];
    // the driver's seat: the cabin posed at rest, the head left out, the eye where the driver's is
    let cabin: Float32Array | null = null, cock: { eye: [number, number, number]; fov: number; near: number } | null = null; const C = M.dials?.cabin;
    const cabFov = Math.atan(fovTan(W / H, CABIN_FOV.def)) * 360 / Math.PI;   /* the race's cockpit lens: a phone held upright still sees 62 degrees across (the dash and the wheel whole) */
    if (preset === 'cabin' && C) { const P = restPose(C); P.hideHead = true; cabin = poseCabin(M.dials!, undefined, P); if (P.eye) cock = { eye: meshToWorld({ x: 0, y: 0, z: -0.015, yaw: 0, vx: 0, vy: 0, speed: 0, r: 0, pitch: 0, roll: 0 }, M.length, P.eye), fov: cabFov, near: CABIN_NEAR }; }
    else if (preset === 'cabin' && M.eye) cock = { eye: meshToWorld({ x: 0, y: 0, z: -0.015, yaw: 0, vx: 0, vy: 0, speed: 0, r: 0, pitch: 0, roll: 0 }, M.length, M.eye), fov: cabFov, near: CABIN_NEAR };   // a package car: no driver, the eye from its interior anchors
    const wp = held ?? (motion ? bounce(now / 1000) : null);
    const base = backdropOpts(ctx.backdrop.look, k, ctx.backdrop.glassRefl), el_ = 40 * Math.PI / 180, az = 70 * Math.PI / 180;
    R.render(cock ? { x: 0, y: 0, z: tz, ang: cam.head * Math.PI / 180, pitch: CABIN_TILT + cam.headPitch, mm: len * 1300 / W, W, H, cy: 0.5, ...cock, inkNear: 2.2 }
      : { x: 0, y: 0, z: tz, ang: a, pitch: cam.pitch, mm: len * 1300 / W, W, H, cy: 0.5, eye, fov, near: 0.2 },
      [{ g, x: 0, y: 0, z: -0.015, yaw: 0, roll: 0, pitch: 0, ...(wp ? { travel: wp.travel, steerL: wp.steerL, steerR: wp.steerR, spin: wp.spin } : { steerL: 0.14, steerR: 0.12, spin: 0 }), player: true, lamps: lamps ? 1 : 0, ...(pan ? { panels: pan.v } : {}), ...(cabin ? { cabin } : {}) }], [], [],
      { ...base, closeUp: true, day, style: { ...('style' in base ? base.style : {}), dpr: k }, sun: [Math.cos(el_) * Math.cos(az), Math.cos(el_) * Math.sin(az), Math.sin(el_)] });
    frames++; }
  const api: ViewerApi = { get car() { return car?.id ?? ''; }, get preset() { return preset; }, get zoom() { return cam.zoom; }, get frames() { return frames; }, get spin() { return spin; }, get bare() { return bare; }, set bare(v) { bare = v; const i = stageEl.querySelector<HTMLInputElement>('[data-bare] input'); if (i) i.checked = v; drop(); dirty = true; },
    select(id) { const c = cars.find(x => x.id === id); if (c) useCar(c); }, view: setPreset, panel(kind) { stageEl.querySelector<HTMLButtonElement>(`[data-panel="${kind}"]`)?.click(); }, pose(p) { held = p; dirty = true; } };
  return { root, api,
    enter() { ctx.backdrop.stop(); spin = !(ctx.settings.screen.calm || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches)); build(); ctx.layer.append(root);
      ctx.stage.use('viewer', true, R => { R.setGround(studioFloor()); R.setTrack(1, 30, 12, 0); });
      const want = ctx.recent().id; useCar(cars.find(c => c.id === want) ?? cars[0]!); last = performance.now(); raf = requestAnimationFrame(frame);
      requestAnimationFrame(() => root.querySelector<HTMLElement>('[data-first]')?.focus({ preventScroll: true })); },
    leave() { cancelAnimationFrame(raf); raf = 0; drop(); M = null; root.remove(); } }; }
