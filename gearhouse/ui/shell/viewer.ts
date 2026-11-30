// The showcase (전시, docs/systems/138, 145 §4-5 (3)): one car at a time on the studio turntable, the whole screen its
// picture. Drag to turn round it, the wheel or a pinch to come closer, a double tap back to the first view; a slow turn
// of its own that stops while a finger is on the picture and starts again three seconds after. Down the left the set
// views (front, side, rear, top, the driver's seat) as silhouettes; down the right the doors, bonnet, boot and lamps
// (on: pressed), the body off, a trim where the car has two; at the bottom the day, dusk and night; the arrows (and a
// swipe) go from car to car. The car's data behind [i]: an icon and a figure a row, the row's name on a long press.
// The canvas is drawn by ui/shell/showroom.ts while the screen shows (the backdrop stops).
import type { Screen } from './router';
import type { ShellCtx } from './ctx';
import { el, tile, noren } from './ui';
import { silEl, type SilName } from '../kit/sil';
import { viewerCars, carInfo, pkgFlag, PKG_DEFAULT, type ViewerCar, type Trim } from './viewercars';
import { Showroom, VIEW_PRESETS, type Preset, type WheelPose, type LoadState } from './showroom';
import { meshBox } from '../builder_thumbs';
import { isDev, legacyOn } from './dev';
import type { PanelKind } from '../../render/car/hinge';
export { VIEW_PRESETS, type WheelPose };

const VIEWS: [Preset, SilName, string][] = [['front', 'front', '앞'], ['side', 'car', '옆'], ['rear', 'rear', '뒤'], ['top', 'top', '위'], ['cabin', 'steering', '운전석']];
const DAYS: [number, SilName, string][] = [[1, 'sun', '낮'], [0.45, 'dusk', '해질녘'], [0.08, 'moon', '밤']];
const PANELS: [PanelKind, SilName, string][] = [['door', 'door', '문'], ['bonnet', 'bonnet', '보닛'], ['boot', 'boot', '트렁크'], ['hatch', 'boot', '해치']];
/** the data's rows as icons (the row's name the long press's) */
const INFO_ICON: Record<string, SilName> = { 등급: 'trophy', 형식: 'car', '크기 (길이×폭×높이)': 'expand', 축간거리: 'wheel', 무게: 'weight', 엔진: 'engine', 출력: 'power', 토크: 'turbo', 레드라인: 'speed', 구동: 'suspension', 변속기: 'gearbox', '최고 속도 (계산)': 'speed', '0-100 km/h (계산)': 'time', 타이어: 'wheel' };

const CSS = `
.gh-viewer{background:transparent;overflow:hidden}
.gh-viewer .kb-noren{position:absolute;left:0;right:0;top:0}
.gh-vpic{position:absolute;left:64px;right:64px;top:50px;bottom:64px;touch-action:none;cursor:grab}
.gh-vpic:active{cursor:grabbing}
.gh-vleft,.gh-vright{position:absolute;top:58px;display:grid;gap:4px;align-content:start}
.gh-vleft{left:8px}.gh-vright{right:8px}
.gh-vbot{position:absolute;left:50%;bottom:8px;transform:translateX(-50%);display:flex;gap:4px;align-items:center}
.gh-vbot .kb-dots{margin:0 10px}
.gh-vprev,.gh-vnext{position:absolute;top:50%;margin-top:-10px}.gh-vprev{left:64px}.gh-vnext{right:64px}
.gh-vinfo{position:absolute;right:64px;top:58px;bottom:64px;width:250px;overflow-y:auto;background:var(--kb-veil);padding:8px 12px;display:grid;align-content:start;gap:2px}
.gh-vinfo>div{display:grid;grid-template-columns:24px 1fr;gap:10px;align-items:center;min-height:30px;font:600 15px/1.2 var(--kb-num);color:var(--kb-washi)}
.gh-vinfo>div .kb-ic{width:20px;height:20px;opacity:.8}
.gh-vinfo .gh-vdev{font:11px/1.4 var(--kb-body);color:var(--kb-hai);grid-template-columns:1fr}
@media (max-height:430px){.gh-vleft .kb-tile,.gh-vright .kb-tile{width:44px;height:44px}.gh-vleft .kb-ic,.gh-vright .kb-ic{width:24px;height:24px}.gh-vleft,.gh-vright{gap:3px}.gh-vbot .kb-tile{width:44px;height:44px}}
@media (max-width:600px){.gh-vpic{left:0;right:0}.gh-vinfo{left:56px;right:56px;width:auto}}`;

export interface ViewerApi { car: string; preset: Preset; zoom: number; frames: number; spin: boolean; /** the body off: the chassis alone */ bare: boolean; /** the car's model: ready, loading, missing (a package not there) */ state: LoadState;
  select(id: string): void; view(p: Preset): void; panel(kind: PanelKind): void; pose(p: WheelPose | null): void }
export interface ViewerParams { car?: string }

export function viewerScreen(ctx: ShellCtx): Screen<ViewerParams> & { root: HTMLElement; api: ViewerApi } {
  const root = el('section', 'gh-screen gh-viewer'); root.dataset.screen = 'viewer';
  if (!document.getElementById('gh-viewer-css')) { const s = el('style'); s.id = 'gh-viewer-css'; s.textContent = CSS; document.head.append(s); }
  let picEl: HTMLElement = el('div'); const room = new Showroom(ctx, 'studio', () => picEl);
  let cars: ViewerCar[] = [], at = 0, state: LoadState = 'none', idleT = 0;
  let title: HTMLElement, viewBox: HTMLElement, rightBox: HTMLElement, dotsBox: HTMLElement, info: HTMLElement | null = null;
  const pressSet = (box: HTMLElement, id: string) => { for (const b of Array.from(box.querySelectorAll<HTMLElement>('[data-v]'))) b.setAttribute('aria-pressed', String(b.dataset.v === id)); };
  const setPreset = (p: Preset) => { room.view(p); pressSet(viewBox, p); };
  /** the right column for the car now: its panels, the lamps, the body off, its trim */
  function drawRight() { rightBox.textContent = ''; const c = cars[at]; if (!c) return;
    for (const [k, ic, name] of PANELS) { if (!room.has(k)) continue; const b = tile(ic, name, () => { b.setAttribute('aria-pressed', String(room.panel(k))); }, { on: false, size: 's' }); b.dataset.panel = k; rightBox.append(b); }
    const lamp = tile('lamp', '라이트', () => { room.lamps = !room.lamps; lamp.setAttribute('aria-pressed', String(room.lamps)); room.redraw(); }, { on: room.lamps, size: 's' }); rightBox.append(lamp);
    const bare = tile('bare', '차체 끄기', () => { room.bare = !room.bare; bare.setAttribute('aria-pressed', String(room.bare)); }, { on: room.bare, size: 's', id: 'bare' }); rightBox.append(bare);
    if (isDev(ctx.store)) { const m = tile('suspension', '서스펜션 움직임', () => { room.motion = !room.motion; m.setAttribute('aria-pressed', String(room.motion)); room.redraw(); }, { on: room.motion, size: 's' }); rightBox.append(m); }
    if (c.trims) { const t = tile('swap', '트림', () => { const i = c.trims!.findIndex(x => x[0] === room.trim); room.use(c, c.trims![(i + 1) % c.trims!.length]![0] as Trim); }, { size: 's' }); rightBox.append(t); }
    viewBox.querySelector<HTMLElement>('[data-v="cabin"]')!.hidden = !room.cabinOk; }
  function drawInfo() { if (!info) return; info.textContent = ''; const c = cars[at], M = room.M; if (!c || !room.D) return; const box = M ? meshBox(M) : null;
    for (const [k, v] of carInfo(room.D, box ? { l: box[1][0] - box[0][0], w: box[1][1] - box[0][1], h: box[1][2] - box[0][2] } : undefined)) { const ic = INFO_ICON[k]; if (!ic) continue;
      const r = el('div', '', silEl(ic), el('span', '', v)); r.dataset.name = k; info.append(r); }
    if (isDev(ctx.store)) info.append(el('div', 'gh-vdev', M ? `삼각형 주행 ${M.n.toLocaleString()} · 근접 ${(M.close?.n ?? M.n).toLocaleString()}${c.pkg ? ` · 패키지 ${c.pkg}` : ''}` : state)); }
  function show(i: number) { at = (i + cars.length) % cars.length; const c = cars[at]!; title.textContent = c.name; dotsBox.textContent = ''; for (let k = 0; k < cars.length; k++) dotsBox.append(el('i', k === at ? 'kb-on' : '')); room.use(c); }
  room.onMesh = (c, s) => { if (c !== cars[at]) return; state = s; drawRight(); drawInfo(); };
  // ---- the hand on the picture: drag turns, two fingers pinch, the wheel zooms, a double tap resets, a fling changes car ----
  const pts = new Map<number, [number, number]>(); let pinch = 0, tapAt = 0, moved = 0;
  const spread = () => { const [a, b] = [...pts.values()]; return a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0; };
  const hold = () => { room.touching = true; clearTimeout(idleT); idleT = setTimeout(() => { room.touching = false; }, 3000) as unknown as number; };
  function wire(s: HTMLElement) {
    s.addEventListener('pointerdown', e => { s.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); pinch = spread(); hold(); moved = 0;
      if (e.pointerType !== 'mouse' && pts.size === 1) { const now = performance.now(); if (now - tapAt < 320) setPreset('three'); tapAt = now; } });
    s.addEventListener('pointermove', e => { const p = pts.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; hold();
      if (pts.size >= 2) { const d = spread(); if (pinch > 0 && d > 0) room.zoomBy(d / pinch); pinch = d; return; }
      room.drag(dx, dy); moved += Math.abs(dx) + Math.abs(dy); if (moved > 2) tapAt = 0; });
    const up = (e: PointerEvent) => { pts.delete(e.pointerId); pinch = spread(); }; s.addEventListener('pointerup', up); s.addEventListener('pointercancel', up);
    s.addEventListener('wheel', e => { e.preventDefault(); hold(); if (room.preset !== 'cabin') room.zoomBy(e.deltaY > 0 ? 1 / 1.1 : 1.1); }, { passive: false });
    s.addEventListener('dblclick', () => setPreset('three')); }
  function build() { root.textContent = ''; const pk = typeof location === 'undefined' ? null : pkgFlag(location.search); const legacy = legacyOn(ctx.store); cars = viewerCars(ctx.store, { pkg: legacy ? pk : pk ?? PKG_DEFAULT, legacy });
    title = el('h1', 'kb-noren-t'); const infoT = tile('info', '제원', () => { if (info) { info.remove(); info = null; infoT.setAttribute('aria-pressed', 'false'); } else { info = el('aside', 'gh-vinfo'); root.append(info); drawInfo(); infoT.setAttribute('aria-pressed', 'true'); } }, { id: 'info', on: false });
    const bar = noren('', () => ctx.router.back(), { kanji: '見', right: [infoT] }); bar.querySelector('.kb-noren-t')!.replaceWith(title); infoT.classList.add('kb-s');
    picEl = el('div', 'gh-vpic'); wire(picEl);
    viewBox = el('div', 'gh-vleft'); for (const [p, ic, name] of VIEWS) { const b = tile(ic, name, () => setPreset(p), { on: false, size: 's', id: `view-${p}` }); b.dataset.v = p; viewBox.append(b); }
    rightBox = el('div', 'gh-vright');
    const days = el('div', 'gh-vbot'); for (const [d, ic, name] of DAYS) { const b = tile(ic, name, () => { room.day = d; pressSet(days, String(d)); room.redraw(); }, { on: d === room.day, size: 's' }); b.dataset.v = String(d); days.append(b); }
    dotsBox = el('div', 'kb-dots'); days.insertBefore(dotsBox, days.children[1] ?? null); days.append(days.children[1]!); days.prepend(dotsBox);
    const prev = tile('left', '이전', () => show(at - 1), { id: 'prev' }), next = tile('right', '다음', () => show(at + 1), { id: 'next' }); prev.className += ' kb-chev gh-vprev'; next.className += ' kb-chev gh-vnext';
    root.append(picEl, bar, viewBox, rightBox, days, prev, next); }
  const api: ViewerApi = { get car() { return cars[at]?.id ?? ''; }, get preset() { return room.preset; }, get zoom() { return room.cam.zoom; }, get frames() { return room.frames; }, get state() { return state; },
    get spin() { return room.spin; }, set spin(v) { room.spin = v; }, get bare() { return room.bare; }, set bare(v) { room.bare = v; root.querySelector('[data-id="bare"]')?.setAttribute('aria-pressed', String(v)); },
    select(id) { const i = cars.findIndex(x => x.id === id); if (i >= 0) show(i); }, view: setPreset, panel(kind) { root.querySelector<HTMLButtonElement>(`[data-panel="${kind}"]`)?.click(); }, pose(p) { room.held = p; room.redraw(); } };
  return { root, api,
    enter(p) { room.spin = !(ctx.settings.screen.calm || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches)); build(); ctx.layer.append(root); room.start();
      const want = p?.car ?? ctx.recent().id, i = cars.findIndex(c => c.id === want || c.design().id === want); setPreset('three'); show(i >= 0 ? i : 0);
      requestAnimationFrame(() => root.querySelector<HTMLElement>('#back')?.focus({ preventScroll: true })); },
    leave() { clearTimeout(idleT); room.stop(); info = null; root.remove(); } }; }
