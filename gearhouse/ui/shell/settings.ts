// The game's own settings (docs/systems/101 part 4, 설정 통합): the ones that hold for the whole game, gathered from the
// drive page's drawer (its graphics, its sound, the controls) with the screen's (the theme, motion) and kept in this
// browser. Pure: the storage is passed in, and one that throws or holds rubbish reads as the defaults. Also the save as
// a whole: every key of the game's carried out as one file, read back, or cleared.
import { CAM_DEFAULT, CABIN_FOV, isCamView, type CamView, type ShakeLevel } from '../drivecam';
import type { HeadMove } from '../../render/car/interior/rig';
import { smokeSetting, type SmokeSetting } from '../../race/smoke';
import type { SpeedFx } from '../../render/live/trails';
import { GUIDE_SETTINGS, type GuideSetting } from '../guideline';
import { DEFAULT_PALETTE, paletteOf, type PaletteId } from '../kit/tokens';
import { QUALITY_SETTINGS, type QualitySetting } from '../../render/live/quality';
import { CAR_STYLES, type CarStyle } from '../../render/live/carstyle';

/** what the helpers need of a storage (the browser's Storage has these) */
export interface KeyStore { getItem(k: string): string | null; setItem(k: string, v: string): void; removeItem(k: string): void }
export interface ListStore extends KeyStore { readonly length: number; key(i: number): string | null }

/** 'drift': the drift-game style (the live renderer's look 4, docs/systems/109 S1): outlines, drawn lines, two bands; the engines and the suspensions in their drift look too */
export type Look = 'pbr' | 'stepped' | 'baked' | 'toon' | 'drift';
/** the looks the game offers for now: the PBR looks are switched off (2026-11-25, the user's call) while the game goes the drift-game way;
 *  their code stays, and a saved 'pbr' or 'stepped' reads as the default. Put them back in this list to offer them again. */
export const LOOKS_ON = ['drift', 'toon', 'baked'] as const;
export type GlassRefl = 'off' | 'weak' | 'mid';
/** the toon glass's reflection as the renderer takes it (its `glassRefl`) */
export const GLASS_REFL: Record<GlassRefl, number> = { off: 0, weak: 0.5, mid: 1 };
export type LineWeight = 'thin' | 'normal' | 'bold';
/** 모션 블러 (docs/systems/142 item 8): off, 약하게 (a half-open 1/60 s shutter, the default), 보통 (the whole 1/60 s) */
export type MotionBlur = 'off' | 'weak' | 'mid';
/** the renderer's strength for each (ui/drive.ts DriveApi.motionBlur) */
export const MOTION_BLUR: Record<MotionBlur, number> = { off: 0, weak: 0.5, mid: 1 };
/** the scale each line weight puts on the style's line widths */
export const LINE_WEIGHT: Record<LineWeight, number> = { thin: 0.75, normal: 1, bold: 1.5 };
export interface Settings {
  graphics: { /** the live renderer (WebGL2) where the browser has it */ live: boolean; look: Look; photoGround: boolean; hdri: boolean; /** 모션 블러 (a stored true or false reads as 약하게 or off) */ blur: MotionBlur; /** 풍경 밀도: how many trees the woods have (review 181) */ scenery: 'low' | 'mid' | 'high';
    /** 유리 반사: the toon look's glass mirroring its drawn sky (docs/systems/104 A) */ glassRefl: GlassRefl;
    /** 연기 품질 (docs/systems/143 §4): 끔, 낮게, 보통 (the old 덩어리 and 부피 settings read as 보통) */ smoke: SmokeSetting;
    /** 연기 크기 (docs/systems/103): the puffs at their full cartoon size (크게) or about half (보통) */ smokeSize: 'normal' | 'big';
    /** 속도 효과: the wing tips' air streaks and the tail lamps' light trails at speed (docs/systems/114) */ speedFx: SpeedFx;
    /** 차체 음영 (docs/systems/130, 132, 141): the drift look's body in the flat three tones (default), the soft finish or the two toon bands; stored under a new key so a stored 'soft' (the old default) does not hold */ paintShade: 'band' | 'soft' | 'toon';
    /** 안쪽선 스타일 (docs/systems/132 §2): the drift look's panel lines as tone only (명암만, the default) or with the ink core (잉크, as before) */ innerLines: 'tone' | 'ink';
    /** 선 굵기: the drift-game style's lines (the outline, the character lines, the panel lines) scaled together (docs/systems/109 §5) */ lineWeight: LineWeight;
    /** 계기판 야간 조명: the instruments and dash lights glowing at night (docs/systems/127 §5) */ dashGlow: boolean;
    /** 가장자리 부드럽게: one FXAA pass over the picture (docs/systems/141 finish gap #10) */ fxaa: boolean;
    /** 차 화풍 시험 (docs/systems/143 §8): the FRL look ('frl', the default since 2026-11-30) or the old one ('base'); stored as carLook so a saved old default does not hold it back; read when a car is loaded */ carLook: CarStyle;
    /** 렌더 등급 (docs/systems/151): auto (a phone low, a computer high), high, low (a smaller shadow map, no motion blur, the resolution following the frame time) */ tier: QualitySetting };
  sound: { /** the engine and the place in the drive */ on: boolean; volume: number; /** 효과음: the drive's road, kerbs, wind, tyres and brakes against the engine (docs/systems/128) */ fx: number; /** the menus' short sounds */ ui: boolean;
    /** 배경 음악 (docs/systems/154 §3): our own music in the menus and the drive, on or off, its level apart from the engine's and the effects' */ music: boolean; musicVolume: number };
  controls: { /** the drive's screen buttons: by the screen's kind (a touch screen shows them), always, never */ touch: 'auto' | 'on' | 'off'; auto: boolean; tcs: boolean; assist: boolean; /** docs/systems/131: steering against the front axle's travel */ pathSteer: boolean; progressive: boolean;
    /** the ignition (docs/systems/110 G1): 직접 시동 (held start control, the default) or 자동 시동 (running at once, as before); stalling a manual box (off: it never stalls) */ ignition: 'direct' | 'auto'; stall: boolean;
    /** the driving HUD (docs/systems/110 G3): the touch controls' size (0.7..1.4) and opacity (0.35..1), the left-handed layout, the manual box's lever or +/- buttons */ hudSize: number; hudAlpha: number; leftHand: boolean; shifter: 'lever' | 'buttons';
    /** 주행 가이드라인 (docs/systems/133 §5): by the race difficulty (쉬움 the whole line, 보통 near the corners, 어려움 the brake boards), off, the boards only, the whole line */ guide: GuideSetting;
    /** 진동 (docs/systems/142 item 5): the phone shakes at a crash, on a kerb, at a gear change (where the browser can) */ vibrate: boolean;
    /** 점검 창 (docs/systems/152): the HUD's top view of the tyres' and brakes' temperatures; auto: on in the developers' mode */ inspector: 'auto' | 'on' | 'off'; /** 핸들 회전 범위 (lock to lock; 'car': the car's own) */ wheelLock: 'car' | '540' | '720' | '1080' };
  screen: { theme: 'auto' | 'light' | 'dark'; /** fewer moving things (the fades, the turntable) */ calm: boolean;
    /** the interface's palette (docs/systems/110 G2, ui/kit/tokens.ts): 공방 녹색 (the default), 공구함 빨강, 콘크리트 회색 */ palette: PaletteId };
  /** the sandbox's rules (alpha 0.12): the technologies held to their years (docs/systems/101 1-2 ⑦; off, and in 0.12
   *  only shown as the engine designer's year tags) */
  sandbox: { eraLimit: boolean;
    /** 시대 잠금 풀기 (alpha 0.2, docs/systems/115 §2-5): the 2000s' hyper rungs (H1-H3) open in the builder's class pick */ eraOpen: boolean;
    /** alpha 0.13 (M4): the developers' physics switch: the kinematic suspension (race/kin.ts) or the rules before it */ physics: 'kinematic' | 'old' };
  /** the drive's camera (alpha 0.12, ui/drivecam.ts): the view last chosen, by the C key, its button or the pause menu */
  camera: { view: CamView;
    /** the cockpit's view (docs/systems/118 D1): 운전석 시야 (vertical degrees, 50..75), 머리 움직임 (the head's sway: 끔, 아주 약하게, 약하게, 보통), the HUD's steering wheel drawn in that view as well (off: hidden, the real wheel is in sight) */
    fov: number; head: HeadMove; hudWheel: boolean;
    /** 카메라 흔들림 (docs/systems/142 item 2): off, 약하게, 보통 */ shake: ShakeLevel;
    /** the defaults' round the view was stored in: 2 since the near chase became the default (docs/systems/142 item 1), so a
     *  far chase stored only as the old default moves to it once; a choice made after that stays */ rev: number };
}
export const SETTINGS_KEY = 'gearhouse.settings.v1';
export const DEFAULTS: Settings = {
  graphics: { live: true, look: 'drift', photoGround: true, hdri: true, blur: 'weak', scenery: 'mid', glassRefl: 'mid', smoke: 'normal', smokeSize: 'big', speedFx: 'mid', lineWeight: 'normal', paintShade: 'band', innerLines: 'tone', dashGlow: true, fxaa: true, tier: 'auto', carLook: 'frl' },
  sound: { on: false, volume: 0.7, fx: 0.8, ui: false, music: true, musicVolume: 0.5 },
  controls: { touch: 'auto', auto: true, tcs: true, assist: false, pathSteer: true, progressive: false, ignition: 'direct', stall: true, hudSize: 1, hudAlpha: 0.55, leftHand: false, shifter: 'lever', guide: 'auto', vibrate: true, inspector: 'auto', wheelLock: 'car' },
  screen: { theme: 'auto', calm: false, palette: DEFAULT_PALETTE },
  sandbox: { eraLimit: false, eraOpen: false, physics: 'kinematic' },
  camera: { view: CAM_DEFAULT, fov: CABIN_FOV.def, head: 'subtle', hudWheel: false, shake: 'mid', rev: 2 },
};

const obj = (v: unknown): Record<string, unknown> => v && typeof v === 'object' && !Array.isArray(v) ? v as Record<string, unknown> : {};
const bool = (v: unknown, d: boolean) => typeof v === 'boolean' ? v : d;
const one = <T>(v: unknown, of: readonly T[], d: T): T => of.includes(v as T) ? v as T : d;
const unit = (v: unknown, d: number) => typeof v === 'number' && Number.isFinite(v) ? Math.max(0, Math.min(1, v)) : d;
const within = (v: unknown, lo: number, hi: number, d: number) => typeof v === 'number' && Number.isFinite(v) ? Math.max(lo, Math.min(hi, v)) : d;
/** any value made into settings: the fields it has right, the rest the defaults */
export function asSettings(v: unknown): Settings { const o = obj(v), g = obj(o.graphics), s = obj(o.sound), c = obj(o.controls), sc = obj(o.screen), sb = obj(o.sandbox), cm = obj(o.camera), D = DEFAULTS;
  return {
    graphics: { live: bool(g.live, D.graphics.live), look: one(g.look, LOOKS_ON, D.graphics.look), photoGround: bool(g.photoGround, D.graphics.photoGround), hdri: bool(g.hdri, D.graphics.hdri), blur: g.blur === true ? 'weak' : g.blur === false ? 'off' : one(g.blur, ['off', 'weak', 'mid'] as const, D.graphics.blur), scenery: one(g.scenery, ['low', 'mid', 'high'] as const, D.graphics.scenery), glassRefl: one(g.glassRefl, ['off', 'weak', 'mid'] as const, D.graphics.glassRefl), smoke: smokeSetting(g.smoke), smokeSize: one(g.smokeSize, ['normal', 'big'] as const, D.graphics.smokeSize), speedFx: one(g.speedFx, ['off', 'weak', 'mid'] as const, D.graphics.speedFx), lineWeight: one(g.lineWeight === 'heavy' ? 'bold' : g.lineWeight, ['thin', 'normal', 'bold'] as const, D.graphics.lineWeight), paintShade: one(g.paintShade, ['band', 'soft', 'toon'] as const, D.graphics.paintShade), innerLines: one(g.innerLines, ['tone', 'ink'] as const, D.graphics.innerLines), dashGlow: bool(g.dashGlow, D.graphics.dashGlow), fxaa: bool(g.fxaa, D.graphics.fxaa), carLook: one(g.carLook, CAR_STYLES, D.graphics.carLook), tier: one(g.tier, QUALITY_SETTINGS, D.graphics.tier) },
    sound: { on: bool(s.on, D.sound.on), volume: unit(s.volume, D.sound.volume), fx: unit(s.fx, D.sound.fx), ui: bool(s.ui, D.sound.ui), music: bool(s.music, D.sound.music), musicVolume: unit(s.musicVolume, D.sound.musicVolume) },
    controls: { touch: one(c.touch, ['auto', 'on', 'off'] as const, D.controls.touch), auto: bool(c.auto, D.controls.auto), tcs: bool(c.tcs, D.controls.tcs), assist: bool(c.assist, D.controls.assist), pathSteer: bool(c.pathSteer, D.controls.pathSteer), progressive: bool(c.progressive, D.controls.progressive),
      ignition: one(c.ignition, ['direct', 'auto'] as const, D.controls.ignition), stall: bool(c.stall, D.controls.stall),
      hudSize: within(c.hudSize, 0.7, 1.4, D.controls.hudSize), hudAlpha: within(c.hudAlpha, 0.35, 1, D.controls.hudAlpha), leftHand: bool(c.leftHand, D.controls.leftHand), shifter: one(c.shifter, ['lever', 'buttons'] as const, D.controls.shifter), guide: one(c.guide, GUIDE_SETTINGS, D.controls.guide), vibrate: bool(c.vibrate, D.controls.vibrate), inspector: one(c.inspector, ['auto', 'on', 'off'] as const, D.controls.inspector), wheelLock: one(c.wheelLock, ['car', '540', '720', '1080'] as const, D.controls.wheelLock) },
    screen: { theme: one(sc.theme, ['auto', 'light', 'dark'] as const, D.screen.theme), calm: bool(sc.calm, D.screen.calm), palette: paletteOf(sc.palette) },
    sandbox: { eraLimit: bool(sb.eraLimit, D.sandbox.eraLimit), eraOpen: bool(sb.eraOpen, D.sandbox.eraOpen), physics: one(sb.physics, ['kinematic', 'old'] as const, D.sandbox.physics) }, camera: { view: isCamView(cm.view) && !(cm.view === 'far' && cm.rev !== 2) ? cm.view : D.camera.view, fov: Math.round(within(cm.fov, CABIN_FOV.min, CABIN_FOV.max, D.camera.fov)), head: one(cm.head, ['off', 'subtle', 'weak', 'normal'] as const, D.camera.head), hudWheel: bool(cm.hudWheel, D.camera.hudWheel), shake: one(cm.shake, ['off', 'weak', 'mid'] as const, D.camera.shake), rev: 2 } }; }
export function loadSettings(st: KeyStore | null): Settings { try { const t = st?.getItem(SETTINGS_KEY); return asSettings(t ? JSON.parse(t) : null); } catch { return asSettings(null); } }
/** kept; false when the storage keeps nothing */
export function saveSettings(st: KeyStore | null, s: Settings): boolean { try { if (!st) return false; st.setItem(SETTINGS_KEY, JSON.stringify(s)); return true; } catch { return false; } }

// ---- the save as a whole: every key of the game's (they all start 'gearhouse.') ----
export const SAVE_PREFIX = 'gearhouse.';
const keysOf = (st: ListStore): string[] => { const ks: string[] = []; for (let i = 0; i < st.length; i++) { const k = st.key(i); if (k?.startsWith(SAVE_PREFIX)) ks.push(k); } return ks; };
/** the whole save as one file's text (null when the storage cannot be read) */
export function exportAll(st: ListStore | null, now = new Date()): string | null { try { if (!st) return null; const keys: Record<string, string> = {};
  for (const k of keysOf(st).sort()) { const v = st.getItem(k); if (v !== null) keys[k] = v; } return JSON.stringify({ game: 'gearhouse', saved: now.toISOString(), keys }, null, 1); } catch { return null; } }
/** a save file read back over what is kept (its keys written; others left): how many keys, or null when it is not a save */
export function importAll(st: KeyStore | null, text: string): number | null { let o: Record<string, unknown>; try { o = obj(JSON.parse(text)); } catch { return null; }
  if (o.game !== 'gearhouse') return null; const keys = Object.entries(obj(o.keys)).filter(([k, v]) => k.startsWith(SAVE_PREFIX) && typeof v === 'string') as [string, string][];
  let n = 0; for (const [k, v] of keys) { try { st?.setItem(k, v); n++; } catch { /* storage full or refused: the rest tried */ } } return n; }
/** everything of the game's cleared: how many keys went */
export function resetAll(st: ListStore | null): number { try { if (!st) return 0; const ks = keysOf(st); for (const k of ks) st.removeItem(k); return ks.length; } catch { return 0; } }

// ---- the bundles (docs/systems/145 §5): the players' settings screen shows one three-step choice where the detailed
// fields were; each step sets a few fields at once. A step is lit only when every field it sets holds its value (set by
// hand in the developers' tab otherwise: no step lit). The middle steps are the defaults ----
/** 품질: the renderer's costly finishes (the smoke's quality follows, unless the smoke is off) */
export const QUALITY: readonly Partial<Settings['graphics']>[] = [
  { blur: 'off', fxaa: false, photoGround: false, hdri: false, scenery: 'low', glassRefl: 'off', dashGlow: false, tier: 'low' },
  { blur: 'weak', fxaa: true, photoGround: true, hdri: true, scenery: 'mid', glassRefl: 'mid', dashGlow: true, tier: 'auto' },
  { blur: 'mid', fxaa: true, photoGround: true, hdri: true, scenery: 'high', glassRefl: 'mid', dashGlow: true, tier: 'high' } ];
/** 보조: easy, normal, hard (the gearbox, the traction aid, the steering aids, the line, the ignition and stalling) */
export const ASSIST: readonly Partial<Settings['controls']>[] = [
  { auto: true, tcs: true, pathSteer: true, assist: true, progressive: true, guide: 'full', ignition: 'auto', stall: false },
  { auto: true, tcs: true, pathSteer: true, assist: false, progressive: false, guide: 'auto', ignition: 'direct', stall: true },
  { auto: false, tcs: false, pathSteer: false, assist: false, progressive: false, guide: 'markers', ignition: 'direct', stall: true } ];
const stepIn = <T extends object>(ps: readonly Partial<T>[], now: T): number | null => { for (let i = 0; i < ps.length; i++) if (Object.entries(ps[i]!).every(([k, v]) => (now as Record<string, unknown>)[k] === v)) return i; return null; };
export const qualityStep = (s: Settings): number | null => stepIn(QUALITY, s.graphics);
export const assistStep = (s: Settings): number | null => stepIn(ASSIST, s.controls);
export function setQuality(s: Settings, i: number): void { const p = QUALITY[Math.max(0, Math.min(2, i))]!; Object.assign(s.graphics, p); if (s.graphics.smoke !== 'off') s.graphics.smoke = i === 0 ? 'low' : 'normal'; }
export function setAssist(s: Settings, i: number): void { Object.assign(s.controls, ASSIST[Math.max(0, Math.min(2, i))]!); }
/** a value within lo..hi as ten cells (1..10) and back */
export const toCells = (v: number, lo: number, hi: number): number => Math.max(1, Math.min(10, Math.round(1 + (v - lo) / (hi - lo) * 9)));
export const fromCells = (n: number, lo: number, hi: number): number => lo + (Math.max(1, Math.min(10, n)) - 1) / 9 * (hi - lo);
