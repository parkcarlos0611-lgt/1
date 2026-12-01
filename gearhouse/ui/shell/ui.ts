// The game page's parts in the "kanban" design language (docs/systems/145 §4-4, ui/kit/kanban.ts): the icon tile, the
// main action plate, the menu bar, the top band (noren), the tab rail, the three-step choice, the ten-cell slider, the
// maru/batsu toggle, stat cells, page dots, the toast, the stamp confirm; every icon one silhouette (ui/kit/sil.ts),
// its one-word name on a long press (data-name). Also the older parts' names (button, chips, toggle, slider, tabs,
// row, card, group) drawn in the same flat manner, for the screens not laid out anew yet (the engine workshop, the
// pause, the developers' pane). The menus walked with the arrow keys (and a pad's cross); short sounds, off unless
// the settings turn them on.
import { blip, uiSounds } from '../kit/sound';
import { silEl, type SilName } from '../kit/sil';
import { cellsLit } from '../kit/kanban';
import { moneyText } from '../kit/logic';
export { blip, uiSounds };

type Kids = (Node | string | null | undefined | false)[];
/** an element with its class and children */
export function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', ...kids: Kids): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag); if (cls) e.className = cls; for (const k of kids) if (k) e.append(k); return e; }
/** a button of the language: its one-word name read out and shown on a long press; data-id for the tests and tools */
function press(cls: string, name: string, onClick: () => void, o: { id?: string; disabled?: boolean; sound?: 'ok' | 'move' | 'back' | 'press' } = {}): HTMLButtonElement {
  const b = el('button', `kb-press ${cls}`); b.type = 'button'; b.dataset.name = name; b.setAttribute('aria-label', name); if (o.id) { b.id = o.id; b.dataset.id = o.id; } b.disabled = !!o.disabled;
  b.addEventListener('click', () => { blip(o.sound ?? 'press'); onClick(); }); return b; }
/** a kanji accent (decoration: hidden from screen readers) */
export const tate = (k: string, cls = ''): HTMLElement => { const s = el('span', `kb-tate${cls ? ` ${cls}` : ''}`, k); s.setAttribute('aria-hidden', 'true'); return s; };
export const hanko = (k: string, big = false): HTMLElement => { const s = el('span', `kb-hanko${big ? ' kb-big' : ''}`, k); s.setAttribute('aria-hidden', 'true'); return s; };

// ---- the new parts ----
/** an icon tile (52 square; s 44, l with a 40 icon) */
export function tile(ic: SilName, name: string, onClick: () => void, o: { id?: string; disabled?: boolean; size?: 's' | 'l'; on?: boolean } = {}): HTMLButtonElement {
  const b = press(`kb-tile${o.size ? ` kb-${o.size}` : ''}`, name, onClick, o); b.append(silEl(ic)); if (o.on !== undefined) b.setAttribute('aria-pressed', String(o.on)); return b; }
/** the screen's one main action: the vermilion plate, an icon and a kanji (or one word) */
export function goPlate(ic: SilName, text: string, name: string, onClick: () => void, o: { id?: string; disabled?: boolean; word?: boolean } = {}): HTMLButtonElement {
  const b = press('kb-go', name, onClick, { ...o, sound: 'ok' }); b.append(silEl(ic), el('span', o.word ? 'kb-word' : 'kb-kan', text)); return b; }
/** a menu bar: an icon, one word, a small kanji at its end; the main one vermilion */
export function menuBar(ic: SilName, word: string, kanji: string, onClick: () => void, o: { id?: string; disabled?: boolean; main?: boolean } = {}): HTMLButtonElement {
  const b = press(`kb-mi${o.main ? ' kb-main' : ''}`, word, onClick, { ...o, sound: 'ok' }); b.append(silEl(ic), el('span', 'kb-word', word), tate(kanji.split('').join('\n')));
  (b.lastElementChild as HTMLElement).style.whiteSpace = 'pre'; return b; }
/** a figure with its icon (the money in kiiro, the slots) */
export function fig(ic: SilName, text: string, name: string, money = false): HTMLElement { const f = el('span', `kb-fig kb-num${money ? ' kb-money' : ''}`, silEl(ic), el('b', '', text)); f.dataset.name = name; f.setAttribute('aria-label', `${name} ${text}`); return f; }
export const moneyFig = (v: number) => fig('coin', moneyText(v).replace('₩', ''), '돈', true);
export const slotsFig = (used: number, of?: number) => fig('garage', of ? `${used}/${of}` : String(used), '칸');
/** the top band (noren): back, the screen's name, a kanji accent, things on the right */
export function noren(title: string, onBack: () => void, o: { kanji?: string; right?: (HTMLElement | null)[] } = {}): HTMLElement {
  const h = el('header', 'kb-noren', tile('back', '뒤로', onBack, { id: 'back' }), el('h1', 'kb-noren-t', title)); if (o.kanji) h.append(tate(o.kanji));
  h.append(el('span', 'kb-grow')); for (const r of o.right ?? []) if (r) h.append(r); return h; }
/** the old name of the top band */
export const topbar = (title: string, onBack: () => void, ...right: HTMLElement[]) => noren(title, onBack, { right });
/** the tab rail: icons in a sumi column (a back tile on top when given); one tab on at a time */
export function rail(items: { id: string; icon: SilName; name: string }[], onPick: (id: string) => void, o: { back?: () => void } = {}): { el: HTMLElement; select(id: string): void } {
  const r = el('nav', 'kb-rail'); r.setAttribute('role', 'tablist'); const bs = new Map<string, HTMLButtonElement>();
  if (o.back) { const b = press('kb-back', '뒤로', o.back, { id: 'back', sound: 'back' }); b.append(silEl('back')); r.append(b); }
  const select = (id: string) => { for (const [k, b] of bs) b.setAttribute('aria-selected', String(k === id)); };
  for (const it of items) { const b = press('', it.name, () => { select(it.id); onPick(it.id); }, { id: `tab-${it.id}`, sound: 'move' }); b.setAttribute('role', 'tab'); b.append(silEl(it.icon)); bs.set(it.id, b); r.append(b); }
  return { el: r, select }; }
/** a settings row: the icon, its control; the name on a long press */
export function srow(ic: SilName, name: string, control: HTMLElement): HTMLElement { const r = el('div', 'kb-srow', silEl(ic), control); r.dataset.name = name; r.dataset.id = name; return r; }
/** three steps (rising bars); null: none lit (set by hand elsewhere) */
export function steps3(name: string, value: number | null, onChange: (v: number) => void): HTMLElement & { set(v: number | null): void } {
  const box = el('div', 'kb-steps') as unknown as HTMLElement & { set(v: number | null): void }; box.setAttribute('role', 'radiogroup'); box.setAttribute('aria-label', name);
  const bs = [0, 1, 2].map(i => { const b = el('button', 'kb-press'); b.type = 'button'; b.setAttribute('role', 'radio'); b.setAttribute('aria-label', `${name} ${i + 1}`);
    for (let k = 0; k <= i; k++) { const bar = el('b'); bar.style.height = `${6 + k * 5}px`; b.append(bar); }
    b.addEventListener('click', () => { blip('move'); box.set(i); onChange(i); }); box.append(b); return b; });
  box.set = v => bs.forEach((b, i) => { b.classList.toggle('kb-lit', v !== null && i <= v); b.setAttribute('aria-checked', String(i === v)); }); box.set(value); return box; }
/** ten cells: 0..10 lit, tapped or dragged; the figure beside it in kiiro */
export function cells10(name: string, value: number, onChange: (v: number) => void, show: (v: number) => string = v => String(v)): HTMLElement & { set(v: number): void } {
  const box = el('div', 'kb-cells') as unknown as HTMLElement & { set(v: number): void }, row = el('div'), num = el('b'); box.append(row, num);
  row.setAttribute('role', 'slider'); row.setAttribute('aria-label', name); row.setAttribute('aria-valuemin', '0'); row.setAttribute('aria-valuemax', '10'); row.tabIndex = 0;
  const cells = Array.from({ length: 10 }, () => row.appendChild(el('i'))); let v = value;
  box.set = n => { v = Math.max(0, Math.min(10, Math.round(n))); cells.forEach((c, i) => c.classList.toggle('kb-f', i < v)); num.textContent = show(v); row.setAttribute('aria-valuenow', String(v)); };
  const at = (x: number) => { const r = row.getBoundingClientRect(); return Math.max(0, Math.min(10, Math.ceil((x - r.left) / Math.max(1, r.width) * 10))); };
  const put = (n: number) => { if (n === v) return; box.set(n); blip('move'); onChange(v); };
  row.addEventListener('pointerdown', e => { row.setPointerCapture?.(e.pointerId); put(at(e.clientX)); });
  row.addEventListener('pointermove', e => { if (e.buttons) put(at(e.clientX)); });
  row.addEventListener('keydown', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); e.stopPropagation(); put(v + (e.key === 'ArrowRight' ? 1 : -1)); } });
  box.set(value); return box; }
/** the maru (on) and batsu (off) toggle: no words */
export function maru(name: string, value: boolean, onChange: (v: boolean) => void): HTMLButtonElement & { set(v: boolean): void } {
  const b = el('button', 'kb-press kb-maru') as HTMLButtonElement & { set(v: boolean): void }; b.type = 'button'; b.setAttribute('role', 'switch'); b.setAttribute('aria-label', name); let v = value;
  b.set = n => { v = n; b.setAttribute('aria-checked', String(v)); b.textContent = ''; b.append(silEl(v ? 'ok' : 'close')); };
  b.addEventListener('click', () => { blip('move'); b.set(!v); onChange(v); }); b.set(value); return b; }
/** a stat: its icon and ten cells (a share 0..1; `gain` the share added, in kiiro); the figure as its name's tail on a long press */
export function statCells(ic: SilName, name: string, share: number, figure?: string, gain = 0): HTMLElement {
  const lit = cellsLit(share), add = gain > 0 ? Math.min(10 - lit, cellsLit(gain)) : 0, cells = el('div');
  for (let i = 0; i < 10; i++) cells.append(el('i', i < lit ? 'kb-f' : i < lit + add ? 'kb-k' : ''));
  const s = el('div', 'kb-stat', silEl(ic), cells); s.dataset.name = figure ? `${name} ${figure}` : name; s.setAttribute('aria-label', s.dataset.name); s.setAttribute('role', 'img'); return s; }
/** page dots: n short lines, the one at i long */
export function dots(n: number, i: number): HTMLElement { const d = el('div', 'kb-dots'); d.setAttribute('aria-hidden', 'true'); for (let k = 0; k < n; k++) d.append(el('i', k === i ? 'kb-on' : '')); return d; }

// ---- the older parts' names, in the same manner ----
export type BtnKind = 'main' | 'ok' | 'alt' | 'watch' | 'ghost' | 'danger' | 'menu';
/** big, tilt and sub are the old cartoon kit's and draw nothing now; square: the icon alone (the label its name) */
export interface BtnOpts { kind?: BtnKind; title?: string; id?: string; sub?: string; disabled?: boolean; icon?: SilName; big?: boolean; tilt?: boolean; square?: boolean }
export function button(label: string, onClick: () => void, o: BtnOpts = {}): HTMLButtonElement {
  const b = press(`kb-btn${o.kind === 'main' || o.kind === 'ok' ? ' kb-main' : ''}${o.square ? ' kb-sq' : ''}`, label, onClick, o); if (o.icon) b.append(silEl(o.icon)); if (!(o.square && o.icon)) b.append(el('span', '', label)); return b; }
/** tabs over panes: one shown at a time (the engine workshop) */
export function tabs(items: [string, string, HTMLElement, SilName?][], first = items[0]?.[0]): { el: HTMLElement; select(id: string): void } {
  const bar = el('div', 'kb-tabs'), box = el('div', 'kb-tabpanes'), btns = new Map<string, HTMLButtonElement>(); bar.setAttribute('role', 'tablist');
  const select = (id: string) => { for (const [k, b] of btns) b.setAttribute('aria-selected', String(k === id)); for (const [k, , p] of items) p.hidden = k !== id; };
  for (const [id, name, pane, ic] of items) { const b = press('', name, () => select(id), { id: `tab-${id}`, sound: 'move' }); if (ic) b.append(silEl(ic)); b.append(el('span', '', name)); b.setAttribute('role', 'tab'); btns.set(id, b); bar.append(b); pane.setAttribute('role', 'tabpanel'); box.append(pane); }
  if (first) select(first); return { el: el('div', 'kb-tabbox', bar, box), select }; }
/** a labelled field (the label and its figure above the control) */
export function row(label: string, control: HTMLElement, note?: string): HTMLElement {
  const r = el('div', 'kb-row', el('span', 'kb-label', el('span', '', label)), control); if (note) r.append(el('small', 'kb-note', note)); return r; }
export function slider(label: string, [a, b, step]: [number, number, number], value: number, onInput: (v: number) => void, show: (v: number) => string = v => String(v)): HTMLElement {
  const i = el('input', 'kb-range'); i.type = 'range'; i.min = String(a); i.max = String(b); i.step = String(step); i.value = String(value); i.setAttribute('aria-label', label);
  const v = el('b', '', show(value)); i.addEventListener('input', () => { v.textContent = show(+i.value); onInput(+i.value); });
  const r = row(label, i); r.querySelector('.kb-label')!.append(v); return r; }
export function toggle(label: string, value: boolean, onChange: (v: boolean) => void, note?: string): HTMLElement {
  const l = el('label', 'kb-toggle'), i = el('input'), m = el('span', 'kb-maru'); i.type = 'checkbox'; i.checked = value; i.setAttribute('role', 'switch');
  const draw = () => { m.textContent = ''; m.append(silEl(i.checked ? 'ok' : 'close')); }; draw();
  i.addEventListener('change', () => { blip('move'); draw(); onChange(i.checked); }); l.append(i, m, el('span', '', label)); if (note) l.title = note; return l; }
export function chips<T extends string | number>(label: string, opts: [T, string][], value: T, onChange: (v: T) => void): HTMLElement & { set(v: T): void } {
  const box = el('div', 'kb-chips'); box.setAttribute('role', 'radiogroup'); box.setAttribute('aria-label', label);
  const bs = opts.map(([v, t]) => { const b = el('button', 'kb-press', t); b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.v = String(v); b.addEventListener('click', () => { blip('move'); set(v); onChange(v); }); box.append(b); return [v, b] as const; });
  const set = (v: T) => { for (const [k, b] of bs) b.setAttribute('aria-checked', String(k === v)); }; set(value);
  const r = row(label, box) as HTMLElement & { set(v: T): void }; r.set = set; return r; }
/** a card: a title, lines under it; pressed when picked */
export function card(o: { title: string; lines?: (string | HTMLElement)[]; onPick?: () => void; selected?: boolean; pic?: HTMLElement | null }): HTMLElement {
  const c = el(o.onPick ? 'button' : 'article', `kb-card${o.onPick ? ' kb-press kb-pick' : ''}`); if (o.pic) c.append(o.pic); c.append(el('h3', 'kb-card-t', o.title));
  for (const l of o.lines ?? []) c.append(typeof l === 'string' ? el('p', 'kb-card-l', l) : l);
  if (o.onPick) { (c as HTMLButtonElement).type = 'button'; c.setAttribute('aria-pressed', String(!!o.selected)); c.addEventListener('click', () => { blip('ok'); o.onPick!(); }); } return c; }
/** a group of fields under a heading with its icon */
export function group(title: string, ic: SilName, ...kids: (HTMLElement | null | false)[]): HTMLElement {
  return el('section', 'kb-group kb-panel', el('h3', 'kb-group-h', silEl(ic), el('span', '', title)), ...kids); }

// ---- dialogs: over the page, answered by one of their buttons (Esc: none) ----
const open: { box: HTMLElement; close: (v: string | null) => void }[] = [];
function shadeBox(name: string, build: (box: HTMLElement, close: (v: string | null) => void) => void): Promise<string | null> {
  return new Promise(res => { const was = document.activeElement as HTMLElement | null, shade = el('div', 'kb-shade'), box = el('div', 'kb-dialog kb-pop'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', name);
    const close = (v: string | null) => { const i = open.findIndex(d => d.box === box); if (i >= 0) open.splice(i, 1); shade.remove(); was?.focus?.(); res(v); };
    build(box, close); shade.append(box); shade.addEventListener('click', e => { if (e.target === shade) close(null); }); document.getElementById('gh-app')!.append(shade); open.push({ box, close });
    box.querySelector<HTMLElement>('button')?.focus(); }); }
/** a question with words (the developers' pane, the engine workshop): a title, lines, buttons */
export function dialog(title: string, body: (string | HTMLElement)[], actions: [string, string, BtnOpts?][]): Promise<string | null> {
  return shadeBox(title, (box, close) => box.append(el('h2', 'kb-dialog-t', title), ...body.map(b => typeof b === 'string' ? el('p', 'kb-dialog-p', b) : b), el('div', 'kb-dialog-a', ...actions.map(([v, t, o]) => button(t, () => close(v), o))))); }
/** the confirm without words: one big icon, maru and batsu. `hold`: what cannot be undone is done only when the maru is
 *  held until its stamp lands (0.6 s) */
export function confirmStamp(ic: SilName, name: string, o: { hold?: boolean } = {}): Promise<boolean> {
  return shadeBox(name, (box, close) => { const yes = tile('ok', '확인', () => { if (!o.hold) close('yes'); }, { id: 'yes', size: 'l' }), no = tile('close', '취소', () => close(null), { id: 'no', size: 'l' });
    if (o.hold) { yes.classList.add('kb-hold'); yes.append(el('i')); let t = 0;
      const stop = () => { clearTimeout(t); yes.classList.remove('kb-holding'); };
      yes.addEventListener('pointerdown', () => { yes.classList.add('kb-holding'); t = setTimeout(() => { const h = hanko('確', true); h.classList.add('kb-stamped'); box.append(h); blip('ok'); setTimeout(() => close('yes'), 380); }, 600) as unknown as number; });
      yes.addEventListener('pointerup', stop); yes.addEventListener('pointerleave', stop); yes.addEventListener('pointercancel', stop);
      yes.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); close('yes'); } }); }
    box.append(silEl(ic, { label: name }), el('div', 'kb-dialog-a', yes, no)); }).then(v => v === 'yes'); }
/** the top dialog closed as if Esc were pressed; false when none is open */
export function closeDialog(): boolean { const d = open[open.length - 1]; if (!d) return false; blip('back'); d.close(null); return true; }
export const dialogBox = (): HTMLElement | null => open[open.length - 1]?.box ?? null;

// ---- the toast: a sumi band at the top for two seconds, a stamp (a kanji) before its words or figures ----
let toastT = 0;
export function toast(text: string, o: { stamp?: string } = {}) { let t = document.getElementById('gh-toast'); if (!t) { t = el('div', 'kb-toast'); t.id = 'gh-toast'; t.setAttribute('role', 'status'); document.getElementById('gh-app')!.append(t); }
  t.textContent = ''; if (o.stamp) t.append(hanko(o.stamp)); t.append(el('span', '', text)); t.classList.add('kb-show'); clearTimeout(toastT); toastT = setTimeout(() => t!.classList.remove('kb-show'), 2000) as unknown as number; }

// ---- the menus walked by keys: the arrows move between the box's buttons and fields, Home and End to the ends ----
const FOCUSABLE = 'button:not([disabled]):not([hidden]), [tabindex="0"], input:not([disabled]), select:not([disabled]), a[href]';
export function focusables(box: ParentNode): HTMLElement[] { return Array.from(box.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(e => e.offsetParent !== null || e === document.activeElement); }
/** a key for the box: true when it moved the focus */
export function navKey(box: ParentNode, e: KeyboardEvent): boolean { const t = e.target as HTMLElement;
  // a slider, a select and a text field keep their own arrows (left and right on a slider; all on a text field)
  const own = t instanceof HTMLTextAreaElement || t instanceof HTMLSelectElement || (t instanceof HTMLInputElement && (t.type === 'text' || t.type === 'number' || (t.type === 'range' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')))) || (t?.getAttribute?.('role') === 'slider' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight'));
  if (own) return false; const all = focusables(box); if (!all.length) return false; const i = all.indexOf(t);
  let j = -1; if (e.key === 'ArrowDown' || e.key === 'ArrowRight') j = i < 0 ? 0 : Math.min(all.length - 1, i + 1); else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') j = i < 0 ? 0 : Math.max(0, i - 1); else if (e.key === 'Home') j = 0; else if (e.key === 'End') j = all.length - 1;
  if (j < 0) return false; if (j !== i) { all[j]!.focus(); all[j]!.scrollIntoView?.({ block: 'nearest' }); blip('move'); } return true; }

// ---- a pad's buttons as keys for the menus (where the browser has a pad and one is held): the cross, A, B ----
export function padKeys(send: (key: string) => void): void { if (!('getGamepads' in navigator)) return; let was: boolean[] = [];
  const MAP: Record<number, string> = { 12: 'ArrowUp', 13: 'ArrowDown', 14: 'ArrowLeft', 15: 'ArrowRight', 0: 'Enter', 1: 'Escape', 9: 'Escape' };
  const poll = () => { const p = Array.from(navigator.getGamepads?.() ?? []).find(g => g?.connected); if (p) { const now = p.buttons.map(b => b.pressed); for (const k of Object.keys(MAP)) { const i = +k; if (now[i] && !was[i]) send(MAP[i]!); } was = now; }
    requestAnimationFrame(poll); };
  addEventListener('gamepadconnected', () => { was = []; }, { once: false }); requestAnimationFrame(poll); }

/** a text handed to the viewer as a file */
export function download(name: string, text: string, type = 'application/json') { const a = document.createElement('a'), url = URL.createObjectURL(new Blob([text], { type }));
  a.href = url; a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
/** a file chosen by the viewer, as text (null: none chosen) */
export function pickFile(accept = '.json,application/json'): Promise<string | null> { return new Promise(res => { const i = document.createElement('input'); i.type = 'file'; i.accept = accept;
  i.addEventListener('change', () => { const f = i.files?.[0]; if (!f) { res(null); return; } void f.text().then(res, () => res(null)); }); i.click(); }); }
