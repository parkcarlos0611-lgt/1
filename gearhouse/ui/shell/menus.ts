// The game page's menu screens (docs/systems/101 part 4, laid out anew in the "kanban" language: docs/systems/145
// §4-5): the title with its sign board and three menu bars, the garage (one car full screen in its 3D room, the arrows
// and a swipe from car to car), the test track's and the race's choices, the settings (a rail of icons, a row an icon
// and a control, the names on a long press; the detailed fields in the developers' tab), the about screen and the
// parts' sample sheet. Each is built afresh when it comes on (what it shows is read from the storage then).
import type { Screen } from './router';
import type { ShellCtx } from './ctx';
import { el, button, card, chips, toggle, slider, dialog, toast, download, pickFile, noren, focusables, slotsFig, group, tile, goPlate, menuBar, tate, hanko, rail, srow, steps3, cells10, maru, statCells, dots, confirmStamp, blip } from './ui';
import { silEl, type SilName } from '../kit/sil';
import { STATS, statShare } from '../kit/logic';
import { CAM_VIEWS, CABIN_FOV, type CamView } from '../drivecam';
import { saveSettings, exportAll, importAll, resetAll, loadSettings, DEFAULTS, qualityStep, setQuality, assistStep, setAssist, toCells, fromCells, type Settings } from './settings';
import { ALPHA, VERSION_NAME } from '../../core/version';
import type { Design } from '../../core/design';
import { enabledDesign, stockP959, stockN33, stockN33Pkg, stockE46, stockAE86 } from '../../core/bodies';
import { BODY_NAME, CAR_599, CAR_N33 } from '../../core/names';
import { savedDesigns, saveDesign, deleteDesign, currentDesign, keepCurrent, designJson, parseDesign } from '../../core/designstore';
import { designFigures } from '../../race/design';
import { TRACKS } from '../../race/tracks';
import { SMOKE_SETTINGS } from '../../race/smoke';
import { titleCar } from './titleset';
import { viewerCars, pkgFlag, PKG_DEFAULT, type ViewerCar } from './viewercars';
import { Showroom } from './showroom';
import { paintOf, setPaint, swatches, withPaint } from './paint';
import { isDev, setDev, tapCounter, legacyOn, workshopOn, garageTools } from './dev';
import pbrMeta from '../../assets/textures/pbr/pbr.json';
import groundMeta from '../../assets/textures/ground/ground.json';
import buildMeta from '../../assets/textures/buildings/buildings.json';
import skyMeta from '../../assets/textures/sky/sky.json';
import modelMeta from '../../assets/models/models.json';

export const BASE_NAME: Record<string, string> = { ...BODY_NAME };

const CSS = `
.gh-title{background:linear-gradient(90deg,rgba(18,18,18,.78) 0%,rgba(18,18,18,.35) 34%,rgba(18,18,18,0) 52%);overflow:hidden}
.gh-sign{position:absolute;left:24px;top:0;display:flex;align-items:flex-start;gap:14px}
.gh-board{width:62px;padding:14px 0 16px;background:var(--kb-sumi);display:grid;justify-items:center;gap:4px;border-bottom:6px solid var(--kb-shu)}
.gh-board b{font:38px/1 var(--kb-kan);color:var(--kb-washi);font-weight:400}
.gh-latin{padding-top:22px;display:grid;gap:8px}
.gh-latin h1{font:600 46px/.9 var(--kb-num);letter-spacing:.08em;color:var(--kb-washi);margin:0}
.gh-latin div{display:flex;align-items:center;gap:10px}
.gh-ver{font:600 13px/1 var(--kb-num);letter-spacing:.2em;color:var(--kb-kiiro)}
.gh-tnav{position:absolute;left:24px;bottom:22px;display:grid;gap:6px;justify-items:start}
.gh-tcorner{position:absolute;top:14px;right:14px;display:flex;gap:6px}
@media (max-height:430px){.gh-board{padding:10px 0 12px}.gh-board b{font-size:30px}.gh-latin{padding-top:16px}.gh-latin h1{font-size:40px}.gh-tnav{bottom:16px;gap:5px}.gh-tnav .kb-mi{height:44px}.gh-tnav .kb-mi.kb-main{height:52px}}
@media (max-width:560px){.gh-latin h1{font-size:34px}.gh-tnav{left:16px;right:16px}}
.gh-garage{background:linear-gradient(180deg,rgba(18,18,18,.4) 0%,rgba(18,18,18,0) 22%,rgba(18,18,18,0) 72%,rgba(18,18,18,.55) 100%);overflow:hidden}
.gh-garage .kb-noren{position:absolute;left:0;right:0;top:0}
.gh-gfree{position:absolute;left:70px;right:200px;top:60px;bottom:76px;touch-action:pan-y}
.gh-gprev,.gh-gnext{position:absolute;top:50%;margin-top:-26px}.gh-gprev{left:8px}.gh-gnext{right:186px}
.gh-gstats{position:absolute;right:16px;top:66px;display:grid;gap:9px;padding:12px 12px 12px 10px;background:var(--kb-veil)}
.gh-gtools{position:absolute;left:16px;bottom:14px;display:flex;gap:6px}
.gh-gpaint{position:absolute;left:16px;bottom:76px;display:flex;flex-wrap:wrap;gap:6px;max-width:min(330px,calc(100% - 32px));padding:8px;background:var(--kb-veil)}
.gh-garage .gh-sw{width:30px;height:30px;padding:0;border:2px solid var(--kb-sumi);background:var(--sw);box-shadow:inset 0 -8px 0 rgba(0,0,0,.18);cursor:pointer}
.gh-garage .gh-sw[aria-checked="true"]{outline:3px solid var(--kb-kiiro);outline-offset:1px}
.gh-swf{position:relative}.gh-swf::after{content:'';position:absolute;right:-2px;top:-2px;border:6px solid transparent;border-top-color:var(--kb-shu);border-right-color:var(--kb-shu)}
.gh-garage>.kb-dots{position:absolute;left:50%;bottom:24px;transform:translateX(-50%)}
.gh-garage>.kb-go{position:absolute;right:0;bottom:14px}
.gh-gplus{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%)}
.gh-gmenu{position:fixed;display:flex;gap:6px;z-index:5;transform:translate(-50%,-50%)}
@media (max-width:600px){.gh-gfree{right:16px}.gh-gstats{top:auto;bottom:84px;right:8px}.gh-gnext{right:8px}.gh-garage.gh-painting .gh-gstats{display:none}.gh-gpaint{left:8px;right:8px;max-width:none;justify-content:center}}
.gh-pick .gh-body{position:absolute;left:0;right:0;top:50px;bottom:0;overflow-y:auto;padding:12px 16px 90px;display:grid;gap:12px;align-content:start}
.gh-tracks{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:6px}
.gh-pick .kb-go{position:fixed;right:0;bottom:14px;z-index:3}
.gh-settings{display:flex;background:none}
.gh-spanel{width:min(440px,calc(100% - 64px));background:rgba(18,18,18,.86);color:var(--kb-washi);padding:12px 20px 24px;overflow-y:auto;display:grid;align-content:start;gap:4px}
.gh-shead{display:flex;align-items:center;gap:10px;margin:0 0 4px;height:34px}.gh-shead b{font:22px/1 var(--kb-ko);font-weight:400}.gh-shead .kb-tate{font-size:12px;letter-spacing:.3em}
.gh-picks{display:flex;gap:4px}.gh-picks .kb-tile{background:var(--kb-sumi2)}.gh-picks .kb-tile[aria-pressed="true"]{background:var(--kb-washi)}
.gh-mirror .kb-ic{transform:scaleX(-1)}
.gh-spanel.gh-wide{width:min(760px,calc(100% - 64px))}
.gh-devgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.gh-about .gh-body{position:absolute;left:0;right:0;top:50px;bottom:0;overflow-y:auto;padding:16px;display:grid;gap:12px;align-content:start;max-width:760px;margin:0 auto;font:14px/1.6 var(--kb-body);color:var(--kb-washi)}
.gh-about ul{margin:4px 0 0;padding-left:1.2em;font-size:12px}.gh-about a{color:var(--kb-kiiro);overflow-wrap:anywhere}.gh-about summary{cursor:pointer;font-weight:700}
.gh-kit .gh-body{position:absolute;left:0;right:0;top:50px;bottom:0;overflow-y:auto;padding:16px;display:grid;gap:14px;align-content:start}
.gh-kit .gh-krow{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.gh-kit .gh-icons{display:grid;grid-template-columns:repeat(auto-fill,52px);gap:4px}`;
const css = () => { if (document.getElementById('gh-menus-css')) return; const s = el('style'); s.id = 'gh-menus-css'; s.textContent = CSS; document.head.append(s); };

/** a menu screen: its root built on entering (the backdrop behind, dimmed except on the title), focus on its first item */
function menu(ctx: ShellCtx, id: string, build: (root: HTMLElement) => void, o: { car?: () => Design; leave?: () => void; own?: boolean } = {}): Screen<never> & { root: HTMLElement } {
  const root = el('section', `gh-screen gh-${id}`); root.dataset.screen = id;
  return { root, enter() { css(); root.textContent = ''; build(root); ctx.layer.append(root); if (!o.own) { ctx.backdrop.setDesign((o.car ?? ctx.recent)()); ctx.backdrop.start(); }
      const kid = root.querySelector<HTMLElement>(':scope > *:not(.kb-noren)'); kid?.classList.add('kb-in-u');
      requestAnimationFrame(() => { if (!root.contains(document.activeElement)) (root.querySelector<HTMLElement>('[data-first]') ?? focusables(root)[0])?.focus({ preventScroll: true }); }); },
    leave() { o.leave?.(); root.remove(); } }; }

// ---- the title (docs/systems/145 §4-5 (1)): the sign board 歯車屋 and the Latin name, the stamp 峠 and the version;
// three menu bars at the bottom left (continue on top, in vermilion, only when there is something to go on with; else
// the race is the vermilion one); about and the settings at the top right. Behind, the stock car on a piece of track ----
export function titleScreen(ctx: ShellCtx): Screen<never> {
  return menu(ctx, 'title', root => { const r = ctx.router, last = ctx.last(), c0 = currentDesign(ctx.store), cur = c0 && enabledDesign(c0) ? c0 : null, d = ctx.recent();
    const go = (screen: string, p?: unknown) => () => void r.go(screen, p);
    const legacy = legacyOn(ctx.store) && workshopOn(ctx.store);   // without the old cars or the builder (ui/features.ts workshop) there is no builder to go back to: the drive again with the package car
    const cont = () => { const l = ctx.last(), c1 = currentDesign(ctx.store), des = c1 && enabledDesign(c1) ? c1 : d; void (async () => { await r.go('garage');
      if (!legacy) { if (l?.screen === 'drive') await r.go('drive', { design: d, track: l.track }); return; }
      if (l?.screen === 'builder' || l?.screen === 'drive') await r.go('builder', { design: des });
      if (l?.screen === 'drive') await r.go('drive', { design: des, track: l.track, from: 'builder' }); })(); };
    const goOn = legacy ? !!(last && last.screen !== 'garage') || !!(last && cur) : last?.screen === 'drive';
    const nav = el('nav', 'gh-tnav', goOn ? menuBar('play', '이어하기', '続', cont, { main: true, id: 'continue' }) : null,
      menuBar(goOn ? 'flag' : 'play', '레이스', '競', go('pick', { mode: 'race' }), { main: !goOn, id: 'race' }),
      menuBar('garage', '차고', '車庫', go('garage'), { id: 'garage' }), menuBar('eye', '전시', '見', go('viewer'), { id: 'viewer' }));
    nav.setAttribute('aria-label', '메인 메뉴'); nav.querySelector('button')?.setAttribute('data-first', '');
    const corner = el('div', 'gh-tcorner', tile('info', '정보', go('about'), { id: 'about' }), tile('settings', '설정', go('settings'), { id: 'settings' }));
    const board = el('div', 'gh-board', ...'歯車屋'.split('').map(k => el('b', '', k))); board.setAttribute('aria-hidden', 'true');
    root.append(el('div', 'gh-sign', board, el('div', 'gh-latin', el('h1', '', 'GEARHOUSE'), el('div', '', hanko('峠'), el('span', 'gh-ver', `ALPHA ${ALPHA}`)))), nav, corner); }, { car: () => withPaint(ctx.store, titleCar(legacyOn(ctx.store))) }); }

// ---- the garage (docs/systems/145 §4-5 (2)): one car at a time, the whole screen, in the garage's 3D room
// (ui/shell/garageroom.ts); the arrows and a swipe go from car to car (the stock cars, the package cars, the saved
// designs), the last page an empty floor with "+" (bring a design in from a file). Top: the band with the car's name.
// Right: the car's stats as ten cells. Bottom: the showcase (the engine workshop and the builder too with ui/features.ts workshop),
// the page dots, the main action 走 (the test track with this car). A long press on a saved design: delete, export ----
const ZERO = { min: 2, max: 12, low: true };
export function garageScreen(ctx: ShellCtx): Screen<never> {
  const s = ctx.store; let root: HTMLElement, free: HTMLElement, cars: ViewerCar[] = [], at = 0, menuEl: HTMLElement | null = null, legacy = false, painting = false;
  /** the pages: the cars, and the empty floor with "+" (a design brought in) only with the old cars (ui/features.ts legacyCars) */
  const pages = () => cars.length + (legacy ? 1 : 0);
  const room = new Showroom(ctx, 'garage', () => free);
  const pick = () => cars[at] ?? null;
  const designOf = (c: ViewerCar) => c.design();
  function draw() { menuEl?.remove(); menuEl = null; for (const x of Array.from(root.children)) if (x !== free) x.remove(); const c = pick(), n = pages(); root.classList.toggle('gh-painting', painting && !!c?.factory);
    const title = c?.name ?? '';
    root.append(noren(title, () => ctx.router.back(), { kanji: '車庫', right: [slotsFig(savedDesigns(s).length)] }));
    root.append(Object.assign(tile('left', '이전', () => show(at - 1), { id: 'prev' }), { className: 'kb-press kb-tile kb-chev gh-gprev' }), Object.assign(tile('right', '다음', () => show(at + 1), { id: 'next' }), { className: 'kb-press kb-tile kb-chev gh-gnext' }));
    root.append(dots(n, at));
    if (!c) { root.append(Object.assign(tile('plus', '가져오기', importOne, { id: 'import', size: 'l' }), { className: 'kb-press kb-tile kb-l gh-gplus' })); root.querySelector('#import')?.setAttribute('data-first', ''); return; }
    const D = designOf(c), stats = el('div', 'gh-gstats');
    try { const f = designFigures(D); stats.append(statCells('power', STATS.power.name, statShare(f.hp, STATS.power), `${Math.round(f.hp)} hp`), statCells('weight', STATS.weight.name, 1 - statShare(f.mass, STATS.weight), `${Math.round(f.mass)} kg`),
      statCells('speed', STATS.top.name, statShare(f.topKmh, STATS.top), `${f.topKmh} km/h`), statCells('time', '0-100', statShare(f.zeroTo100, ZERO), `${f.zeroTo100} s`)); } catch { /* a car the race's tables do not hold: no stats */ }
    if (stats.childElementCount) root.append(stats);
    const saved = c.kind === 'saved';
    // the paint: the spray tile opens a row of swatches over the tools (the car's factory colour first); a tap recolours the car in the room and keeps it (ui/shell/paint.ts)
    if (painting && c.factory) { const factory = c.factory().toLowerCase(), own = paintOf(s, D.id), row = el('div', 'gh-gpaint');
      row.setAttribute('role', 'radiogroup'); row.setAttribute('aria-label', '도색');
      for (const w of swatches(factory)) { const on = (own ?? factory) === w.hex, b = el('button', `kb-press gh-sw${w.factory ? ' gh-swf' : ''}`) as HTMLButtonElement; b.type = 'button'; b.style.setProperty('--sw', w.hex); b.dataset.name = w.name; b.setAttribute('aria-label', w.name); b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', String(on));
        b.addEventListener('click', () => { if (on) return; blip('move'); setPaint(s, D.id, w.factory ? null : w.hex); room.use(c); draw(); root.querySelector<HTMLElement>('.gh-sw[aria-checked="true"]')?.focus(); }); row.append(b); }
      root.append(row); }
    root.append(el('div', 'gh-gtools', ...garageTools(workshopOn(s), saved).map(t => t === 'paint' ? tile('spray', '도색', () => { painting = !painting; draw(); if (painting) root.querySelector<HTMLElement>('.gh-sw[aria-checked="true"]')?.focus(); }, { id: 'paint', on: painting })
      : t === 'engine' ? tile('engine', '엔진', () => void ctx.router.go('engine', {}), { id: 'engine' })
      : t === 'builder' ? tile('wrench', '빌더', () => { keepCurrent(s, D); void ctx.router.go('builder', { design: D }); }, { id: 'builder' })
      : tile('eye', '전시', () => void ctx.router.go('viewer', { car: c.id }), { id: 'showcase' }))));
    const go = goPlate('play', '走', '주행', () => { if (saved) keepCurrent(s, D); void ctx.router.go('pick', { mode: 'test', design: D }); }, { id: 'drive' }); go.setAttribute('data-first', ''); root.append(go); }
  function show(i: number) { const n = Math.max(1, pages()); at = ((i % n) + n) % n; const c = pick(); if (c) room.use(c); else room.clear(); draw(); }
  const importOne = () => void pickFile().then(t => { if (t === null) return; const d = parseDesign(t); if (!d) { toast('', { stamp: '✕' }); return; } saveDesign(s, d); toast(d.name, { stamp: '確' }); load(d.id); });
  function load(want?: string) { const pk = typeof location === 'undefined' ? null : pkgFlag(location.search); legacy = legacyOn(s); cars = viewerCars(s, { pkg: legacy ? pk : pk ?? PKG_DEFAULT, legacy });
    const id = want ?? ctx.recent().id, i = cars.findIndex(c => c.id === id || c.design().id === id); show(i >= 0 ? i : 0); }
  /** the long press on a saved design: a pair of tiles under the finger (delete, export) */
  function longMenu(x: number, y: number) { const c = pick(); if (!c || c.kind !== 'saved') return; const D = c.design(); menuEl?.remove();
    menuEl = el('div', 'gh-gmenu', tile('trash', '지우기', () => void confirmStamp('trash', '지우기', { hold: true }).then(ok => { if (!ok) return; deleteDesign(s, D.id); if (currentDesign(s)?.id === D.id) try { s?.removeItem('gearhouse.builder.current.v1'); } catch { /* not kept */ } toast(D.name, { stamp: '消' }); load(); }), { id: 'delete' }),
      tile('export', '내보내기', () => { download(`${D.name.replace(/[^\w가-힣-]+/g, '_') || 'design'}.json`, designJson(D)); menuEl?.remove(); menuEl = null; }, { id: 'export' }));
    menuEl.style.left = `${x}px`; menuEl.style.top = `${y}px`; root.append(menuEl); }
  function wire(f: HTMLElement) { let x0 = 0, y0 = 0, t = 0, on = false;
    f.addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; on = true; room.touching = true; clearTimeout(t); t = setTimeout(() => { if (on) { on = false; longMenu(x0, y0); } }, 600) as unknown as number; menuEl?.remove(); menuEl = null; });
    f.addEventListener('pointermove', e => { if (!on) return; const dx = e.clientX - x0; if (Math.abs(dx) > 10 || Math.abs(e.clientY - y0) > 10) clearTimeout(t);
      if (Math.abs(dx) > 60) { on = false; clearTimeout(t); blip('move'); show(at + (dx < 0 ? 1 : -1)); } });
    const up = () => { on = false; clearTimeout(t); room.touching = false; }; f.addEventListener('pointerup', up); f.addEventListener('pointercancel', up); }
  const m = menu(ctx, 'garage', r => { root = r; free = el('div', 'gh-gfree'); wire(free); root.append(free); room.view('garage'); room.spin = !(ctx.settings.screen.calm || matchMedia('(prefers-reduced-motion: reduce)').matches); room.start(); load(); },
    { own: true, leave: () => { room.stop(); } });
  return m; }

// ---- the test track's and the race's choices ----
/** the 959 as it left the works (its own design, one id: its runs are kept under it), for the test track and the race without a design of one's own */
let p959Own: Design | null = null;
const p959Stock = (): Design => (p959Own ??= stockP959());
/** the N33 as it left the works (docs/systems/117 R4), as the 599's */
let n33Own: Design | null = null;
const n33Stock = (): Design => (n33Own ??= stockN33());
/** the Blender package cars (docs/systems/139 §2-3e): the N33's package on its stock machinery, the E46 M3 on its own */
const PKG_PICK = { n33pkg: stockN33Pkg, e46: stockE46, ae86: stockAE86 } as const, pkgOwn = new Map<string, Design>();
const pkgStock = (k: keyof typeof PKG_PICK): Design => { let d = pkgOwn.get(k); if (!d) pkgOwn.set(k, d = PKG_PICK[k]()); return d; };
/** the mode; the car brought from the garage (else the one last worked on) */
export interface PickParams { mode: 'test' | 'race'; design?: Design }
const TRACK_KEY = 'gearhouse.drive.track';
export function pickScreen(ctx: ShellCtx): Screen<never> {
  let mode: PickParams['mode'] = 'test', brought: Design | undefined;
  const m = menu(ctx, 'pick', root => { const s = ctx.store, d = brought ?? ctx.recent(); let track = (() => { try { return s?.getItem(TRACK_KEY) ?? 'millbrook'; } catch { return 'millbrook'; } })();
    const race = { opp: 3, lineup: legacyOn(s) ? 'p959' : 'pkg', laps: 2 }; let car: 'design' | 'p959' | 'n33' | keyof typeof PKG_PICK = d.id === 'n33pkg' ? 'n33pkg' : d.id === 'e46stock' ? 'e46' : d.id === 'ae86stock' ? 'ae86' : enabledDesign(d) && d.id !== 'p959stock' && d.id !== 'n33stock' ? 'design' : d.id === 'n33stock' ? 'n33' : 'p959';
    const cards = el('div', 'gh-tracks'), drawTracks = () => { cards.textContent = ''; for (const t of TRACKS) { const c = card({ title: t.title, lines: [t.label], selected: t.id === track, onPick: () => { track = t.id; drawTracks(); (cards.querySelector('[aria-pressed="true"]') as HTMLElement | null)?.focus(); } }); c.dataset.id = `track-${t.id}`; cards.append(c); } }; drawTracks();
    // enabled bodies only (docs/systems/113 V0); without the old cars (ui/features.ts legacyCars) the package cars alone
    const legacy = legacyOn(s); if (!legacy && car !== 'e46' && car !== 'ae86') car = 'n33pkg';
    const opts = el('div', 'kb-panel kb-group', chips('차', [...(legacy && car === 'design' ? [['design', d.name] as ['design', string]] : []), ...(legacy ? [['p959', CAR_599], ['n33', `${CAR_N33} (옛)`]] as [typeof car, string][] : []), ['n33pkg', pkgStock('n33pkg').name], ['e46', pkgStock('e46').name], ['ae86', pkgStock('ae86').name]], car, v => { car = v; }));
    if (mode === 'race') opts.append(slider('상대', [1, 7, 1], race.opp, v => { race.opp = v; }, v => `${v}`),
      // the field is the package cars' (race/onemake.ts pkgField; the 599's one-make with the old cars on): nothing to choose
      chips('바퀴', [[1, '1'], [2, '2'], [3, '3'], [4, '4']], race.laps, v => { race.laps = v; }));
    const start = goPlate('play', '走', mode === 'race' ? '레이스 시작' : '주행 시작', () => { try { s?.setItem(TRACK_KEY, track); } catch { /* not kept */ }
      void ctx.router.go('drive', { design: withPaint(s, car === 'design' ? d : car === 'n33' ? n33Stock() : car === 'n33pkg' || car === 'e46' || car === 'ae86' ? pkgStock(car) : p959Stock()), track, race: mode === 'race' ? { ...race } : undefined, from: 'pick' }); }, { id: 'start' });
    root.append(noren(mode === 'race' ? '레이스' : '시험장', () => ctx.router.back(), { kanji: mode === 'race' ? '競' : '走' }), el('div', 'gh-body', cards, opts), start);
    (cards.querySelector('[aria-pressed="true"]') as HTMLElement | null)?.setAttribute('data-first', ''); });
  return { ...m, enter(p: PickParams, how) { if (how !== 'back') { mode = p?.mode ?? 'test'; brought = p?.design; } return m.enter(p as never, how); } }; }

// ---- the settings (docs/systems/145 §5): the rail of icons (screen, sound, controls, camera, save; the developers'
// wrench in the developers' mode), the panel over the left of the screen, the scene to its right showing what a
// change does. A row: an icon and its control (three steps, ten cells, maru/batsu, pictures to pick); the row's name
// on a long press. The 47 detailed fields gather under two bundles (quality, assists) and the developers' tab ----
/** picture tiles, one pressed */
function picks<T extends string>(name: string, opts: [T, SilName, string, string?][], value: T, onChange: (v: T) => void): HTMLElement {
  const box = el('div', 'gh-picks'); box.setAttribute('role', 'radiogroup'); box.setAttribute('aria-label', name);
  const set = (v: T) => { for (const b of Array.from(box.children) as HTMLElement[]) b.setAttribute('aria-pressed', String(b.dataset.v === v)); };
  for (const [v, ic, n, cls] of opts) { const b = tile(ic, n, () => { set(v); onChange(v); }, { size: 's' }); b.dataset.v = v; if (cls) b.classList.add(cls); box.append(b); } set(value); return box; }
const CAM_ICON: Record<CamView, [SilName, string]> = { far: ['car', '멀리'], near: ['rear', '가까이'], hood: ['bonnet', '보닛'], cabin: ['steering', '운전석'], cine: ['camera', '중계'], top: ['top', '위'] };
export function settingsScreen(ctx: ShellCtx): Screen<never> {
  return menu(ctx, 'settings', root => { const S = (): Settings => ctx.settings, set = (f: (s: Settings) => void) => { f(ctx.settings); ctx.changed(); };
    const coarse = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches, dev = isDev(ctx.store);
    const panel = el('section', 'gh-spanel'), head = (word: string, kan: string) => el('div', 'gh-shead', el('b', '', word), tate(kan));
    const panes: Record<string, () => HTMLElement[]> = {
      screen: () => [srow('sparkle', '품질', steps3('품질', qualityStep(S()), v => set(s => setQuality(s, v)))),
        srow('pen', '선 굵기', steps3('선 굵기', ['thin', 'normal', 'bold'].indexOf(S().graphics.lineWeight), v => set(s => { s.graphics.lineWeight = (['thin', 'normal', 'bold'] as const)[v]!; }))),
        srow('cloud', '연기', steps3('연기', S().graphics.smoke === 'off' ? 0 : S().graphics.smokeSize === 'big' ? 2 : 1, v => set(s => { if (v === 0) s.graphics.smoke = 'off'; else { s.graphics.smoke = qualityStep(s) === 0 ? 'low' : 'normal'; s.graphics.smokeSize = v === 2 ? 'big' : 'normal'; } }))),
        srow('wind', '속도 효과', maru('속도 효과', S().graphics.speedFx !== 'off', v => set(s => { s.graphics.speedFx = v ? 'mid' : 'off'; })))],
      sound: () => [srow('engine', '주행 소리', cells10('주행 소리', S().sound.on ? Math.round(S().sound.volume * 10) : 0, v => set(s => { s.sound.on = v > 0; if (v > 0) s.sound.volume = v / 10; }))),
        srow('wheel', '효과음', cells10('효과음', Math.round(S().sound.fx * 10), v => set(s => { s.sound.fx = v / 10; }))),
        srow('note', '배경 음악', cells10('배경 음악', S().sound.music ? Math.round(S().sound.musicVolume * 10) : 0, v => set(s => { s.sound.music = v > 0; if (v > 0) s.sound.musicVolume = v / 10; }))),   // docs/systems/154 §3
        srow('speaker', '메뉴 소리', maru('메뉴 소리', S().sound.ui, v => set(s => { s.sound.ui = v; })))],
      controls: () => [srow('pad', '화면 버튼', picks('화면 버튼', [['on', 'pad', '화면 버튼'], ['off', 'keys', '키보드']], S().controls.touch === 'auto' ? (coarse ? 'on' : 'off') : S().controls.touch, v => set(s => { s.controls.touch = v; }))),
        srow('expand', '버튼 크기', cells10('버튼 크기', toCells(S().controls.hudSize, 0.7, 1.4), v => set(s => { s.controls.hudSize = Math.round(fromCells(v, 0.7, 1.4) * 100) / 100; }), String)),
        srow('contrast', '불투명도', cells10('불투명도', toCells(S().controls.hudAlpha, 0.35, 1), v => set(s => { s.controls.hudAlpha = Math.round(fromCells(v, 0.35, 1) * 100) / 100; }), String)),
        srow('hand', '왼손', picks('왼손', [['r', 'hand', '오른손'], ['l', 'hand', '왼손', 'gh-mirror']], S().controls.leftHand ? 'l' : 'r', v => set(s => { s.controls.leftHand = v === 'l'; }))),
        srow('gearbox', '변속', picks('변속', [['lever', 'gearbox', '레버'], ['buttons', 'plus', '버튼']], S().controls.shifter, v => set(s => { s.controls.shifter = v; }))),
        srow('shield', '보조', steps3('보조', assistStep(S()) === null ? null : 2 - assistStep(S())!, v => set(s => setAssist(s, 2 - v)))),
        srow('vibrate', '진동', maru('진동', S().controls.vibrate, v => set(s => { s.controls.vibrate = v; }))),
        srow('wheel', '점검 창', maru('점검 창', S().controls.inspector === 'on' || (S().controls.inspector === 'auto' && dev), v => set(s => { s.controls.inspector = v ? 'on' : 'off'; }))),
        srow('wheel', '핸들 회전', picks('핸들 회전', [['car', 'wheel', '차 기본'], ['540', 'wheel', '540°'], ['720', 'wheel', '720°'], ['1080', 'wheel', '1080°']], S().controls.wheelLock, v => set(s => { s.controls.wheelLock = v; })))],
      camera: () => [srow('camera', '시점', picks('시점', CAM_VIEWS.map(c => [c.id, ...CAM_ICON[c.id]] as [CamView, SilName, string]), S().camera.view, v => set(s => { s.camera.view = v; }))),
        srow('vibrate', '흔들림', steps3('흔들림', ['off', 'weak', 'mid'].indexOf(S().camera.shake), v => set(s => { s.camera.shake = (['off', 'weak', 'mid'] as const)[v]!; }))),
        srow('fov', '시야', cells10('시야', toCells(S().camera.fov, CABIN_FOV.min, CABIN_FOV.max), v => set(s => { s.camera.fov = Math.round(fromCells(v, CABIN_FOV.min, CABIN_FOV.max)); }), v => `${Math.round(fromCells(v, CABIN_FOV.min, CABIN_FOV.max))}°`))],
      save: () => [srow('export', '내보내기', tile('export', '내보내기', () => { const t = exportAll(ctx.store); if (t === null) { toast('', { stamp: '✕' }); return; } download(`gearhouse_save_${new Date().toISOString().slice(0, 10)}.json`, t); toast('', { stamp: '保' }); }, { id: 'export' })),
        srow('import', '가져오기', tile('import', '가져오기', () => void pickFile().then(t => { if (t === null) return; const n = importAll(ctx.store, t); if (n === null) { toast('', { stamp: '✕' }); return; } Object.assign(ctx.settings, loadSettings(ctx.store)); ctx.changed(); toast(String(n), { stamp: '確' }); show('save'); }), { id: 'import' })),
        srow('trash', '초기화', tile('trash', '초기화', () => void confirmStamp('trash', '초기화', { hold: true }).then(ok => { if (!ok) return; const n = resetAll(ctx.store); Object.assign(ctx.settings, structuredClone(DEFAULTS)); saveSettings(ctx.store, ctx.settings); ctx.changed(); toast(String(n), { stamp: '消' }); show('save'); }), { id: 'reset' }))],
      dev: () => devPane(ctx, set) };
    const NAMES: Record<string, [string, string]> = { screen: ['화면', '視'], sound: ['소리', '音'], controls: ['조작', '操作'], camera: ['카메라', '視点'], save: ['저장', '保存'], dev: ['개발', '開発'] };
    const show = (id: string) => { panel.textContent = ''; panel.classList.toggle('gh-wide', id === 'dev'); const [w, k] = NAMES[id]!; panel.append(head(w, k), ...panes[id]!()); r.select(id); };
    const r = rail([{ id: 'screen', icon: 'monitor', name: '화면' }, { id: 'sound', icon: 'speaker', name: '소리' }, { id: 'controls', icon: 'hand', name: '조작' }, { id: 'camera', icon: 'camera', name: '카메라' }, { id: 'save', icon: 'disk', name: '저장' },
      ...(dev ? [{ id: 'dev', icon: 'wrench' as SilName, name: '개발' }] : [])], show, { back: () => ctx.router.back() });
    root.append(r.el, panel); show('screen'); r.el.querySelector('[role="tab"]')?.setAttribute('data-first', ''); }); }

/** the developers' tab: every detailed field as before, as a plain form (docs/systems/145 §5: not made to look like the rest) */
function devPane(ctx: ShellCtx, set: (f: (s: Settings) => void) => void): HTMLElement[] { const S = ctx.settings;
  return [el('div', 'gh-devgrid',
    group('화풍', 'spray', toggle('실시간 렌더러', S.graphics.live, v => set(s => { s.graphics.live = v; })),
      chips('조명·재질', [['drift', '드리프트'], ['toon', '툰'], ['baked', '단계 조명']], S.graphics.look, v => set(s => { s.graphics.look = v; })),
      chips('차체 음영', [['band', '세 톤'], ['soft', '부드럽게'], ['toon', '툰 두 톤']], S.graphics.paintShade, v => set(s => { s.graphics.paintShade = v; })),
      chips('차 화풍', [['frl', 'FRL'], ['base', '이전']], S.graphics.carLook, v => set(s => { s.graphics.carLook = v; })),   /* docs/systems/143 §8; takes effect when the car is next loaded */
      chips('안쪽선', [['tone', '명암'], ['ink', '잉크']], S.graphics.innerLines, v => set(s => { s.graphics.innerLines = v; })),
      chips('유리 반사', [['off', '끔'], ['weak', '약함'], ['mid', '보통']], S.graphics.glassRefl, v => set(s => { s.graphics.glassRefl = v; })),
      chips('연기 품질', [...SMOKE_SETTINGS], S.graphics.smoke, v => set(s => { s.graphics.smoke = v; })),
      chips('속도 효과', [['off', '끔'], ['weak', '약하게'], ['mid', '보통']], S.graphics.speedFx, v => set(s => { s.graphics.speedFx = v; })),
      chips('모션 블러', [['off', '끔'], ['weak', '약하게'], ['mid', '보통']], S.graphics.blur, v => set(s => { s.graphics.blur = v; })),
      toggle('계기판 야간 조명', S.graphics.dashGlow, v => set(s => { s.graphics.dashGlow = v; })), toggle('FXAA', S.graphics.fxaa, v => set(s => { s.graphics.fxaa = v; })),
      chips('렌더 등급', [['auto', '자동'], ['high', '높음'], ['low', '낮음']], S.graphics.tier, v => set(s => { s.graphics.tier = v; })),
      toggle('사진 콘크리트', S.graphics.photoGround, v => set(s => { s.graphics.photoGround = v; })), toggle('HDRI 하늘', S.graphics.hdri, v => set(s => { s.graphics.hdri = v; })),
      chips('풍경 밀도', [['low', '낮음'], ['mid', '보통'], ['high', '높음']], S.graphics.scenery, v => set(s => { s.graphics.scenery = v; }))),
    group('조작', 'steering', chips('화면 버튼', [['auto', '자동'], ['on', '항상'], ['off', '끄기']], S.controls.touch, v => set(s => { s.controls.touch = v; })),
      toggle('자동 변속', S.controls.auto, v => set(s => { s.controls.auto = v; })), toggle('트랙션 보조', S.controls.tcs, v => set(s => { s.controls.tcs = v; })),
      toggle('진행 방향 조향', S.controls.pathSteer, v => set(s => { s.controls.pathSteer = v; })), toggle('카운터스티어 보조', S.controls.assist, v => set(s => { s.controls.assist = v; })), toggle('가속 게이지', S.controls.progressive, v => set(s => { s.controls.progressive = v; })),
      chips('가이드라인', [['auto', '난이도'], ['off', '끔'], ['markers', '제동점'], ['full', '전체']], S.controls.guide, v => set(s => { s.controls.guide = v; })),
      chips('시동', [['direct', '직접'], ['auto', '자동']], S.controls.ignition, v => set(s => { s.controls.ignition = v; })), toggle('시동 꺼짐', S.controls.stall, v => set(s => { s.controls.stall = v; }))),
    group('카메라·화면', 'camera', chips('머리 움직임', [['off', '끔'], ['subtle', '아주 약하게'], ['weak', '약하게'], ['normal', '보통']], S.camera.head, v => set(s => { s.camera.head = v; })),
      toggle('운전석 핸들 그림', S.camera.hudWheel, v => set(s => { s.camera.hudWheel = v; })), slider('운전석 시야', [CABIN_FOV.min, CABIN_FOV.max, 1], S.camera.fov, v => set(s => { s.camera.fov = v; }), v => `${Math.round(v)}°`),
      chips('빌더·주행 밝기', [['auto', '기기'], ['light', '밝게'], ['dark', '어둡게']], S.screen.theme, v => set(s => { s.screen.theme = v; })), toggle('움직임 줄이기', S.screen.calm, v => set(s => { s.screen.calm = v; })),
      button('전체화면', () => { const e = document.documentElement; if (document.fullscreenElement) void document.exitFullscreen().catch(() => {}); else void e.requestFullscreen?.().catch(() => {}); }, { icon: 'expand' })),
    group('샌드박스', 'wrench', toggle('연도 제한', S.sandbox.eraLimit, v => set(s => { s.sandbox.eraLimit = v; })), toggle('시대 잠금 풀기', S.sandbox.eraOpen, v => set(s => { s.sandbox.eraOpen = v; })),
      chips('주행 물리', [['kinematic', '기구학'], ['old', '옛 물리']], S.sandbox.physics, v => set(s => { s.sandbox.physics = v; })),
      button('디자인 견본', () => void ctx.router.go('kit'), { icon: 'spray', id: 'kit' }), button('개발 모드 끄기', () => { setDev(ctx.store, false); void ctx.router.back(); }, { icon: 'close' })))]; }

// ---- about: the sign, the version stamp (tapped seven times: the developers' mode), where the fonts and pictures come from ----
type Src = { source?: string; authors?: string[]; license?: string; name?: string; layer?: string; id?: string };
export function aboutScreen(ctx: ShellCtx): Screen<never> {
  return menu(ctx, 'about', root => { const ul = (items: (string | HTMLElement)[]) => el('ul', '', ...items.map(i => el('li', '', i)));
    const src = (title: string, list: Src[]) => el('details', '', el('summary', '', `${title} (${list.length})`), ul(list.map(x => { const a = el('a', '', (x.source ?? '').replace('https://polyhaven.com/a/', '')); a.href = x.source ?? '#'; a.target = '_blank'; a.rel = 'noopener';
      return el('span', '', a, ` — ${(x.authors ?? []).join(', ')}${x.license ? ` · ${x.license}` : ''}`); })));
    const P = pbrMeta as { layers: Src[] }, G = groundMeta as { layers: Src[] }, B = buildMeta as { layers: Src[] }, K = skyMeta as Src, M = modelMeta as { models: Src[] };
    const taps = tapCounter(), ver = el('button', 'kb-press gh-verbtn', hanko('峠'), el('span', 'gh-ver', `ALPHA ${ALPHA}`)); ver.type = 'button'; ver.dataset.id = 'version'; ver.setAttribute('aria-label', VERSION_NAME); ver.style.cssText = 'display:inline-flex;gap:10px;align-items:center;background:none;justify-self:start';
    ver.addEventListener('click', () => { if (!taps()) return; const on = !isDev(ctx.store); setDev(ctx.store, on); toast(on ? '開発' : '', { stamp: on ? '開' : '止' }); });
    root.append(noren('정보', () => ctx.router.back()), el('div', 'gh-body', el('div', '', el('h2', 'kb-num', 'GEARHOUSE'), ver),
      el('p', '', '글꼴: Dela Gothic One, Black Han Sans, Oswald, Shippori Mincho B1, Noto Sans KR (SIL Open Font License 1.1, Google Fonts). 사진 재질, 하늘, 소품 모델: Poly Haven (CC0).'),
      src('차 재질 텍스처', P.layers), src('트랙 노면 재질', G.layers), src('건물 재질', B.layers), src('하늘 (HDRI)', [K]), src('소품 모델', M.models))); }); }

// ---- the parts' sample sheet (docs/systems/145 §4-4; the developers' mode, from the settings) ----
export function kitScreen(ctx: ShellCtx): Screen<never> {
  return menu(ctx, 'kit', root => { const row = (...k: HTMLElement[]) => el('div', 'gh-krow', ...k);
    const icons = el('div', 'gh-icons'); import('../kit/sil').then(({ SIL_NAMES }) => { for (const n of SIL_NAMES) icons.append(tile(n, n, () => {}, {})); });
    root.append(noren('견본', () => ctx.router.back()), el('div', 'gh-body',
      row(goPlate('play', '走', '주행', () => {}), menuBar('play', '레이스', '競', () => {}, { main: true }), menuBar('garage', '차고', '車庫', () => {})),
      row(tile('settings', '설정', () => {}), tile('eye', '전시', () => {}, { on: true }), tile('lock', '잠김', () => {}, { disabled: true }), hanko('優'), hanko('勝', true)),
      row(steps3('품질', 1, () => {}), cells10('음량', 6, () => {}), maru('켜기', true, () => {}), maru('끄기', false, () => {})),
      row(statCells('power', '출력', 0.62, '442 hp', 0.1), statCells('weight', '무게', 0.45), dots(5, 1)),
      row(button('토스트', () => toast('1:02.10 −0.42', { stamp: '速' })), button('확인', () => void confirmStamp('trash', '지우기', { hold: true })), button('대화', () => void dialog('대화', ['개발용 대화 상자'], [['ok', '확인', { kind: 'main' }]]))),
      icons, el('p', 'kb-note', '길게 누르면 이름표', silEl('info')))); }); }
