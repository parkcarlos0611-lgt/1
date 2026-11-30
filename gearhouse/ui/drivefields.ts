// The drive's state (docs/systems/145 U4): what its old drawer's form held, as plain values. Each field keeps the face
// of the form control it replaces (value, checked, disabled, options, its listeners and events) so the drive's code reads
// and listens to it as it did, but nothing of it is on the page: the game's shell sets the fields from its settings
// (ui/shell/play.ts, DriveApi.set), and only the developers' mode and the drive's page of its own show them, as a plain
// debug panel made from this table (mountPanel). Text the drive wrote into the drawer (the race board, the results,
// notes) goes into sinks: detached elements the panel shows when it is there.

export type FieldKind = 'check' | 'range' | 'select' | 'text' | 'button';
export interface FieldSpec { id: string; tab: string; kind: FieldKind; def: string | boolean; label: string; opts?: [string, string][]; min?: number; max?: number; step?: number }
const chk = (id: string, tab: string, def: boolean, label: string): FieldSpec => ({ id, tab, kind: 'check', def, label });
const rng = (id: string, tab: string, def: number, min: number, max: number, step: number, label: string): FieldSpec => ({ id, tab, kind: 'range', def: String(def), min, max, step, label });
const sel = (id: string, tab: string, def: string, label: string, opts: [string, string][]): FieldSpec => ({ id, tab, kind: 'select', def, label, opts });
const txt = (id: string, tab: string, def: string, label: string): FieldSpec => ({ id, tab, kind: 'text', def, label });
const btn = (id: string, tab: string, label: string): FieldSpec => ({ id, tab, kind: 'button', def: '', label });

/** the panel's tabs, in order */
export const DRIVE_TABS: [string, string][] = [['drive', '주행'], ['race', '레이스'], ['track', '트랙·환경'], ['camera', '카메라'], ['gfx', '그래픽'], ['fx', '효과'], ['wear', '낡음'], ['sound', '소리']];
/** every field of the drive, with its default (the old form's) */
export const DRIVE_FIELDS: readonly FieldSpec[] = [
  sel('car', 'drive', '', '차', []),
  txt('num', 'drive', '6', '차 번호 (번호판이 있는 차)'),
  chk('auto', 'drive', true, '자동 변속 (M)'),
  sel('guide', 'drive', 'auto', '주행 가이드라인', [['auto', '난이도에 따라 (쉬움 전체, 보통 코너 근처, 어려움 제동점만)'], ['off', '끔'], ['markers', '제동점만'], ['full', '전체 라인']]),
  chk('pathSteer', 'drive', true, '진행 방향 기준 조향 (미끄러질 때 카운터 각도까지 열림)'),
  chk('rumble', 'drive', true, '패드 진동 (한계 스크럽, 잠김·ABS, 연석, 헛돎)'),
  chk('assist', 'drive', false, '카운터스티어 보조 (손을 놓으면 미끄럼을 조금 더 잡아 줌)'),
  sel('ignition', 'drive', 'direct', '시동', [['direct', '직접 시동 (I/Enter 길게, 켜진 채 누르면 끄기)'], ['auto', '자동 시동 (바로 출발)']]),
  sel('wheellock', 'drive', 'car', '핸들 회전 범위 (끝에서 끝까지)', [['car', '차 기본'], ['540', '540°'], ['720', '720°'], ['1080', '1080°']]),
  chk('stall', 'drive', true, '시동 꺼짐 (수동 변속에서 F 클러치를 낮은 회전에 급히 떼면)'),
  sel('damper', 'drive', 'sport', '댐퍼 모드 (가변 댐퍼가 있는 차)', [['sport', '스포츠'], ['comfort', '컴포트']]),
  chk('tcs', 'drive', true, '트랙션 보조 (바퀴가 헛돌면 가속을 줄임, 키보드용)'),
  chk('progressive', 'drive', false, '가속 게이지 모드 (오래 누를수록 가속이 차오름)'),
  chk('pilot', 'drive', false, '시험 운전자에게 맡기기'),
  chk('lamps', 'drive', false, '헤드라이트 켜기 (팝업 램프는 올라옴, 브레이크등은 브레이크를 밟으면)'),
  btn('repair', 'drive', '엔진 수리 (연습)'),
  chk('touch', 'drive', false, '화면 버튼 보이기'),
  rng('hudSize', 'drive', 1, 0.7, 1.4, 0.05, '화면 버튼 크기'),
  rng('hudAlpha', 'drive', 0.55, 0.35, 1, 0.05, '화면 버튼 불투명도'),
  chk('hudLeft', 'drive', false, '왼손 배치 (핸들은 오른쪽, 페달은 왼쪽)'),
  sel('shifter', 'drive', 'lever', '수동 변속 조작', [['lever', '기어 레버 (위로 밀면 올림, 아래로 당기면 내림; F1 변속기는 패들)'], ['buttons', '+ / − 버튼']]),
  sel('opp', 'race', '3', '상대 차 수', [['1', '1대'], ['2', '2대'], ['3', '3대'], ['4', '4대'], ['5', '5대'], ['6', '6대'], ['7', '7대']]),
  sel('lineup', 'race', 'period', '상대 구성', [['period', '1930년대 차'], ['modern', '1990년대 차'], ['mix', '섞기 (모든 차)'], ['pick', '직접 고르기']]),
  sel('skill', 'race', 'normal', 'AI 실력', [['easy', '쉬움 (접지를 덜 쓰고 덜 밟음)'], ['normal', '보통'], ['hard', '어려움 (핸디캡 기록을 잰 시험 운전자만큼)']]),
  sel('mode', 'race', 'handicap', '출발 방식', [['handicap', '핸디캡 (느린 차 먼저)'], ['scratch', '동시 출발 (그리드)']]),
  sel('laps', 'race', '2', '바퀴 수', [['1', '1바퀴'], ['2', '2바퀴'], ['3', '3바퀴'], ['4', '4바퀴'], ['5', '5바퀴'], ['6', '6바퀴'], ['7', '7바퀴'], ['8', '8바퀴'], ['9', '9바퀴'], ['10', '10바퀴']]),
  btn('race', 'race', '레이스 시작'),
  btn('practice', 'race', '연습 주행'),
  sel('trackSel', 'track', '', '트랙', []),
  sel('surface', 'track', 'period', '노면', [['period', '1930년대 원형 (요철 다섯 곳)'], ['smooth', '재포장 (요철 없음, 고속 시험용)']]),
  chk('photoGround', 'track', true, '사진 콘크리트 (Poly Haven CC0 텍스처, 끄면 셰이더만)'),
  chk('hdri', 'track', true, 'HDRI 하늘 (사진 하늘의 반사와 빛, 끄면 계산된 하늘)'),
  rng('day', 'track', 1, 0, 1, 0.05, '시간대 (1 낮 · 0.4 해질녘 · 0 밤)'),
  sel('camview', 'camera', '', '시점 (C로 차례로)', []),
  sel('scale', 'camera', '50', '화면 축척', [['4', '4 mm/픽셀 (가까이)'], ['6', '6 mm/픽셀'], ['8', '8 mm/픽셀'], ['12', '12 mm/픽셀'], ['16', '16 mm/픽셀'], ['20', '20 mm/픽셀'], ['25', '25 mm/픽셀'], ['30', '30 mm/픽셀'], ['40', '40 mm/픽셀'], ['50', '50 mm/픽셀'], ['65', '65 mm/픽셀'], ['80', '80 mm/픽셀'], ['100', '100 mm/픽셀'], ['130', '130 mm/픽셀']]),
  rng('pitch', 'camera', 30, 15, 85, 1, '카메라 높이'),
  chk('chase', 'camera', false, '차를 따라 도는 카메라'),
  chk('free', 'camera', false, '자유 카메라 — 화면을 끌어 돌리기(좌우)·높이(위아래), 휠/두 손가락으로 확대·축소, 두 번 눌러 되돌리기'),
  chk('cine', 'camera', false, '시네마틱 뷰 — 트랙 옆 TV 중계 카메라가 차를 따라 돌고, 지나가면 다음 카메라로'),
  chk('live', 'gfx', true, '실시간 렌더러 (WebGL2: 매 프레임 직접 그림, 그림자, 굽기 없음)'),
  sel('look', 'gfx', 'pbr', '조명·재질', [['pbr', 'PBR (사실적, 재질 텍스처)'], ['stepped', 'PBR 단계화'], ['baked', '기존: 단계 조명'], ['toon', '툰 (카툰 렌더링)'], ['drift', '드리프트 (화풍 4: 선·2단 음영)'], ['split', '세 가지 나란히 비교']]),
  rng('toonB', 'gfx', 3, 2, 3, 1, '밴드 수'),
  sel('glassRefl', 'gfx', 'mid', '유리 반사', [['off', '끔'], ['weak', '약함'], ['mid', '보통']]),
  sel('smokeQ', 'gfx', 'normal', '연기 품질', [['off', '끔'], ['low', '낮게'], ['normal', '보통']]),
  sel('smokeSize', 'gfx', 'big', '연기 크기', [['normal', '보통'], ['big', '크게']]),
  rng('toonS', 'gfx', 0.55, 0, 1.5, 0.05, '그늘 색 세기 (0: 회색 그늘)'),
  rng('lightK', 'gfx', 1, 0.5, 2.5, 0.1, '광원 세기 (햇빛·반사·그늘)'),
  rng('reflK', 'gfx', 1.3, 0, 2, 0.1, '반사·광택 세기'),
  rng('aoK', 'gfx', 1, 0, 2, 0.1, '그늘진 구석 (AO)'),
  rng('deep', 'gfx', 1, 0, 2, 0.1, '색 깊이 (도장의 깊고 진한 색, 0 = 이전)'),
  rng('texK', 'gfx', 1, 0, 3, 0.1, '재질 텍스처 세기'),
  chk('raysOn', 'gfx', true, '화면 광선 추적 (반사, 그늘진 구석, 접촉 그림자)'),
  chk('artOn', 'gfx', true, '2D 그림의 칠 디테일 입히기 (배지, 줄, 루버, 주름)'),
  rng('outW', 'gfx', 1, 0, 2, 0.25, '테두리 굵기 (0: 없음)'),
  rng('outK', 'gfx', 1, 0, 1, 0.05, '테두리 진하기'),
  sel('innerOn', 'gfx', 'auto', '안쪽 선 (부품 사이)', [['auto', '자동 (기존 조명에서만)'], ['on', '켜기'], ['off', '끄기']]),
  rng('inK', 'gfx', 1, 0, 1, 0.05, '안쪽 선 진하기'),
  chk('blur', 'fx', true, '모션 블러 (배경이 속도에 따라 흐려짐)'),
  rng('mbK', 'fx', 1.6, 0, 4, 0.1, '모션 블러 세기 (셔터)'),
  rng('bloomK', 'fx', 1, 0, 3, 0.1, '블룸 (밝은 빛 번짐)'),
  rng('dof', 'fx', 0.5, 0, 3, 0.1, '피사계 심도 (초점 밖 흐림)'),
  sel('fx', 'fx', '0', '화면 시대감', [['0', '없음'], ['1', '1930년대 뉴스릴 (35 mm 흑백 필름)'], ['2', '1990년대 TV 중계 (PAL 비디오)']]),
  rng('fxK', 'fx', 1, 0, 1, 0.05, '시대감 세기'),
  chk('filmRate', 'fx', true, '뉴스릴을 초당 18프레임으로 (손으로 돌리는 카메라)'),
  rng('wrust', 'wear', 0, 0, 1, 0.05, '녹'),
  rng('wfade', 'wear', 0, 0, 1, 0.05, '도장 바램'),
  rng('wdirt', 'wear', 0, 0, 1, 0.05, '먼지·진흙'),
  chk('wgrow', 'wear', true, '달리면 먼지가 쌓임 (잔디에서 빨리)'),
  btn('wclean', 'wear', '세차'),
  chk('sound', 'sound', false, '소리 켜기 (엔진, 타이어, 바람, 주변음)'),
  rng('vol', 'sound', 0.7, 0, 1, 0.05, '음량'),
  rng('fxvol', 'sound', 0.8, 0, 1, 0.05, '효과음'),
];

/** what a listener is handed: the field as the event's target */
export interface FieldEvent { type: string; target: DriveField; currentTarget: DriveField; preventDefault(): void; stopPropagation(): void }
type Listener = (e: FieldEvent) => void;
/** an option of a select field */
export interface FieldOption { value: string; text: string; disabled: boolean }

/** one field: a plain value with a form control's face */
export class DriveField {
  readonly id: string; readonly kind: FieldKind; readonly spec: FieldSpec;
  private v: string; private on: boolean; private ls = new Map<string, Listener[]>(); private watchers: (() => void)[] = [];
  disabled = false; hidden = false; options: FieldOption[];
  constructor(spec: FieldSpec) { this.spec = spec; this.id = spec.id; this.kind = spec.kind; this.v = spec.kind === 'check' ? 'on' : String(spec.def); this.on = spec.def === true;
    this.options = (spec.opts ?? []).map(([value, text]) => ({ value, text, disabled: false })); }
  get value(): string { return this.v; } set value(v: string) { if (this.kind === 'check') return; const s = String(v); if (s === this.v) return; this.v = s; this.tell(); }
  get checked(): boolean { return this.on; } set checked(v: boolean) { if (!!v === this.on) return; this.on = !!v; this.tell(); }
  /** a button's text (the panel's); a sink for the drive's writes elsewhere */
  get textContent(): string { return this.spec.label; } set textContent(t: string) { if (this.kind === 'button') { (this.spec as { label: string }).label = t; this.tell(); } }
  /** an option added (a select's), or a group's options put first */
  add(o: { value: string; text: string }): void { this.options = this.options.filter(x => x.value !== o.value); this.options.push({ value: o.value, text: o.text, disabled: false }); if (this.options.length === 1 && !this.v) this.v = o.value; this.tell(); }
  prepend(...nodes: unknown[]): void { const got: FieldOption[] = [];
    for (const n of nodes) { const list = n && typeof (n as Element).querySelectorAll === 'function' ? Array.from((n as Element).querySelectorAll('option')) : [n];
      for (const o of list as { value?: string; text?: string }[]) if (o && typeof o.value === 'string') got.push({ value: o.value, text: o.text ?? o.value, disabled: false }); }
    this.options = [...got, ...this.options.filter(x => !got.some(g => g.value === x.value))]; this.tell(); }
  /** options (or groups of options) added after the ones there (the drive's car list adds its groups this way) */
  append(...nodes: unknown[]): void { const got: FieldOption[] = [];
    for (const n of nodes) { const list = n && typeof (n as Element).querySelectorAll === 'function' ? Array.from((n as Element).querySelectorAll('option')) : [n];
      for (const o of list as { value?: string; text?: string }[]) if (o && typeof o.value === 'string') got.push({ value: o.value, text: o.text ?? o.value, disabled: false }); }
    this.options = [...this.options.filter(x => !got.some(g => g.value === x.value)), ...got]; if (!this.v && this.options.length) this.v = this.options[0]!.value; this.tell(); }
  addEventListener(type: string, f: Listener): void { const a = this.ls.get(type) ?? []; a.push(f); this.ls.set(type, a); }
  removeEventListener(type: string, f: Listener): void { this.ls.set(type, (this.ls.get(type) ?? []).filter(g => g !== f)); }
  /** an event sent to the field's listeners (the form control's dispatchEvent: the type is all that is read) */
  dispatchEvent(e: { type: string }): boolean { const ev: FieldEvent = { type: e.type, target: this, currentTarget: this, preventDefault() { /* nothing to prevent */ }, stopPropagation() { /* none */ } };
    for (const f of [...(this.ls.get(e.type) ?? [])]) f(ev); return true; }
  /** the form control's own calls that mean nothing here */
  blur(): void { /* no focus */ } focus(): void { /* no focus */ } setAttribute(): void { /* no attributes */ }
  /** the row the control stood in: the field itself (its `hidden` hides it in the panel) */
  closest(): DriveField { return this; }
  /** the panel's hook: told on each change of the value, the options or the text */
  watch(f: () => void): void { this.watchers.push(f); }
  private tell(): void { for (const f of this.watchers) f(); } }

/** the drive's fields and its sinks */
export class DriveFields {
  private m = new Map<string, DriveField>(); private sinks = new Map<string, HTMLElement>();
  constructor(specs: readonly FieldSpec[] = DRIVE_FIELDS) { for (const s of specs) this.m.set(s.id, new DriveField(structuredClone(s))); }
  has(id: string): boolean { return this.m.has(id); }
  get(id: string): DriveField | undefined { return this.m.get(id); }
  get all(): DriveField[] { return [...this.m.values()]; }
  /** a field set as a person would: changed only when it differs, its listeners told (change; a range also input) */
  set(id: string, v: boolean | string | number): void { const f = this.m.get(id); if (!f || f.disabled) return;
    if (f.kind === 'check') { if (f.checked === !!v) return; f.checked = !!v; f.dispatchEvent({ type: 'change' }); return; }
    if (f.value === String(v)) return; f.value = String(v); if (f.kind === 'range') f.dispatchEvent({ type: 'input' }); f.dispatchEvent({ type: 'change' }); }
  /** a field's value as read (a check's on or off) */
  read(id: string): string | boolean | undefined { const f = this.m.get(id); return !f ? undefined : f.kind === 'check' ? f.checked : f.value; }
  /** a place the drive writes text into (a detached element; the panel shows it) */
  sink(id: string): HTMLElement { let e = this.sinks.get(id); if (!e) { e = document.createElement('div'); e.id = id; this.sinks.set(id, e); } return e; } }

/** the plain debug panel (the developers' mode, the drive's page of its own): every field by its tab as a form control
 *  bound both ways, the buttons, and the sinks of the race tab and the notes. Shown while the body has `drawer-open` */
export function mountPanel(host: HTMLElement, F: DriveFields): HTMLElement {
  const box = document.createElement('aside'); box.className = 'dbg'; box.setAttribute('aria-label', '개발 패널');
  const mk = <K extends keyof HTMLElementTagNameMap>(t: K, cls = '', text = ''): HTMLElementTagNameMap[K] => { const e = document.createElement(t); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
  const sections = new Map<string, HTMLElement>();
  for (const [tab, name] of DRIVE_TABS) { const d = mk('details'); d.dataset.tab = tab; if (tab === 'drive') d.open = true; d.append(mk('summary', '', name)); sections.set(tab, d); box.append(d); }
  for (const f of F.all) { const sec = sections.get(f.spec.tab); if (!sec) continue; const row = mk('div', 'dbg-row'), lab = mk('label', '', f.spec.label);
    if (f.kind === 'button') { const b = mk('button', 'dbg-btn', f.spec.label); b.type = 'button'; b.addEventListener('click', () => f.dispatchEvent({ type: 'click' })); f.watch(() => { b.textContent = f.spec.label; }); row.append(b); sec.append(row); continue; }
    let input: HTMLInputElement | HTMLSelectElement;
    if (f.kind === 'select') { const s = mk('select'); const opts = () => { s.textContent = ''; for (const o of f.options) { const op = new Option(o.text, o.value); op.disabled = o.disabled; s.add(op); } s.value = f.value; }; opts(); input = s; f.watch(opts); }
    else { const i = mk('input'); i.type = f.kind === 'check' ? 'checkbox' : f.kind === 'range' ? 'range' : 'text'; if (f.kind === 'range') { i.min = String(f.spec.min); i.max = String(f.spec.max); i.step = String(f.spec.step); }
      if (f.kind === 'check') i.checked = f.checked; else i.value = f.value; input = i; f.watch(() => { if (f.kind === 'check') i.checked = f.checked; else i.value = f.value; i.disabled = f.disabled; }); }
    input.id = f.id; lab.htmlFor = f.id; input.disabled = f.disabled;
    // the control's own events carried to the field (a page tool setting the control and dispatching works the same)
    for (const t of ['input', 'change']) input.addEventListener(t, () => { if (input instanceof HTMLInputElement && input.type === 'checkbox') f.checked = input.checked; else f.value = input.value; f.dispatchEvent({ type: t }); });
    if (f.kind === 'check') row.append(input, lab); else row.append(lab, input); row.classList.toggle('dbg-check', f.kind === 'check'); sec.append(row); }
  const race = sections.get('race'); if (race) { const pick = F.sink('pickbox'); pick.append(F.sink('picklist')); race.append(pick, F.sink('board'), F.sink('results')); }
  sections.get('track')?.append(F.sink('tracknote')); sections.get('camera')?.append(F.sink('camv')); sections.get('gfx')?.append(F.sink('livenote'));
  box.prepend(F.sink('msg')); host.append(box); return box; }

/** the panel's look: plain, on the right, over the picture while open */
export const PANEL_CSS = `
.dbg{position:fixed;top:0;right:0;bottom:0;width:min(360px,92vw);overflow-y:auto;z-index:20;background:#1d1d1b;color:#f3eee4;font:13px/1.4 'Noto Sans KR',system-ui,sans-serif;padding:8px 10px;box-sizing:border-box;display:none}
body.drawer-open .dbg{display:block}
.dbg summary{font-weight:700;padding:6px 0;cursor:pointer}.dbg details{border-bottom:1px solid #333}
.dbg-row{display:grid;gap:3px;margin:0 0 8px}.dbg-row.dbg-check{grid-template-columns:auto 1fr;align-items:center;gap:6px}
.dbg select,.dbg input[type=text]{font:inherit;background:#121212;color:inherit;border:1px solid #444;padding:3px 5px}.dbg input[type=range]{width:100%}
.dbg-btn{font:inherit;background:#333;color:inherit;border:0;padding:6px 10px;cursor:pointer;justify-self:start}
.dbg #board{list-style:none;margin:0;padding:0}.dbg #results{overflow-x:auto;font-size:11px}.dbg #msg{color:#f7b500;min-height:1.4em}
.dbg #picklist{display:grid;grid-template-columns:1fr 1fr;gap:2px 8px}.dbg [hidden]{display:none}`;
