// The driving HUD (docs/systems/145 §4-5 (5), U4): the minimal set in the kanban manner on the drive page's markup
// (ui/drive.page.html). Top: my place and the laps (top left; in practice the lap count alone), the lap's time with its
// delta to the best lap (top middle, the kanji 速 its accent), the minimap and the pause tile (top right, the page's and
// the shell's). Bottom: the segmented tachometer arc with the gear in big figures and the speed under it (middle), the
// touch controls as paper-coloured silhouettes (ui/hud/draw.ts). Shown only while they matter: the start button (the
// engine off), the reset (the car stuck), a warning tile (the engine hot or hurt), the lap's time at its end (2 s).
// The page keeps its own input handling (the wheel #tw, the pedals, the buttons with data-key); this adds the gear
// lever's drag, puts the drawings in, poses them each frame from the car's state, and keeps the layout: a phone upright,
// a phone on its side, or a computer (the touch controls hidden while a keyboard or a gamepad is being used).
import { pedalSVG, pedalPose, wheelSVG, leverSVG, paddleSVG, handbrakeSVG, startSVG, tachSVG, tachCells } from './draw';
import { sil } from '../kit/sil';
import { leverDown, leverMove, leverKnob, pedalPress, speedDigits, gearLabel, gearLabelAuto, revLight, hudLayout, hudScale, hudAlpha, shifterOf, type LeverState, type HudWheel, type HudLayout, type Shifter } from './logic';
import type { GaugeCar } from '../../render/car/interior/gauges';
import type { EnginePhase } from '../../race/ignition';

/** the car the HUD is drawn for */
export interface HudCar { gauges: GaugeCar; wheel: HudWheel; gearbox: 'manual' | 'f1' | 'auto' }
/** the HUD's settings (ui/shell/settings.ts controls) */
export interface HudPrefs { size: number; alpha: number; left: boolean; shifter: 'lever' | 'buttons' }
/** one frame's state */
export interface HudFrame { rpm: number; kmh: number; /** bar over the air's */ boost: number; gear: number; reverse: boolean; auto: boolean; phase: EnginePhase; on: boolean; sweep: number; lamps: boolean;
  /** the tell-tales (docs/systems/127 §4); not drawn by the minimal HUD, kept for the callers */ tell?: { high: boolean; left: boolean; right: boolean };
  /** the touch pedals' amounts (0..1), the handbrake (0..1), the steering wheel's turn (rad, the driver's) */ gas: number; brake: number; hand: number; wheelRad: number;
  /** the car stood still a while or off the road: the reset button shows */ stuck?: boolean }
/** the race (or practice) as the top of the HUD shows it */
export interface HudRace { /** my place and the field (0: practice, no place) */ pos: number; of: number;
  /** the lap I am on, and the race's laps (0: practice, the count alone) */ lap: number; laps: number;
  /** this lap's time so far (s; ≤ 0: not running) and its delta to the best lap at the same distance (null: none yet) */ time: number; delta: number | null;
  /** the engine hot or hurt: the warning tile */ warn: boolean }
export interface HudHooks { /** a gear up (+1) or down (-1) from the lever */ shift(dir: 1 | -1): void }

/** a lap time as the HUD writes it: 1:02.10 */
export const lapText = (t: number): string => t > 0 ? `${Math.floor(t / 60)}:${(t % 60).toFixed(2).padStart(5, '0')}` : '-:--.--';
/** a delta as the HUD writes it: −0.42 / +1.08 (the minus a real minus sign) */
export const deltaText = (d: number | null): string => d === null || !Number.isFinite(d) ? '' : `${d < 0 ? '−' : '+'}${Math.abs(d).toFixed(2)}`;

const sig = (c: HudCar) => `${c.gauges.redline}|${c.gauges.topKmh}|${c.wheel}|${c.gearbox}`;
export class Hud {
  private readonly q: <T extends Element = HTMLElement>(s: string) => T | null;
  private carSig = ''; private shifter: Shifter | '' = ''; private prefs: HudPrefs = { size: 1, alpha: 0.55, left: false, shifter: 'lever' };
  private cells: SVGPathElement[] = []; private top = 300; private redline = 7000; private n = 0; private lay: HudLayout | '' = '';
  private lever: LeverState | null = null; private last: Record<string, string | number> = {}; private toastT = 0;
  constructor(private readonly root: ParentNode, private readonly hooks: HudHooks) {
    this.q = <T extends Element = HTMLElement>(s: string) => root.querySelector<T>(s) as T | null;
    for (const k of ['gas', 'brake'] as const) { const b = this.q(`#pad .pedal.${k}`); if (b) b.innerHTML = pedalSVG(k); }
    const st = this.q('#startbtn'); if (st) st.innerHTML = startSVG();
    const rs = this.q('#pad .reset'); if (rs) rs.innerHTML = sil('retry', { cls: 'hsvg' });
    const lk = this.q('#pad .look'); if (lk) lk.innerHTML = sil('mirror', { cls: 'hsvg' });
    const hb = this.q('#hhand'); if (hb) hb.innerHTML = handbrakeSVG();
    const pl = this.q('#hpadL'), pr = this.q('#hpadR'); if (pl) pl.innerHTML = paddleSVG('L'); if (pr) pr.innerHTML = paddleSVG('R');
    const up = this.q('#pad .gbtn.up'), dn = this.q('#pad .gbtn.down'); if (up) up.innerHTML = sil('plus', { cls: 'hsvg' }); if (dn) dn.innerHTML = '<svg class="hsvg" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4 10H20V14H4Z"/></svg>';
    const lv = this.q('#hlever'); if (lv) { lv.innerHTML = leverSVG(); this.leverInput(lv); }
    const box = this.q('#htach'); if (box) { box.innerHTML = tachSVG(); this.cells = Array.from(box.querySelectorAll<SVGPathElement>('.sg')); }
    const li = this.q('#hlapi'); if (li) li.innerHTML = sil('retry'); const wi = this.q('#hwarn'); if (wi) wi.innerHTML = sil('engine', { label: '엔진 경고' });
    // the touch controls out of the way while a keyboard or a gamepad drives; back at a touch
    addEventListener('keydown', e => { if (e.isTrusted && !['Tab', 'Escape', 'Shift', 'Control', 'Alt', 'Meta'].includes(e.key) && !(e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement)) this.keysUsed(); });
    addEventListener('pointerdown', e => { if (e.pointerType === 'touch' || e.pointerType === 'pen') document.body.classList.remove('hud-keys'); }, true); }
  /** a keyboard or a gamepad in use: the touch controls hidden until the screen is touched again */
  keysUsed(): void { if (!document.body.classList.contains('hud-keys')) { document.body.classList.add('hud-keys'); this.n = 0; } }
  /** the car's drawings: its red line and top speed (the arc's scale), its wheel, its shifter */
  setCar(c: HudCar): void { const s = sig(c); if (s === this.carSig) return; this.carSig = s; this.last = {};
    this.top = c.gauges.topKmh; this.redline = c.gauges.redline;
    const w = wheelSVG(c.wheel), tw = this.q('#tw'), pw = this.q('#hwheel .hw'); if (tw) tw.innerHTML = w; if (pw) pw.innerHTML = w;
    this.useShifter(shifterOf(c.gearbox, this.prefs.shifter)); this.gearbox = c.gearbox; }
  private gearbox: 'manual' | 'f1' | 'auto' = 'manual';
  /** the settings: the size and opacity of the touch controls, the left-handed layout, the lever or buttons */
  setPrefs(p: Partial<HudPrefs>): void { this.prefs = { ...this.prefs, ...p }; const b = document.body, pad = this.q('#pad'), cl = this.q('#hcl');
    for (const el of [pad, cl]) { el?.style.setProperty('--hud-k', hudScale(this.prefs.size).toFixed(2)); } pad?.style.setProperty('--hud-a', hudAlpha(this.prefs.alpha).toFixed(2));
    b.classList.toggle('hud-left', !!this.prefs.left); if (this.carSig) this.useShifter(shifterOf(this.gearbox, this.prefs.shifter)); this.n = 0; }
  private useShifter(s: Shifter): void { if (s === this.shifter) return; this.shifter = s; const pad = this.q('#pad'); if (!pad) return;
    pad.dataset.shifter = s; }
  /** the layout now: re-read now and then (the window's shape, whether the touch controls show) */
  get layout(): HudLayout { return (this.lay || 'pc') as HudLayout; }
  private relayout(): void { const pad = this.q('#pad'), touch = !!pad && getComputedStyle(pad).display !== 'none', l = hudLayout(innerWidth, innerHeight, touch);
    if (l === this.lay) return; const b = document.body; for (const k of ['portrait', 'landscape', 'pc']) b.classList.toggle(`hud-${k}`, k === l); this.lay = l; }
  /** the gear lever dragged: a push up past the gate a gear up, a pull down a gear down (ui/hud/logic.ts) */
  private leverInput(lv: HTMLElement): void { const travel = () => lv.getBoundingClientRect().height * 0.28, knob = () => lv.querySelector('.knob');
    const pose = (k: number) => knob()?.setAttribute('transform', `translate(0 ${(k * 30).toFixed(1)})`);
    lv.addEventListener('pointerdown', e => { e.preventDefault(); lv.setPointerCapture(e.pointerId); this.lever = leverDown(e.clientY); lv.classList.add('on'); });
    lv.addEventListener('pointermove', e => { const s = this.lever; if (!s) return; const d = leverMove(s, e.clientY, travel()); pose(leverKnob(s, e.clientY, travel()));
      if (d) { this.hooks.shift(d === 'up' ? 1 : -1); lv.classList.add('kick'); setTimeout(() => lv.classList.remove('kick'), 120); } });
    const up = () => { this.lever = null; lv.classList.remove('on'); pose(0); };
    lv.addEventListener('pointerup', up); lv.addEventListener('pointercancel', up); lv.addEventListener('lostpointercapture', up); lv.addEventListener('contextmenu', e => e.preventDefault()); }
  private put(key: string, v: string | number, f: () => void): void { if (this.last[key] === v) return; this.last[key] = v; f(); }
  /** one frame: the arc's cells, the digits, the gear, the pedals' plates, which controls show */
  frame(f: HudFrame): void { if (this.n++ % 20 === 0) this.relayout();
    const cl = this.q('#hcl'), r = revLight(f.rpm, this.redline), lit = f.on ? tachCells(f.rpm, this.redline) : 0;
    this.put('cells', `${lit}|${f.on}`, () => { for (const c of this.cells) c.classList.toggle('on', +c.dataset.i! < lit); cl?.classList.toggle('off', !f.on); });
    this.put('limit', f.on && r === 2 ? 1 : 0, () => cl?.classList.toggle('limit', f.on && r === 2));   // docs/systems/142 item 5: the red cells blink on the cut
    this.put('spd', speedDigits(f.kmh, f.sweep, f.on, this.top), () => { const e = this.q('#hspd'); if (e) e.textContent = speedDigits(f.kmh, f.sweep, f.on, this.top); });
    const AT = this.gearbox === 'auto', g = AT ? gearLabelAuto(f.gear, f.reverse, f.auto) : gearLabel(f.gear, f.reverse);   /* the automatic: D and its gear */
    this.put('gear', g + (f.auto ? 'A' : 'M'), () => { const e = this.q('#hgear'); if (e) { const was = e.textContent; e.textContent = g; e.dataset.mode = f.auto && !AT ? 'A' : ''; if (was && was !== g) { e.classList.remove('pop'); void e.offsetWidth; e.classList.add('pop'); } } });   /* docs/systems/142 item 5: the figure pops at a change */
    this.put('lever', `${f.auto}`, () => { this.q('#hlever')?.classList.toggle('auto', f.auto); });
    // the start button only while the engine is not running; the reset only while the car is stuck
    this.put('start', f.phase, () => { const p = this.q('#pad'); if (p) p.dataset.eng = f.phase === 'idle' || f.phase === 'running' ? 'on' : 'off'; const b = this.q('#startbtn'); if (b) b.dataset.phase = f.phase; });
    this.put('stuck', f.stuck ? 1 : 0, () => { const p = this.q('#pad'); if (p) p.toggleAttribute('data-stuck', !!f.stuck); });
    for (const k of ['gas', 'brake'] as const) { const v = Math.round((k === 'gas' ? f.gas : f.brake) * 50) / 50; this.put(k, v, () => { const s = this.q<SVGSVGElement>(`#pad .pedal.${k} svg`); if (s) pedalPose(s, pedalPress(v)); this.q(`#pad .pedal.${k}`)?.classList.toggle('lit', v > 0); }); }
    this.put('hand', f.hand > 0.5 ? 1 : 0, () => { this.q('#hhand')?.classList.toggle('pulled', f.hand > 0.5); });
    if (this.lay === 'pc') { const a = Math.round(-f.wheelRad * 180 / Math.PI); this.put('pw', a, () => { const w = this.q('#hwheel .hw'); w?.style.setProperty('--a', `${a}deg`); }); } }
  /** the top of the HUD: my place and the laps, the lap's time and its delta, the warning tile */
  race(r: HudRace, now: number): void {
    this.put('pos', r.pos ? `${r.pos}/${r.of}` : '', () => { const b = this.q('#hposn'), o = this.q('#hposof'), box = this.q('#hpos'); box?.classList.toggle('practice', !r.pos); if (b) b.textContent = r.pos ? String(r.pos) : ''; if (o) o.textContent = r.pos ? `/${r.of}` : ''; });
    this.put('lap', `${r.lap}/${r.laps}`, () => { const e = this.q('#hlapn'); if (e) e.textContent = r.laps ? `${Math.max(1, Math.min(r.laps, r.lap))}/${r.laps}` : String(Math.max(1, r.lap)); });
    this.put('time', lapText(r.time), () => { const e = this.q('#htimev'); if (e) e.textContent = lapText(r.time); });
    const dt = deltaText(r.delta); this.put('delta', dt, () => { const e = this.q('#hdelta'); if (e) { e.textContent = dt; e.dataset.sign = dt.startsWith('−') ? 'gain' : 'lose'; } });
    this.put('warn', r.warn ? 1 : 0, () => { const e = this.q('#hwarn'); if (e) e.hidden = !r.warn; });
    if (this.toastT && now > this.toastT) { this.toastT = 0; const e = this.q('#hlaptoast'); if (e) e.hidden = true; } }
  /** a lap done: its time under the clock for two seconds (the stamp 速 on a best) */
  lapDone(t: number, best: boolean, now: number): void { const e = this.q('#hlaptoast'); if (!e || !(t > 0)) return;
    e.innerHTML = `${best ? '<i class="kb-hanko">速</i>' : ''}<b>${lapText(t)}</b>`; e.classList.toggle('best', best); e.hidden = false; this.toastT = now + 2; }
}