// The game page's two working screens (docs/systems/101 part 3-4): the parts builder and the drive, their own pages
// (ui/builder3d.ts, ui/drive.ts) mounted once on the shared renderer and shown again as they were left; the builder's
// test drive goes to the drive screen with the design and comes back to the builder at the same step. The drive gets a
// pause menu (Esc, or its pause tile) with the adjustments made while driving (the camera, the dampers); the drive's
// state is plain fields set from the game's settings (ui/drivefields.ts), shown as a debug panel in the developers' mode. A race's end goes to its
// results (a first version: U2 makes them a screen of their own with the car's picture).
import type { Screen, Move } from './router';
import type { ShellCtx } from './ctx';
import { PageScreen } from './stage';
import { el, button, toast, tile, menuBar, goPlate, hanko, steps3, chips, toggle } from './ui';
import { silEl, type SilName } from '../kit/sil';
import { isDev, legacyOn, workshopOn } from './dev';
import { withPaint } from './paint';
import { mountBuilder, type BuilderApi } from '../builder3d';
import { mountDrive, type DriveApi } from '../drive';
import builderPage from '../builder3d.page.html';
import drivePage from '../drive.page.html';
import type { Design } from '../../core/design';
import { savedDesigns, saveDesign } from '../../core/designstore';
import { enabledDesign, stockP959, PKG_STOCK } from '../../core/bodies';
import { withEngine } from '../../core/engines';
import { preloadPkg, pkgShown } from '../../render/car/pkg';
import { lapTimes } from '../../race/race';
import { trackDef } from '../../race/tracks';
import { GLASS_REFL, MOTION_BLUR, type Settings } from './settings';
import { SPEED_FX } from '../../render/live/trails';
import { CAM_VIEWS, type CamView } from '../drivecam';

const LOOK_B: Record<Settings['graphics']['look'], string> = { pbr: '2', toon: '3', stepped: '0', baked: '0', drift: '4' };
/** a page field set as a person would (its own listeners told), only when it differs; the drive's fields through its api */
function setField(root: ParentNode | DriveApi, id: string, v: boolean | string | number) { if ('set' in root) { root.set(id, v); return; } const f = root.querySelector<HTMLInputElement | HTMLSelectElement>(`#${id}`); if (!f || f.disabled) return;
  if (f instanceof HTMLInputElement && f.type === 'checkbox') { if (f.checked === v) return; f.checked = !!v; f.dispatchEvent(new Event('change')); return; }
  if (f.value === String(v)) return; f.value = String(v); f.dispatchEvent(new Event(f instanceof HTMLInputElement && f.type === 'range' ? 'input' : 'change')); }
const nextFrame = () => new Promise<void>(r => requestAnimationFrame(() => setTimeout(r, 0)));

// ---- the builder ----
export interface BuilderParams { design?: Design }
export function builderScreen(ctx: ShellCtx): Screen<BuilderParams> & { readonly api: BuilderApi | null } {
  let page: PageScreen | null = null, api: BuilderApi | null = null;
  return { get api() { return api; },
    enter(p, how) { ctx.backdrop.stop(); page ??= new PageScreen('builder', builderPage, { dropCanvas: !!ctx.stage.L }); ctx.stage.use('builder', true); page.show(ctx.pages);
      if (!api) { api = mountBuilder({ root: page.root, renderer: ctx.stage.L, design: p?.design, glassRefl: () => GLASS_REFL[ctx.settings.graphics.glassRefl], onTestDrive: d => void ctx.router.go('drive', { design: d, from: 'builder' }),
          // step ②: the engine designer with this car's engine, handed back to the car here
          onEngineShop: d => void ctx.router.go('engine', { design: d, onApply: (e: Design['engine']) => { if (api) api.use(withEngine(api.design, e)); } }) });
        // the way back to the garage, at the bar's start
        page.root.querySelector('.top')?.prepend(button('차고', () => ctx.router.back(), { icon: 'back' })); }
      else api.enter(how === 'back' ? undefined : p?.design);
      setField(page.root, 'look', LOOK_B[ctx.settings.graphics.look]); document.title = `GEARHOUSE · 차 빌더 · ${api.design.name}`; ctx.keepLast({ screen: 'builder', design: api.design.id }); },
    leave() { if (api) { api.leave(); const d = api.design; if (savedDesigns(ctx.store).some(x => x.id === d.id)) saveDesign(ctx.store, d); }   // a saved design kept as it was left (자동 저장)
      page?.hide(); } }; }

// ---- the drive ----
export interface DriveParams { design?: Design | null; track?: string; race?: { opp?: number; lineup?: string; laps?: number }; from?: 'builder' | 'pick' }
export interface ResultRow { pos: number; name: string; best: number; total: number; me: boolean }
let restartAsked = false;
export function driveScreen(ctx: ShellCtx): Screen<DriveParams> & { readonly api: DriveApi | null; apply(): void } {
  let page: PageScreen | null = null, api: DriveApi | null = null, params: DriveParams = {}, pause: HTMLElement | null = null, menuOn = false, poll = 0, raceSeen: unknown = null;
  const R = () => page!.root;
  /** the game's settings put on the drive's state (ui/drivefields.ts: plain fields, set as a person would) */
  const apply = () => { if (!page || !api) return; const s = ctx.settings, r = api; setField(r, 'live', s.graphics.live); setField(r, 'look', s.graphics.look); setField(r, 'photoGround', s.graphics.photoGround); setField(r, 'hdri', s.graphics.hdri); setField(r, 'blur', s.graphics.blur !== 'off'); setField(r, 'glassRefl', s.graphics.glassRefl); setField(r, 'smokeQ', s.graphics.smoke); setField(r, 'smokeSize', s.graphics.smokeSize);
    setField(r, 'touch', s.controls.touch === 'auto' ? matchMedia('(pointer: coarse)').matches : s.controls.touch === 'on'); setField(r, 'auto', s.controls.auto); setField(r, 'tcs', s.controls.tcs); setField(r, 'assist', s.controls.assist); setField(r, 'pathSteer', s.controls.pathSteer); setField(r, 'progressive', s.controls.progressive); setField(r, 'ignition', s.controls.ignition); setField(r, 'stall', s.controls.stall); setField(r, 'guide', s.controls.guide);
    setField(r, 'hudSize', s.controls.hudSize); setField(r, 'hudAlpha', s.controls.hudAlpha); setField(r, 'hudLeft', s.controls.leftHand); setField(r, 'shifter', s.controls.shifter);   // docs/systems/110 G3
    setField(r, 'vol', s.sound.volume); setField(r, 'fxvol', s.sound.fx); setField(r, 'sound', s.sound.on); setField(r, 'wheellock', s.controls.wheelLock); if (api) { api.camera = s.camera.view; api.speedFx = SPEED_FX[s.graphics.speedFx]; api.cabinFov = s.camera.fov; api.headMove = s.camera.head; api.cabinHudWheel = s.camera.hudWheel; api.motionBlur = MOTION_BLUR[s.graphics.blur]; api.shake = s.camera.shake; api.vibrate = s.controls.vibrate; api.inspector = s.controls.inspector === 'on' || (s.controls.inspector === 'auto' && isDev(ctx.store)); } };
  /** the drive's page in the game (docs/systems/145 U4): the minimal HUD; its state plain fields set from the game's
   *  settings (apply); the debug panel only in the developers' mode (mountDrive's `panel`). The pause tile at the top right */
  const shellize = (r: HTMLElement) => { css(); const pb = tile('pause', '일시정지', () => openPause(), { id: 'gh-pausebtn' }); pb.classList.add('gh-pausebtn'); r.querySelector('.screen')?.append(pb); };
  // ---- the pause menu ----
  const toDesign = () => { if (!ctx.router.backTo('builder')) void ctx.router.go('builder', { design: params.design ?? undefined }); };
  const openPause = () => { if (!api || menuOn) return; css(); api.pause(); api.drawer(false); menuOn = true; buildPause(); };
  const closePause = () => { if (!menuOn) return; menuOn = false; pause?.remove(); pause = null; api?.resume(); (document.activeElement as HTMLElement | null)?.blur(); };
  const CAMS: Record<CamView, [SilName, string]> = { far: ['car', '멀리'], near: ['rear', '가까이'], hood: ['bonnet', '보닛'], cabin: ['steering', '운전석'], cine: ['camera', '중계'], top: ['top', '위'] };
  const buildPause = () => { pause?.remove(); const r = api!, f = (id: string) => r.get(id);
    // docs/systems/145 §4-5 (6): the scene stays in sight under a veil; the menu bars at the left, the views at the right
    const nav = el('nav', 'gh-pmenu', menuBar('play', '계속', '続', closePause, { main: true, id: 'gh-resume' }), menuBar('retry', '다시', '再', () => { closePause(); api!.restart(); }, { id: 'restart' }),
      menuBar('garage', '차고', '車庫', () => void ctx.router.reset('title').then(() => ctx.router.go('garage')), { id: 'garage' }),
      menuBar('settings', '설정', '設定', () => void ctx.router.go('settings'), { id: 'settings' }), menuBar('home', '타이틀', '歯車屋', () => void ctx.router.reset('title'), { id: 'title' }));
    const cams = el('div', 'gh-pcams'); for (const c of CAM_VIEWS.filter(c => api!.cameras.includes(c.id))) { const [ic, name] = CAMS[c.id], b = tile(ic, name, () => { api!.camera = c.id; for (const x of Array.from(cams.children)) x.setAttribute('aria-pressed', String(x === b)); }, { on: api!.camera === c.id, size: 's' }); cams.append(b); }
    const side = el('div', 'gh-pside', cams);
    if (isDev(ctx.store)) side.append(chips('댐퍼', [['sport', '스포츠'], ['comfort', '컴포트']], String(f('damper')), v => setField(r, 'damper', v)), toggle('시험 운전자', !!f('pilot'), v => setField(r, 'pilot', v)), el('p', 'kb-note', api!.engine));
    else side.append(steps3('댐퍼', f('damper') === 'comfort' ? 0 : 2, v => setField(r, 'damper', v === 0 ? 'comfort' : 'sport')));
    pause = el('div', 'gh-pause', nav, side); pause.setAttribute('role', 'dialog'); pause.setAttribute('aria-label', '일시정지'); pause.addEventListener('click', e => { if (e.target === pause) closePause(); });
    ctx.over.append(pause); requestAnimationFrame(() => pause?.querySelector<HTMLElement>('#gh-resume')?.focus()); };
  /** a race's end: its results shown on their own screen */
  const watch = () => { clearInterval(poll); poll = setInterval(() => { const race = api?.raceNow; if (!race?.done || race === raceSeen || menuOn) return; raceSeen = race;
    const ord = race.order(), rows: ResultRow[] = ord.map((e, i) => { const laps = lapTimes(e); return { pos: i + 1, name: e.name, best: laps.length ? Math.min(...laps) : 0, total: e.finish ? e.finish - e.start : 0, me: e === race.player }; });
    toast('', { stamp: '止' }); setTimeout(() => void ctx.router.go('results', { rows, track: trackDef(api!.track).title, laps: race.laps }), 1200); }, 400) as unknown as number; };
  return { get api() { return api; }, apply() { if (api) apply(); },
    async enter(p, how: Move) { ctx.backdrop.stop(); page ??= new PageScreen('drive', drivePage); ctx.stage.use('drive', false); page.show(ctx.pages); if (how !== 'back') params = p ?? {};
      const legacy = legacyOn(ctx.store), stock = () => withPaint(ctx.store, legacy ? stockP959() : PKG_STOCK[0]!());
      // an old body is never driven (docs/systems/113 V0); without the old cars (ui/features.ts legacyCars) a package car only
      if (!params.design || !enabledDesign(params.design) || (!legacy && !params.design.pkg)) params = { ...params, design: stock() };
      // a Blender package car (docs/systems/139 §2-3e): its package fetched before the drive builds it (pkg/<id>/ beside the page)
      const pk = params.design?.pkg; if (pk && !pkgShown(pk)) { ctx.loading(true, '차 꾸러미를 불러오는 중', 0.1); const D = await preloadPkg(pk); ctx.loading(false);
        if (!D) { toast('차 꾸러미를 찾지 못해 순정 차로 달립니다'); params = { ...params, design: stockP959() }; } }
      // a race's field is the package cars (race/onemake.ts pkgField): both packages fetched before it starts
      if (params.race && !legacy) { const want = PKG_STOCK.map(f => f().pkg!).filter(k => !pkgShown(k)); if (want.length) { ctx.loading(true, '상대 차를 불러오는 중', 0.15); await Promise.all(want.map(k => preloadPkg(k))); ctx.loading(false); } }
      document.title = `GEARHOUSE · 시험 주행${params.design ? ` · ${params.design.name}` : ''}`;
      if (!api) { ctx.loading(true, '트랙을 준비하는 중', 0.2); await nextFrame();
        api = mountDrive({ root: page.root, renderer: ctx.stage.L, design: params.design ?? null, oneMake: true, field: legacy ? 'p959' : 'pkg', panel: isDev(ctx.store), onDesign: workshopOn(ctx.store) ? toDesign : undefined, camera: ctx.settings.camera.view,
          onCamera: v => { if (ctx.settings.camera.view !== v) { ctx.settings.camera.view = v; ctx.changed(); } } }); shellize(page.root); apply(); ctx.loading(true, '트랙 재질과 소품을 불러오는 중', 0.6);
        await Promise.race([api.ready, new Promise(r => setTimeout(r, 20000))]); ctx.loading(false);
        if (params.track) api.setTrack(params.track); if (params.race) api.race(params.race); }
      else if (how !== 'back') { menuOn = false; pause?.remove(); pause = null; api.useDesign(params.design ?? null); if (params.track) api.setTrack(params.track); if (params.race) api.race(params.race); apply(); api.resume(); }
      else { apply(); if (restartAsked) { restartAsked = false; menuOn = false; pause?.remove(); pause = null; api.restart(); api.resume(); } else if (menuOn) buildPause(); else api.resume(); }
      watch(); ctx.keepLast({ screen: 'drive', design: params.design?.id, track: api.track }); },
    leave() { clearInterval(poll); api?.pause(); pause?.remove(); page?.hide(); },
    /** Esc and the phone's back: the drawer closed first, else the pause menu on and off */
    back() { if (!api) return false; if (api.drawerOpen) { api.drawer(false); return true; } if (menuOn) closePause(); else openPause(); return true; } }; }

// ---- the race's results (docs/systems/145 §4-5 (7)): the stamp 優勝 for a win, my place in big figures, the best lap
// and the total with their icons; the order in rows 32 px high (all of it inside a phone's 390 px), my row in washi,
// the fastest lap in kiiro; the garage and the title as tiles, again as the main action ----
export interface ResultParams { rows: ResultRow[]; track: string; laps: number }
const fmt = (t: number) => t > 0 ? `${Math.floor(t / 60)}:${(t % 60).toFixed(2).padStart(5, '0')}` : '-';
/** a row's gap to the winner: the winner's own a dash, one not finished a dash */
export const gapText = (r: ResultRow, win: ResultRow | undefined): string => !win || !(r.total > 0) || !(win.total > 0) ? '-' : r === win ? '—' : `+${(r.total - win.total).toFixed(2)}`;
export function resultsScreen(ctx: ShellCtx): Screen<ResultParams> {
  const root = el('section', 'gh-screen gh-results');
  return { enter(p) { css(); root.textContent = ''; const win = p.rows[0], me = p.rows.find(r => r.me), fast = Math.min(...p.rows.map(r => r.best > 0 ? r.best : Infinity));
      const fig = (ic: SilName, name: string, t: string) => { const f = el('span', 'kb-fig kb-num', silEl(ic), el('b', '', t)); f.dataset.name = name; return f; };
      const head = el('header', 'gh-reshead', me?.pos === 1 ? hanko('優', true) : null, el('b', 'gh-respos kb-num', me ? String(me.pos) : '-'), el('span', 'gh-resof kb-num', `/${p.rows.length}`), el('span', 'kb-grow'),
        me ? fig('time', '최고 랩', fmt(me.best)) : null, me ? fig('sum', '기록', fmt(me.total)) : null);
      const list = el('div', 'gh-reslist'); for (const r of p.rows) list.append(el('div', `gh-resrow${r.me ? ' gh-me' : ''}`, el('b', 'kb-num', String(r.pos)), el('span', '', r.name), el('span', `kb-num${r.best > 0 && r.best === fast ? ' gh-fast' : ''}`, fmt(r.best)), el('span', 'kb-num', fmt(r.total)), el('span', 'kb-num gh-gapc', gapText(r, win))));
      const again = goPlate('retry', '再', '다시', () => { restartAsked = true; ctx.router.back(); }, { id: 'again' });
      root.append(el('div', 'gh-resbox kb-in-u', head, list), el('div', 'gh-resacts', tile('garage', '차고', () => void ctx.router.reset('title').then(() => ctx.router.go('garage')), { id: 'garage' }), tile('home', '타이틀', () => void ctx.router.reset('title'), { id: 'title' })), again);
      ctx.layer.append(root); ctx.backdrop.setDesign(ctx.recent()); ctx.backdrop.start(); requestAnimationFrame(() => again.focus()); },
    leave() { root.remove(); } }; }

const CSS = `
.gh-pause{position:absolute;inset:0;background:rgba(18,18,18,.5);display:flex;justify-content:space-between;align-items:center;padding:16px 24px;gap:16px}
.gh-pmenu{display:grid;gap:6px;justify-items:start}
.gh-pside{display:grid;gap:10px;justify-items:end;align-content:center}
.gh-pcams{display:grid;grid-template-columns:repeat(3,44px);gap:4px}
.gh-pausebtn{position:absolute!important;top:6px;right:6px;z-index:6;width:44px!important;height:44px!important}
.gh-results{background:rgba(18,18,18,.55);overflow:hidden}
.gh-resbox{position:absolute;left:24px;right:24px;top:14px;bottom:86px;display:grid;grid-template-rows:auto 1fr;gap:8px;min-height:0}
.gh-reshead{display:flex;align-items:center;gap:10px;height:62px;border-bottom:1px solid rgba(243,238,228,.2)}
.gh-respos{font-size:56px;color:var(--kb-washi)}.gh-resof{font-size:24px;color:var(--kb-hai);align-self:flex-end;padding-bottom:8px}
.gh-reshead .kb-fig{margin-left:14px;font-size:22px}
.gh-reslist{overflow-y:auto;display:grid;align-content:start;gap:2px}
.gh-resrow{display:grid;grid-template-columns:36px minmax(0,1fr) 84px 84px 70px;align-items:center;height:32px;padding:0 10px;background:var(--kb-veil);color:var(--kb-washi);font:14px/1 var(--kb-body);font-weight:700}
.gh-resrow>*{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.gh-resrow>.kb-num{font-size:16px;text-align:right}.gh-resrow>b{text-align:left!important}
.gh-resrow.gh-me{background:var(--kb-washi);color:var(--kb-sumi)}.gh-resrow .gh-fast{color:var(--kb-kiiro)}.gh-resrow.gh-me .gh-fast{color:var(--kb-shu)}
.gh-resacts{position:absolute;left:24px;bottom:14px;display:flex;gap:6px}
.gh-results>.kb-go{position:absolute;right:0;bottom:14px}
@media (max-width:600px){.gh-resrow{grid-template-columns:30px minmax(0,1fr) 72px 72px}.gh-gapc{display:none}.gh-resbox{left:10px;right:10px}}`;
const css = () => { if (document.getElementById('gh-play-css')) return; const s = el('style'); s.id = 'gh-play-css'; s.textContent = CSS; document.head.append(s); };
