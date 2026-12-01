// The test drive at Millbrook (review 85, step 4): drive one car round the Outer Circuit, seen from a fixed 40-degree
// height and following the car. The track is drawn from its data each frame (concrete shaded by the banking's height,
// its joints and edges, the bridges); the car is its 3D mesh baked at the track's scale; the physics runs at 200 Hz.
// Keys: up/W throttle, down/S brake, left/right or A/D steer, space handbrake, Q/E gears (manual), M automatic or
// manual, R back on the track. Lap times on the start line.
import { TRACKS, trackDef, type TrackDef } from '../race/tracks';
import type { Track } from '../race/track';
import { raceSpec, RACE_CARS, EXP_CARS, NEW_CARS, EXP_ENGINE, steering, addRaceCar } from '../race/cars';
import { designSpec } from '../race/design';
import { designMesh } from '../render/car/design';
import { preloadPkg, pkgReady, pkgMesh, pkgGauges } from '../render/car/pkg';
import { pkgCarSpec } from '../race/pkgcars';
import { isModelBase, type Design } from '../core/design';
import { MODEL_BODIES } from '../render/car/bodies';
import { makeAtlas } from '../render/live/style';
import { setPartStyle, partStyle, styleForLook } from '../render/car/powertrain';
import { dialState, stepDials, inputFromVehicle, wheelAngle, type DialState, type DialRig } from '../render/car/interior/gauges';
import { DriverMotion, poseCabin, type CabinPose, type HeadMove } from '../render/car/interior/rig';
import { decodeDesign, recordRun, designSig, KEYS, type KeyStore } from '../core/designstore';
import { Vehicle, usefulLock, pathSteer, type Controls } from '../race/vehicle';
import { TeleOverlay } from './telemetry';
import { Interp } from './interp';
import { gripCue, rumbleOf, Rumble } from './gripcue';
import { Ignition, carStartsOff, sweepValue } from '../race/ignition';
import { CarSprites, PropSprites } from '../race/sprites';
import type { Placed, Scenery } from '../race/scenery';
import { PROPS } from '../render/props/index';
import { renumber, wheelsOf, type Mesh } from '../render/car/mesh';
import { Damage } from '../race/damage';
import { loadGround, loadSky, loadProps, placeProps, loadBuildings } from '../render/live/groundtex';
import { paddockProps, pitProps, type PropPlace } from '../render/live/paddock';
import { LiveRenderer } from '../render/live/renderer';
import { groundData, fenceData } from '../render/live/ground';
import { Smoke, smokeSetting, smokeCap, type SmokeKind, type SmokeSetting, type SmokeCar } from '../race/smoke';
import { Debris } from '../race/debris';
import { fenceChunk, pieceMesh, CHUNK } from '../render/live/fence';
import { CarTrails, anchorsOf, RIBBON_FLOATS } from '../render/live/trails';
import { guideFor, guideMode, guideVerts, GuideState, type GuideData, type GuideSetting } from './guideline';
import { lineAt } from '../race/ai/line';
import { mul as m4mul, translate as m4t, rot as m4rot, scale as m4s } from '../render/live/gpu';
import texAlb from '../assets/textures/pbr/albedo.jpg';
import texNor from '../assets/textures/pbr/normal.jpg';
import texRgh from '../assets/textures/pbr/rough.jpg';
import texMeta from '../assets/textures/pbr/pbr.json';
import artMeta from '../assets/art/art.json';
import { canonical } from '../render/live/artgroups';
import artBmw from '../assets/art/bmw315.png'; import artBuick from '../assets/art/buick28.png'; import artChev from '../assets/art/chevAB28.png'; import artDodge from '../assets/art/dodgeV28.png';
import artDueA from '../assets/art/dueA21.png'; import artSSJ from '../assets/art/dueSSJ35.png'; import artFN from '../assets/art/fnTT33.png'; import artFord from '../assets/art/fordT23.png';
import artPlym from '../assets/art/plymU29.png'; import artPont from '../assets/art/pontiac29.png'; import artWillys from '../assets/art/willys27.png';
import { MESH_CARS } from '../render/car/meshcars';
import { Driver } from '../race/driver';
import { Collider } from '../race/collide';
import { Race, lapTimes, bestOf, bookFor, type Entrant, type Skill } from '../race/race';
import { oneMakeField, pkgField } from '../race/onemake';
import { DriveFields, mountPanel, PANEL_CSS } from './drivefields';
import { fieldMesh } from '../render/car/fieldmesh';
import { stockP959, stockE46, stockN33Pkg, stockAE86, PKG_STOCK } from '../core/bodies';
import { Health, WARN } from '../race/health';
import { Sound, designVoice, type Skid, type EngineVoiceSpec, type RoadKind } from './sound';
import { backfire, backfireState } from '../race/backfire';
import { exhaustTips, type ExhaustTip } from '../render/live/exhaust';
import specsData from '../data/cars/specs.json';
import { GLASS_REFL, type GlassRefl } from './shell/settings';
import { Hud, type HudRace } from './hud/hud';
import { sil } from './kit/sil';
import { lockTouch, holdOnly } from './kit/notouch';
import { LAMP_KEYS, lampState, lampSwitch, lampsLit, stepLamps } from '../render/car/lamps';
import { hudGaugeCar, wheelStyleOf } from './hud/logic';
import { DriveCam, carEyes, nextView, perspective, pedalValue, pedalStep, isCamView, CAM_VIEWS, CAM_DEFAULT, TrackShot, trackCams, camShake, shaken, SHAKE_K, type CamView, type CarEyes, type CamShot, type ShakeLevel } from './drivecam';
import { quality, setQuality as setTier } from '../render/live/quality';
import { DynRes, DYNRES_DEFAULT } from './dynres';
import { carStyle, dynResMin, FRL } from '../render/live/carstyle';
import { isDev } from './shell/dev';
import { Inspector } from './hud/inspector';
import { raceCards, cardStart, CARD_TIME, type Card } from './racecards';

/** what a page holding the drive gives it (the game's one page, ui/shell): the root its markup is in (found there even
 *  while it is taken off the page), the one renderer shared by the screens (its sky and car textures loaded by the
 *  shell), the design to drive (null: none; left out: the link's), and what going back to the design does. A page of
 *  its own (drive.page.html) gives nothing */
export interface DriveHost { root?: ParentNode; renderer?: LiveRenderer | null; design?: Design | null; onDesign?: () => void;
  /** the camera to start with (else the one kept in this browser), and told of each change (the shell keeps it in its settings) */ camera?: CamView; onCamera?: (v: CamView) => void;
  /** the game's bodies only (docs/systems/113 V0): the car list holds the design alone (the stock car when none), and a race is a one-make */ oneMake?: boolean;
  /** the one-make's field (docs/systems/145 U4): the package cars ('pkg', race/onemake.ts pkgField: the game's, the stock car
   *  the first package car) or the 959s ('p959', with the old cars on) */ field?: 'pkg' | 'p959';
  /** the plain debug panel of the drive's fields (drivefields.ts): the page of its own has it, the game's only in the developers' mode */ panel?: boolean }
export interface DriveApi { /** the world held still (its picture kept) and on again */ pause(): void; resume(): void; readonly paused: boolean;
  /** the car put back behind the line (a race started again) */ restart(): void; /** another design driven (null: the car list's first) */ useDesign(d: Design | null): void;
  setTrack(id: string): void; readonly track: string; /** a race with these entrants and laps (the race tab's own fields) */ race(o: { opp?: number; lineup?: string; laps?: number; mode?: string }): void;
  /** the race on (or done), null in practice */ readonly raceNow: Race | null; /** the player's engine's state as the screens write it (docs/systems/110 G1) */ readonly engine: string;
  /** the track's materials and props loaded (or failed) */ readonly ready: Promise<void>; readonly drawerOpen: boolean; drawer(open: boolean): void;
  /** the camera (drivecam.ts): the view now, and the views this car can have */ camera: CamView; readonly cameras: CamView[];
  /** 속도 효과's strength (render/live/trails.ts SPEED_FX: 0 off .. 1 보통) */ speedFx: number;
  /** the cockpit's view (docs/systems/118 D1): its vertical field of view (degrees), the head's sway, the HUD's wheel drawn in it */ cabinFov: number; headMove: HeadMove; cabinHudWheel: boolean;
  /** docs/systems/142: 모션 블러 (0 off, 0.5 약하게, 1 보통), 카메라 흔들림 (ui/drivecam.ts ShakeLevel), 진동 (the phone's) */ motionBlur: number; shake: ShakeLevel; vibrate: boolean; /** docs/systems/152: the inspector (the car's tyres and brakes from above) shown */ inspector: boolean;
  /** the drive's state (ui/drivefields.ts): a field set as a person would (its listeners told when it changes), and read */ set(id: string, v: boolean | string | number): void; get(id: string): string | boolean | undefined }
// The drive below is one function's body, mounted once on its markup; it is not indented, so its lines read as before.
export function mountDrive(H: DriveHost = {}): DriveApi {
const R = H.root ?? document;
lockTouch(document);   // no selection, callout, loupe, zoom or scroll from a long press (ui/kit/notouch.ts)
for (const el of Array.from(R.querySelectorAll('#pad, #insp'))) holdOnly(el);
let twDeg = NaN; const twEl = R.querySelector<HTMLElement>('#tw');   /* the touch wheel, its icon's last turn (twIcon) */
/** the drive's state: plain fields where the old drawer's form was (ui/drivefields.ts) */
const F = new DriveFields();
/** the stock car driven where none is given: the first package car with the package field, else the 959 */
const stockOf = (): Design => H.field === 'pkg' ? PKG_STOCK[0]!() : stockP959();
/** a field by its id, else the page's element, else a sink (a detached element the debug panel shows: the race board, the notes) */
const $ = <T extends HTMLElement>(id: string) => (F.get(id) ?? (R === document ? document.getElementById(id) : R.querySelector(`#${id}`)) ?? F.sink(id)) as unknown as T;
// the track (review 162): Millbrook, the Ashcombe Park road course or the Speed Bowl, chosen on the page (kept in this browser)
const TRACK_KEY = 'gearhouse.drive.track';
let TD: TrackDef = trackDef((() => { try { return localStorage.getItem(TRACK_KEY) ?? 'millbrook'; } catch { return 'millbrook'; } })()), T: Track = TD.make();
const startOf = (t: Track) => t.spec.landmarks.find(l => l.kind === 'line')!.s;
const cv = $<HTMLCanvasElement>('view'), main = cv.getContext('2d')!; let ctx = main;
/** the driving telemetry (docs/systems/131 step 0): F8, or ?telemetry in the address */ const tele = new TeleOverlay(document.body);
// the layer behind the player's car: the ground, the scenery and the other cars, smeared along the motion; the car stays sharp
const bg = document.createElement('canvas'), bgx = bg.getContext('2d')!; /** the period's pictures (review 129): 0 none, 1 a 1930s newsreel, 2 a 1990s broadcast; strength; the newsreel at 18 frames a second */
let fxMode = 0, fxK = 1, filmRate = true, heldAt = -1; const held = document.createElement('canvas');
const lampSt = lampState(); let lampsOn = false, photoOn = true, hdriOn = true, blurOn = true, lastCamX = 0, lastCamY = 0, shake = 0;
let SP = Math.sin(30 * Math.PI / 180), CP = Math.cos(30 * Math.PI / 180), pitchDeg = 30; const DT = 1 / 200; let START = startOf(T);
let VW = 768, VH = 432, mm = 50;                                               // the picture's own pixels, millimetres a pixel
const st = { auto: true, assist: false, /** docs/systems/131 item 1: steering against the front axle's travel */ pathSteer: true, tcs: true, pilot: false, chase: false, progressive: false, cine: false, free: false, /** docs/systems/110 G1 */ ignition: 'direct' as 'direct' | 'auto', stall: true };
const turning = () => st.chase || st.free;
// ---- the cameras (alpha 0.12): the perspective chase (near, the default; far), the bonnet, the driver's seat, the
// trackside cameras, beside the orthographic view from above (turning with the car). C or the camera button goes round them ----
const CAM_KEY = 'gearhouse.drive.camera', dcam = new DriveCam(), eyesOf = new WeakMap<Mesh, CarEyes>();
let camView: CamView = H.camera ?? (() => { try { const v = localStorage.getItem(CAM_KEY); return isCamView(v) ? v : CAM_DEFAULT; } catch { return CAM_DEFAULT; } })(), camShot: CamShot | null = null;
// ---- the cinematic view (docs/systems/142 item 6): the television's trackside cameras, each on its stand off the edge,
//      panning and zooming with the car, cutting to the next as it goes by (ui/drivecam.ts TrackShot) ----
let TCAMS = trackCams(T); const tshot = new TrackShot(); let camCut = false;
/** the camera's shake (docs/systems/142 item 2): the setting's strength, a crash's blow ringing out */ let shakeK = SHAKE_K.mid, crashK = 0;
/** 모션 블러 (docs/systems/142 item 8): 0 off, 0.5 약하게, 1 보통 */ let mbLevel = 0.5;
/** the phone's vibration (docs/systems/142 item 5): crashes, kerbs, gear changes */ let vibOn = true, vibKerb = 0, vibGear = 1, vibAt = 0;
const vibrate = (ms: number) => { if (!vibOn || st.pilot || clock - vibAt < 0.06) return; vibAt = clock; try { navigator.vibrate?.(ms); } catch { /* not allowed: silent */ } };
let snd: Sound | null = null, lastS = 0, lastGear = 1, lastV = 0, wasAir = false; const steam: { x: number; y: number; z: number; r: number; a: number }[] = []; let pilot = new Driver(T), camAng = Math.PI / 2, wheelTurn = 0;   // camAng: the world heading that shows as up the screen let pilot = new Driver(T);
let lookAt: [number, number, number] | null = null;   // a fixed point the camera looks at (page tests: tools set it through __drive.look)
let car!: Vehicle, sprites!: CarSprites, carId = 'chevAB28', camX = 0, camY = 0, camZ = 0;
const keys = new Set<string>(), input = { steer: 0, throttle: 0, brake: 0, hand: 0 }; let manualGear = 1, revHold = 0;
// docs/systems/110 G3: the cartoon HUD (ui/hud): the controls' drawings, the gear lever's drag, the car's own tachometer
const HUD = new Hud(R, { shift: d => press(d > 0 ? 'e' : 'q') });
// the on-screen steering wheel (review 169): dragged round like a wheel, ±135° to full lock; let go, it springs back
let wheelHeld = false, wheelSteer = 0;
{ const tw = document.getElementById('tw') as HTMLElement | null; if (tw) { let a0 = 0, s0 = 0; const ang = (e: PointerEvent) => { const r = tw.getBoundingClientRect(); return Math.atan2(e.clientX - (r.left + r.width / 2), -(e.clientY - (r.top + r.height / 2))); };
  const show = () => { tw.setAttribute('aria-valuenow', (-wheelSteer).toFixed(2)); };   /* the icon's turn: the car's own wheel angle, set with the HUD's frame (twIcon) */
  tw.addEventListener('pointerdown', e => { e.preventDefault(); tw.setPointerCapture(e.pointerId); wheelHeld = true; a0 = ang(e); s0 = wheelSteer; });   /* a0: the last angle seen; the turn is added up a step at a time, so going past half a turn does not flip it */
  tw.addEventListener('pointermove', e => { if (!wheelHeld) return; const a = ang(e); let d = a - a0; d = Math.atan2(Math.sin(d), Math.cos(d)); a0 = a; s0 = Math.max(-1, Math.min(1, s0 - d / (135 * Math.PI / 180))); wheelSteer = s0; show(); });   /* review 171: stops at the lock and stays there; turning back moves it at once */
  const up = () => { wheelHeld = false; const back = () => { if (wheelHeld) return; wheelSteer *= 0.7; if (Math.abs(wheelSteer) < 0.01) wheelSteer = 0; show(); if (wheelSteer) requestAnimationFrame(back); }; requestAnimationFrame(back); };
  tw.addEventListener('pointerup', up); tw.addEventListener('pointercancel', up); tw.addEventListener('lostpointercapture', up); tw.addEventListener('contextmenu', e => e.preventDefault()); } }
const skids: { x: number; y: number; z: number; a: number }[] = [], puffs: { x: number; y: number; z: number; r: number; a: number; vx: number; vy: number }[] = [];
let lapStart = -1, lastLap = 0, bestLap = 0, clock = 0, prevS = 0, msg = '', msgT = 0, lapsDone = 0, hotNow = false;
// ---- the lap's delta (docs/systems/145 U4): this lap's time at each 20 m of the lap against the best lap's at the same place ----
const TRACE_M = 20; let traceCur: number[] = [], traceBest: number[] = [], traceBestT = 0;
/** how far into the lap the player's car is (m from the line) */
const lapDist = () => { const L = T.length; return ((car.s - START) % L + L) % L; };
/** this lap's time so far kept at its place; the delta to the best lap there (null: no best lap yet) */
function lapDelta(): number | null { const t = race ? (() => { const me = race!.player!; return race!.clock - (me.lapAt.length <= 1 ? me.start : me.lapAt[me.lapAt.length - 1]!); })() : clock - lapStart;
  const d = lapDist(), i = Math.floor(d / TRACE_M); if (traceCur[i] === undefined && !(t < 5 && d > T.length / 2)) traceCur[i] = t;   /* a place passed first: kept; a grid behind the line not this lap's */
  const b = traceBest[i]; return b === undefined || !traceBestT ? null : t - b; }
/** a lap done (t s): its trace kept when it is the best; the lap's time shown under the clock (docs/systems/145 §4-5: 2 s) */
function lapTrace(t: number) { const best = !traceBestT || t < traceBestT; if (best && traceCur.length > 2) { traceBest = traceCur; traceBestT = t; } traceCur = []; HUD.lapDone(t, best && lapsDone > 0, clock); lapsDone++; }
// a race: the entrants and their pictures (the player's car is `car`, its pictures `sprites`)
let SCN: Scenery = TD.scenery(T), COL = Collider.of(T, SCN);   /* the edge's barriers and the woods' trunks, struck (docs/systems/111 T3) */ const propSprites = new Map<string, PropSprites>(); const train = { d: -1, wait: 40 };
const propPic = (kind: string, arg?: number) => { const key = arg ? `${kind}@${arg}` : kind; let p = propSprites.get(key); if (!p) { const f = PROPS[kind]; if (!f) return null; p = new PropSprites(f(arg), mm, pitchDeg); propSprites.set(key, p); } return p; };
let race: Race | null = null; const others = new Map<Entrant, CarSprites>(); let raceSeed = 7;
// race numbers (review 96): the player's from the page, the others' 1, 2, 3... by the entry list, skipping the player's;
// laid on the cars' number decals (only cars with number discs show them)
let myNum = '6';
const meshOf = (id: string, num: string) => renumber(MESH_CARS.find(c => c.id === id)!.mesh(), num);
const numOf = (e: Entrant): string => { if (!race) return myNum; let k = 0; for (const x of race.cars) { if (x === race.player) continue; k++; if (String(k) === myNum) k++; if (x === e) return String(k); } return myNum; };
// ---- the live renderer (review 99): the scene drawn every frame by WebGL2, where the browser has it; the baked pictures otherwise ----
const glCanvas = H.renderer?.canvas ?? document.createElement('canvas'); let live: LiveRenderer | null = null, liveFence = -1;
/** where the photographed props (drums, tyres, tables) stand at this track's pits */
const propPlaces = (): PropPlace[] => { const W2 = T.spec.width / 2; if (SCN.edge) return []; /* docs/systems/111 T1: the pits' things gone with the pits */ return TD.id === 'millbrook' ? paddockProps() : TD.id === 'road' ? pitProps(1938, { s0: START - 200, n: 8, off: W2 + 30 }, { s: START - 215, off: W2 + 12 }, { s: START, off: W2 + 4 }) : pitProps(1991, { s0: START - 120, n: 4, off: W2 + 30 }, { s: START - 140, off: W2 + 12 }, { s: START, off: W2 + 4 }); };
let propBase: Record<string, { min: number[]; max: number[] }> | null = null;
const loads: Promise<unknown>[] = [];   // the track's materials and props, for a host waiting on them
if (!H.renderer) setTier('auto');   // the page of its own: the device's tier (docs/systems/151; ?q=low|high)
try { live = H.renderer ?? new LiveRenderer(glCanvas); live.setGround(groundData(T, SCN, START, TD.groundStep)); live.setTrack(T.length, T.spec.width, T.spec.joints, START, rubberLine(T)); const L0 = live; loads.push(loadGround(L0, matchMedia('(pointer: coarse)').matches ? 512 : 1024).catch(e => console.warn('ground materials', e))); if (!H.renderer) void loadSky(L0).catch(e => console.warn('sky', e)); loads.push(loadProps(L0, () => ({ T, places: propPlaces() })).then(b => { propBase = b; }).catch(e => console.warn('props', e))); loads.push(loadBuildings(L0).catch(e => console.warn('building materials', e))); } catch (e) { console.warn('live renderer unavailable', e); live = null; }
// the PBR detail textures (Poly Haven, CC0): loaded once, laid on when ready
if (live && !H.renderer) { const L = live, im = [texAlb, texNor, texRgh].map(src => { const i = new Image(); i.src = src; return i; });
  void Promise.all(im.map(i => i.decode())).then(() => L.setTextures(im[0]!, im[1]!, im[2]!, (texMeta as { layers: { size_m: number; luma_mean: number; rough_mean: number }[] }).layers)).catch(e => console.warn('textures', e)); }
// the cars' age in the live picture (review 104): the player's set on the page, its dirt growing as it is driven (fast on
// the grass); the others' by their entry, a mixed field
const smoke = new Smoke();   /* the live picture's smoke (docs/systems/143 §4: FR Legends puffs) */
/** 연기 품질 (docs/systems/143 §4): the setting; the puffs kept, the bits and the balls' depth by it and the device (a phone: a coarse pointer) */
let smokeQ: SmokeSetting = 'normal'; const smokeNow = () => smokeQ, smokePhone = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
const smokeSet = (v: unknown) => { smokeQ = smokeSetting(v); const c = smokeCap(smokeQ, smokePhone); if (c.max) smoke.cap = c.max; else smoke.clear(); smoke.sphere = c.sphere; smoke.bits = smokeQ === 'normal'; }; smokeSet('normal');
let burn: { t: number; p: number[]; q: number[] } | null = null;   /* a test's burnout (__drive.burnout): the car held still, full throttle */
const myWear: [number, number, number] = [0, 0, 0]; let dirtGrows = true, wearTick = 0;
/** the user's "상대는 녹슨 효과 없이": the rivals in clean paint (no rust, fading or dirt); the player's own car keeps its wear */
const CLEAN: [number, number, number] = [0, 0, 0], wearOf = (c: Vehicle): [number, number, number] => c === car ? myWear : CLEAN;
// each car's 2D art (its part model's views), laid on its mesh in the live picture (review 105), loaded when first wanted
const ART: Record<string, string> = { bmw315: artBmw, buick28: artBuick, chevAB28: artChev, dodgeV28: artDodge, dueA21: artDueA, dueSSJ35: artSSJ, fnTT33: artFN, fordT23: artFord, plymU29: artPlym, pontiac29: artPont, willys27: artWillys };
const artAsked = new WeakSet<object>(); let artOn = true, raysOn = true, texK = 1, lightK = 1, mbK = 1.6, aoK = 1, reflK = 1.3, bloomK = 1, deep = 1, day = 1, dof = 0.5, outW = 1, outK = 1, inK = 1, innerOn: 'auto' | 'on' | 'off' = 'auto';   /* the outline (review 110) */
/** 속도 효과 (docs/systems/114): its strength (render/live/trails.ts SPEED_FX; the game's setting through DriveApi.speedFx), each car's
 *  trails (begun again with another mesh), the smoke about its tail (smoothed), their clock and this frame's vertices */
/** the driving guideline (docs/systems/133 §5, ui/guideline.ts): its data for the player's car (worked out in an idle
 *  moment once a track, car and tyres, then cached), for which (track, car, tyres), the setting, the corners' record, this frame's vertices */
let guideG: GuideData | null = null, guideFor3: unknown[] = [], guideSet: GuideSetting = 'auto', guideV = new Float32Array(0); const guideSt = new GuideState(), guideOut: number[] = [];
function guideNow(): { v: Float32Array; n: number } | undefined { const who = [T, car, car.tyre];
  if (who.some((x, k) => x !== guideFor3[k])) { guideFor3 = who; guideG = null; guideSt.reset(); const want = who;
    const work = () => { if (want.every((x, k) => x === guideFor3[k])) { try { guideG = guideFor(T, car); } catch { guideG = null; } } };
    const ric = (globalThis as { requestIdleCallback?: (f: () => void, o?: { timeout: number }) => number }).requestIdleCallback; if (ric) ric(work, { timeout: 1500 }); else setTimeout(work, 200); }
  const G = guideG, mode = guideMode(guideSet, $<HTMLSelectElement>('skill').value as 'easy' | 'normal' | 'hard'); if (!G || mode === 'off' || st.pilot) return undefined;
  const len = G.L.n * G.L.ds, s = ((car.s % len) + len) % len; guideSt.step(G, Math.floor(s / G.L.ds) % G.L.n, car.speed, car.off - lineAt(G.L, G.L.off, s));
  guideOut.length = 0; const n = guideVerts(G, T, car.s, car.speed, mode, guideSt, guideOut); if (guideV.length < guideOut.length) guideV = new Float32Array(guideOut.length * 2); guideV.set(guideOut); return { v: guideV, n: n }; }
/** for the pictures (tools/ref/guideshot.mjs): the car put down at track distance s, offset off, speed v; the guideline's data */
(globalThis as { __guide?: unknown }).__guide = { place(s: number, off: number, v: number) { car.place(s, off, v); }, get G() { return guideG; } };
let speedFxK = 1, fxClock = 0; /** the speed effects' strength as drawn: the look trial's lighter share (render/live/carstyle.ts) */ const fxK3 = () => speedFxK * (carStyle.mode === 'frl' ? FRL.speedFx : 1); const trailsOf = new WeakMap<Vehicle, { m: Mesh; t: CarTrails; smoke: number }>(); let trailV = new Float32Array(0); const trailOut: number[] = [];
let toonB = 3, toonS = 0.55, glassRefl = 1;   /* the toon look (review 92): its bands, how far its shade's hue moves; its glass's reflection (doc 104 A) */
function artFor(L: LiveRenderer, g: ReturnType<LiveRenderer['car']>, id: string, M: import('../render/car/mesh').Mesh) { if (artAsked.has(g) || !ART[id] || !M.names?.some(Boolean)) return; artAsked.add(g);   // only a mesh with its parts named can take it
  const meta = artMeta as unknown as { mm: number; groups: string[]; cars: Record<string, { C: number; views: Record<string, number[]> }> }, groups = M.names!.map(n => n ? meta.groups.indexOf(canonical(n)) + 1 : 0);
  void fetch(ART[id]!).then(r => r.blob()).then(b => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })).then(bm => L.setArt(g, bm, { mm: meta.mm, ...meta.cars[id]! }, groups)).catch(e => console.warn('art', e)); }
/** a car with a rising wing drawn from its mesh built with the wing up (review 125), made once per car */
const wingMeshes = new Map<Mesh, Mesh>();
/** pop-up head lamps raised while the lamps are on (review 144): the cars whose mesh takes the lamps as its second argument */
const POPUP = new Set(['diablo', 'nsx', 'f355', 'f355f1']), lampMeshes = new Map<Mesh, Mesh>();
function lampsUp(id: string, base: Mesh): Mesh { let m = lampMeshes.get(base); if (!m) { const e = MESH_CARS.find(c => c.id === id), f = e?.mesh as ((spin?: number, lamps?: number) => Mesh) | undefined; m = f ? renumber(f(0, 1), myNum) : base; lampMeshes.set(base, m); } return m; }
function wingUp(id: string, base: Mesh): Mesh {   /* a design's mesh takes the lamps second, its active wing fourth (render/car/design.ts) */
  let m = wingMeshes.get(base); if (!m) { const des = DESIGN && id === DESIGN.id ? DESIGN.d : null, e = MESH_CARS.find(c => c.id === id), f = e?.mesh as ((spin?: number, wing?: number) => Mesh) | undefined;
    m = des ? renumber(designMesh(des, 0, 0, 1, 1), myNum) : f ? renumber(f(0, 1), myNum) : base; wingMeshes.set(base, m); } return m; }
// ---- a design from the parts builder (docs/systems/98, B4): ?design=<the design as base64url JSON>, or ?design=stored
// (the builder's last test drive kept in this browser). Its physics made from it (race/design.ts), its body from the car
// kit (render/car/design.ts, pop-up lamps on both bases); offered first in the car list and chosen; its runs (its best
// lap at each track, the top speed it reached) recorded under the design for the builder's readouts ----
const STORE: KeyStore | null = (() => { try { return localStorage; } catch { return null; } })();
/** a design made a car of the lists (the same design again: its car replaced) */
function addDesign(d: Design): { d: Design; id: string } { const P = d.pkg ? pkgReady(d.pkg) : null, spec = P ? pkgCarSpec(d, P) : designSpec(d), model = isModelBase(d.body.base);
  // a Blender package car (docs/systems/139 §2-3e): its package's mesh (the race model, its close-up one on it), built once; a
  // package not fetched yet (the shell fetches it before the drive) drives on the design's own body meanwhile
  let pm: Mesh | null = null;
  if (d.pkg && !P) void preloadPkg(d.pkg).then(D => { if (!D || DESIGN?.d !== d) return; DESIGN = addDesign(d); if (!race) choose(carId); });   /* fetched: the package's own car put in its place */
  const mc = { id: spec.id, name: d.name, mesh: P ? () => (pm ??= pkgMesh(P.pkg, P.files, { paint: d.body.paint, base: P.base, gauges: pkgGauges(P.pkg, { redline: spec.redline }) })) : (spin?: number, lamps?: number) => designMesh(d, spin, lamps, 0, 1, { topKmh: spec.topKmh }) }   /* the powertrain at detail 1: the driving scene kept light (the builder draws 2) */; addRaceCar(spec);
  const i = MESH_CARS.findIndex(c => c.id === spec.id); if (i >= 0) MESH_CARS[i] = mc; else MESH_CARS.push(mc);
  EXP_ENGINE[spec.id] = { kind: 'ohv', layout: d.engine.layout }; if (!model) POPUP.add(spec.id); carId = spec.id;
  return { d, id: spec.id }; }
/** a model-built body's cabin (the 959's): its dials' faces drawn for the design into the style's atlas (render/car/bodies.ts gauges), once a design */
let atlasFor = '';
function cabinAtlas(L: LiveRenderer) { const d = DESIGN?.d; if (!d || atlasFor === designSig(d)) return;
  if (d.pkg) { const P = pkgReady(d.pkg), g = P ? pkgGauges(P.pkg, { redline: pkgCarSpec(d, P).redline }) : null; if (!g) return; atlasFor = designSig(d); L.setAtlas(makeAtlas(1024, g)); return; }   /* a package's live cluster (render/car/pkg.ts withCluster) */
  if (!isModelBase(d.body.base)) return; atlasFor = designSig(d); L.setAtlas(makeAtlas(1024, MODEL_BODIES[d.body.base].gauges(d, designSpec(d).topKmh))); }
/** a cabin's needles (docs/systems/109 S4/S5): each car's readings stepped toward its state, the ignition's sweep on the
 *  revs and the speed, every needle at rest while the ignition is off (race/ignition.ts) */
const dialSt = new WeakMap<Vehicle, DialState>();
/** the steering wheel's lock-to-lock range (deg): the player's pick (the drive's field, then the design's interior), else the package's own, else 540 */
/** a picture's held steering wheel angle (deg, left +; null: the drive's) */
let wheelHold: number | null = null;
function wheelLockOf(): number { const f = Number(F.read('wheellock')); if (f) return f; const d = DESIGN?.d; if (d?.interior?.wheelLock) return d.interior.wheelLock;
  const P = d?.pkg ? pkgReady(d.pkg) : null, w = P?.pkg.interior?.wheel_lock; return typeof w === 'number' ? w : 540; }
function dialsOf(c: Vehicle, rig: DialRig | undefined, dt: number, drive = false): Float32Array | null { if (!rig) return null;
  let s = dialSt.get(c); if (!s || s.v.length !== rig.dials.length) { s = dialState(rig); dialSt.set(c, s); }
  const E = c.engine, i = inputFromVehicle(c, { boostBar: c.spec.tech?.turbo?.boost ?? 0, idle: c.spec.idle }, { fuel: 0.7 }), sw = E.gaugeSweep;
  if (!rig.cabin) i.steer = c === car && wheelHold !== null ? wheelHold * Math.PI / 180 : wheelAngle(c.steer / Math.max(1e-3, c.spec.steerLock * Math.PI / 180), wheelLockOf());   /* a cabin with no driver (a package's): its wheel turned by the steering's share of its lock times the range */
  if (!E.ignition) i.on = false; else { i.on = true; if (sw > 0) { i.rpm = sweepValue(i.rpm ?? 0, sw, 0, c.spec.redline + 400); i.kmh = sweepValue(i.kmh ?? 0, sw, 0, c.spec.topKmh || 300); } }
  const v = stepDials(s, rig, i, dt); if (drive && rig.cabin) driveCabin(c, rig, i, dt); return v; }
/** the driver (docs/systems/118 D2-D4): posed for the player's car and the nearest few others (CABIN_NEAR), the rest
 *  sitting still with the wheel straight; the head left out in the player's own cockpit view */
const motionOf = new WeakMap<Vehicle, { m: DriverMotion; travel: number; pose: CabinPose | null }>(), CABIN_NEAR = 3; let headMove: HeadMove = 'subtle', cabinHudWheel = false;
function driveCabin(c: Vehicle, rig: DialRig, i: ReturnType<typeof inputFromVehicle>, dt: number) { let r = motionOf.get(c); if (!r) { r = { m: new DriverMotion(), travel: 0, pose: null }; motionOf.set(c, r); }
  const tv = (c.travel[0]! + c.travel[1]! + c.travel[2]! + c.travel[3]!) / 4; i.bump = dt > 0 ? Math.max(-1, Math.min(1, (tv - r.travel) / dt)) : 0; r.travel = tv;
  i.steer = c.sw; r.m.move = c === car ? headMove : 'subtle'; r.pose = r.m.step(dt, i, rig.cabin!); }
function cabinBones(c: Vehicle, rig: DialRig | undefined, v: Float32Array | null): Float32Array | null { const r = motionOf.get(c); if (!rig?.cabin || !r?.pose) return null;
  r.pose.hideHead = c === car && camView === 'cabin' && !!camShot && perspective(camView); return poseCabin(rig, v, r.pose); }
/** the player's driver's head as the cockpit's camera takes it */
const headOf = () => { const P = motionOf.get(car)?.pose; return P?.eye ? { eye: P.eye, yaw: P.head[0], pitch: P.head[1] } : undefined; };
let DESIGN: { d: Design; id: string } | null = H.oneMake ? addDesign(H.design ?? stockOf()) : H.design !== undefined ? (H.design ? addDesign(H.design) : null) : (() => { let q: string | null = null;
  /* a package car's stock design on the page of its own (docs/systems/139 §2-3e; the preview's pictures): ?pkg=e46, ?pkg=n33 or ?pkg=ae86 */
  try { const k = new URLSearchParams(location.search).get('pkg'); if (k === 'e46' || k === 'n33' || k === 'ae86') return addDesign(k === 'e46' ? stockE46() : k === 'ae86' ? stockAE86() : stockN33Pkg()); } catch { /* no address */ }
  try { q = new URLSearchParams(location.search).get('design'); if (q === 'stored' || q === '') q = STORE?.getItem(KEYS.testDrive) ?? null; } catch { q = null; }
  if (!q) return null; const d = decodeDesign(q); if (!d) { console.warn('design: the link holds no design'); return null; } return addDesign(d); })();
let dTop = 0, dTopKept = 0, dTopAt = -Infinity;
/** the design's run recorded: a lap done (s), or the top speed now and then as it climbs */
function designRun(lap?: number) { if (!DESIGN || carId !== DESIGN.id) return; dTop = Math.max(dTop, car.speed * 3.6);
  if (lap) { recordRun(STORE, DESIGN.d, { topKmh: dTop, lap: { trackId: trackKey(), track: TD.label, t: lap } }); dTopKept = dTop; }
  else if (dTop > dTopKept + 1 && performance.now() - dTopAt > 2000) { recordRun(STORE, DESIGN.d, { topKmh: dTop }); dTopKept = dTop; dTopAt = performance.now(); } }
addEventListener('pagehide', () => { if (DESIGN && dTop > dTopKept) recordRun(STORE, DESIGN.d, { topKmh: dTop }); });
/** the later technology's readouts (review 125): boost, ABS working, the wing up, the drive's split */
function techHud(): string { const X = car.spec.tech; if (!X) return ''; let o = '';
  if (X.turbo) o += `<span>부스트 ${(car.boost * X.turbo.boost).toFixed(2)} bar</span>`;
  if (X.drive) { const f = X.drive.vary ? car.awdF : X.drive.front; o += `<span>4WD ${Math.round(f * 100)}:${Math.round((1 - f) * 100)}${X.drive.vary ? ' 가변' : ''}</span>`; }   // a variable clutch's share as it is now
  if (X.abs) o += `<span class="${car.absOn ? 'hot' : ''}">ABS${car.absOn ? ' 작동' : ''}</span>`;
  if (X.wing) o += `<span>윙 ${car.wing > 0.5 ? '올림' : '내림'}</span>`;
  if (X.tcs) o += `<span class="${car.tcsOn ? 'hot' : ''}">TCS${car.tcsOn ? ' 작동' : ''}</span>`;   /* review 153: the NSX's own traction control, and its VTEC cam */
  if (X.gearbox === 'f1') o += `<span class="${car.shifting ? 'hot' : ''}">F1${car.shifting ? ' 변속' : ''}</span>`;   /* review 158 */
  if (X.gearbox === 'auto') o += `<span class="${car.shifting ? 'hot' : ''}">자동${car.shifting ? ' 변속' : car.atLock > 0.9 ? ' 록업' : ` 미끄럼 ${Math.round(Math.max(0, 1 - car.atSR) * 100)} %`}</span>`;   /* docs/systems/119 K4: the converter's slip, its lock-up */
  if (X.damp) o += `<span>댐퍼 ${car.damperMode === 'sport' ? '스포츠' : '컴포트'}</span>`;
  if (X.vtec) o += `<span class="${car.vtecHigh ? 'hot' : ''}">가변 캠${car.vtecHigh ? ' 고속' : ''}</span>`;
  if (X.ground) o += `<span>다운포스 ${Math.round(0.5 * 1.2 * car.speed * car.speed * X.ground.clA / 9.81)} kg</span>`; return o; }
/** where the cars' tyres lay their rubber (review 122): the test driver's line in a fast car, a metre at a time */
function rubberLine(T: import('../race/track').Track): Float32Array { const d = new Driver(T), v = new Vehicle(raceSpec('dueSSJ35'), T).place(0, 0, 0); d.drive(v); return Float32Array.from({ length: Math.round(T.length) }, (_, s) => d.lineAt(s)); }
const liveOK = !!live; let liveR = live; let look: 'baked' | 'stepped' | 'pbr' | 'split' | 'toon' | 'drift' = 'pbr';   /* the light and materials: the baked pictures' stepped light, or physically based (review 102) */
function drawLive(el: number) { const L = live!; cabinAtlas(L);
  if (++wearTick % 30 === 0 && document.activeElement?.id !== 'wdirt') $<HTMLInputElement>('wdirt').value = myWear[2].toFixed(2);   /* the dirt slider follows the dirt */
  if (broken.size !== liveFence) { liveFence = broken.size; for (const k of [...fenceGpu.keys()]) if (dirtyChunks.has(k)) fenceGpu.delete(k); dirtyChunks.clear(); }
  if (glCanvas.width !== VW || glCanvas.height !== VH) { glCanvas.width = VW; glCanvas.height = VH; }   /* set only on a change: setting it reallocates the drawing buffer (docs/systems/151) */
  const list = race ? race.cars.map(e => ({ c: e.car, sp: e.driver ? others.get(e)! : sprites, turn: e.wheelTurn })) : [{ c: car, sp: sprites, turn: wheelTurn }];
  if (DAMAGE) for (const { c, sp } of list) bend(c, sp.mesh, L); else for (const { c } of list) c.hits.length = 0;
  const near = new Set([car, ...list.map(e => e.c).filter(c => c !== car).sort((a, b) => Math.hypot(a.x - car.x, a.y - car.y) - Math.hypot(b.x - car.x, b.y - car.y)).slice(0, CABIN_NEAR)]);   /* whose drivers move */
  const cars = list.map(({ c, sp, turn }, k) => ({ wear: wearOf(c), g: (() => { const M = dmg.get(c)?.M ?? (c.wing > 0.5 ? wingUp(c.spec.id, sp.mesh) : lampsOn && POPUP.has(c.spec.id) ? lampsUp(c.spec.id, sp.mesh) : sp.mesh), g = L.car(M); artFor(L, g, c.spec.id, M); return g; })(), tyres: c.rings, ...(() => { const b = c.base; return { x: b[0], y: b[1], z: b[2] - (c.rings[0]!.rest + c.rings[2]!.rest) / 2 }; })(),   /* the body where it is in 3D (review 120), drawn lower by the tyres' standing give */ yaw: c.yaw, roll: c.rollW + c.roll * 0.5, pitch: c.pitchW, travel: c.travel, camber: c.camber, steerL: c.steerAt(0), steerR: c.steerAt(1), spin: turn, player: c === car, brakeT: c.brakeT, lamps: lampsOn ? 1 : 0, brake: c === car && input.brake > 0.1, ...(c === car ? (() => { const l = lampsLit(lampSt); return { high: l.high, turn: [l.left, l.right] as [boolean, boolean] }; })() : {}) })).map((q, k) => { const c = list[k]!.c, rig = q.g.dials?.rig, d = dialsOf(c, rig, el, near.has(c)); return { ...q, dials: d, cabin: near.has(c) ? cabinBones(c, rig, d) : null }; });
  const props: import('../render/live/renderer').LiveProp[] = [...SCN.props, ...trainCars()].flatMap(q => { const f = PROPS[q.kind]; return f ? [{ g: L.prop(q.arg ? `${q.kind}@${q.arg}` : q.kind, () => f(q.arg)), x: q.x, y: q.y, z: q.z ?? 0, h: q.heading }] : []; });
  // the fence (review 112): solid, in chunks near the camera, lit, shadowed and outlined as everything else; its loose pieces
  { const near = T.locate(camX, camY, car.s).s, nC = Math.ceil(T.length / CHUNK); for (let d = -5; d <= 5; d++) for (const side of [-1, 1]) { const c = ((Math.floor(near / CHUNK) + d) % nC + nC) % nC, key = `${side}:${c}`;
      let f = fenceGpu.get(key); if (f === undefined) { const ch = fenceChunk(T, side, c, fenceOk); f = ch ? { g: L.car(ch.mesh), m: m4mul(m4t(...ch.origin), m4s(1 / 1000)), x: ch.origin[0], y: ch.origin[1] } : null; fenceGpu.set(key, f); }
      if (f) props.push({ g: f.g, x: f.x, y: f.y, z: 0, h: 0, m: f.m, outline: 1 }); }
    for (const p of debris3.pieces) { if (p.kind === 'part') { const g = L.prop(p.key!, () => p.mesh!), sh = Math.min(1, p.life / 1.5) / 1000;   /* a part come off a car: its own mesh (the mesh's x runs back from the nose) */
        props.push({ g, x: p.x, y: p.y, z: p.z, h: 0, outline: 1, key: `d${p.id}`, m: m4mul(m4t(p.x, p.y, p.z), m4mul(m4rot('z', p.yaw), m4mul(m4rot('y', p.pitch), m4mul(m4rot('x', p.roll), new Float32Array([-sh, 0, 0, 0, 0, sh, 0, 0, 0, 0, sh, 0, 0, 0, 0, 1]))))) }); continue; }
      const g = L.prop(`fence_${p.kind}`, () => pieceMesh(p.kind as 'post' | 'rail')), shrink = Math.min(1, p.life / 1.5), sx = (p.kind === 'rail' ? p.len : 1) * shrink / 1000;
      props.push({ g, x: p.x, y: p.y, z: p.z, h: 0, outline: 1, key: `d${p.id}`, m: m4mul(m4t(p.x, p.y, p.z), m4mul(m4rot('z', p.yaw), m4mul(m4rot('y', p.pitch), m4mul(m4rot('x', p.roll), new Float32Array([sx, 0, 0, 0, 0, shrink / 1000, 0, 0, 0, 0, shrink / 1000, 0, 0, 0, 0, 1]))))) }); } }
  // the smoke: exhaust from the tail when the throttle is opened hard low in the revs (rich old engines); then a step
  list.forEach(({ c }, k) => { const q = cars[k]!; tyreAt.set(c, [0, 1, 2, 3].map(i => { const w = q.g.wheels.find(w => w.front === i < 2 && (w.hub[1] > 0) === (i % 2 === 0)); return w ? [(q.g.len / 2 - w.hub[0]) / 1000, w.hub[1] / 1000, q.x - c.x, q.y - c.y] : null; })); });   /* where the tyres are drawn: the smoke starts there */
  const vc: SmokeCar[] = list.map(({ c }, k) => ({ x: cars[k]!.x, y: cars[k]!.y, z: cars[k]!.z, yaw: c.yaw, vx: c.v[0], vy: c.v[1], len: cars[k]!.g.len / 1000, width: cars[k]!.g.width, height: cars[k]!.g.height }));   /* the cars as the smoke sees them: they bore through it */
  // the exhaust (docs/systems/128): the rich smoke when the throttle is opened hard low in the revs (old engines), and the
  // backfire's flames on their real triggers (race/backfire.ts); both only from a running engine, at the exhaust's tips
  { const run = car.health.running && car.engine.fuelled, k0 = Math.max(0, list.findIndex(e => e.c === car)), tips = tipsOf(car, cars[k0]!, list[k0]!.sp.mesh);
    if (run && input.throttle > 0.7 && car.rpm < car.spec.hpRpm * 0.6 && Math.random() < 0.25) for (const p of tips) { const z = T.height(car.s, car.off); smoke.emit('exhaust', p.x, p.y, p.z, p.d[0] * 2 + car.v[0] * 0.6, p.d[1] * 2 + car.v[1] * 0.6, 0.3 / Math.sqrt(tips.length), 1, z); }
    const pop = backfire(bfState, { running: run, rpm: car.rpm, redline: car.spec.redline, throttle: st.pilot ? 0.7 : input.throttle, gear: car.gear, dt: el });
    if (pop > 0) { flameLeft = 0.04 + 0.05 * pop; snd?.voice('me', voiceOf(carId)).pop(pop); }
    if (flameLeft > 0) { flameLeft -= el; for (const p of tips) smoke.flame(p.x + p.d[0] * 0.06, p.y + p.d[1] * 0.06, p.z + p.d[2] * 0.06); }   /* each frame at the tips where the body is now: the flame rides with the car */
    smoke.cars = vc; smoke.step(Math.min(0.05, el)); }
  // the speed effects: each car's anchors recorded where it is drawn, the ribbons through their recent places
  fxClock += el; trailOut.length = 0;
  if (speedFxK > 0) list.forEach(({ c, sp }, k) => { const q = cars[k]!; let r = trailsOf.get(c); if (!r || r.m !== sp.mesh) { r = { m: sp.mesh, t: new CarTrails(anchorsOf(sp.mesh, q.g.lamps.filter(l => l.flag === 2).map(l => l.c))), smoke: 0 }; trailsOf.set(c, r); }
    const sk = Math.max(skidOf(c, 2).amount, skidOf(c, 3).amount); r.smoke += (sk - r.smoke) * Math.min(1, el * 3);   /* a sliding tail is a smoking one: its streaks thin */
    r.t.step(fxClock, { len: q.g.len, x: q.x, y: q.y, z: q.z, yaw: q.yaw, roll: q.roll, pitch: q.pitch, kmh: c.speed * 3.6, brake: c === car ? input.brake : Math.max(0, Math.min(1, (-c.ax - 2) / 6)), smoke: r.smoke }, fxK3(), day, trailOut); });
  if (trailV.length < trailOut.length) trailV = new Float32Array(trailOut.length * 2); trailV.set(trailOut); const trails = { v: trailV, n: trailOut.length / RIBBON_FLOATS };
  const smokeDraw = smoke.pack(camShot?.fov ? camShot.eye : null, el);   /* the puffs as drawn: cut back near the eye, the veil sprung */
  const S = camShot, view = S ? { x: S.at[0], y: S.at[1], z: S.at[2], ang: S.ang, pitch: S.pitch, W: VW, H: VH, cy: 0.5, eye: S.eye, fov: S.fov, near: S.near, cut: camCut, inkNear: camView === 'cabin' && eyes().seat ? 2.2 : 0,
      /* the scale at the car (the outlines' and the ground's specks' size by it) */ mm: Math.max(4, Math.min(130, Math.round(Math.max(4, Math.hypot(S.eye[0] - car.x, S.eye[1] - car.y)) * 2 * Math.tan(S.fov * Math.PI / 360) / VH * 1000))) }
    : { x: camX, y: camY, z: camZ, ang: turning() ? camAng : Math.PI / 2, pitch: pitchDeg, mm, W: VW, H: VH, cy: st.chase ? 0.66 : 0.55 };
  ctx = main; main.clearRect(0, 0, VW, VH); let drewGl = false;
  if (look === 'split') {   // the three looks side by side, the same moment: each a third of the picture, its name over it
    const w3 = Math.floor(VW / 3), names = ['기존 (단계 조명)', 'PBR 단계화', 'PBR 연속'];
    for (let k = 0; k < 3; k++) { L.render(view, cars, props, skids, { glass: 0.8, look: k, art: artOn, rays: raysOn, texK, lightK, aoK, reflK, bloomK, deep, day, photoGround: photoOn, hdri: hdriOn, dof, mb: blurOn ? mbLevel * mbK / 1.6 : 0, mbDt: el, outW, outK, inner: innerOn === 'auto' ? undefined : innerOn === 'on', inK, smoke: smokeNow() === 'off' ? undefined : smokeDraw }); main.drawImage(glCanvas, k * w3, 0, w3, VH, k * w3, 0, w3, VH); }
    main.fillStyle = 'rgba(0,0,0,0.55)'; main.fillRect(0, VH - 20, VW, 20); main.fillStyle = '#f2ead6'; main.font = '11px sans-serif'; main.textAlign = 'center';
    for (let k = 0; k < 3; k++) main.fillText(names[k]!, k * w3 + w3 / 2, VH - 6); main.fillStyle = '#000'; for (let k = 1; k < 3; k++) main.fillRect(k * w3 - 1, 0, 2, VH); main.textAlign = 'left'; }
  else if (fxMode === 1 && filmRate && clock - heldAt < 1 / 18 && held.width === VW && heldAt <= clock) { /* the hand-cranked camera: 18 frames a second, the picture held between */ }
  else { L.render(view, cars, props, skids, { glass: 0.8, look: look === 'stepped' ? 1 : look === 'pbr' ? 2 : look === 'toon' ? 3 : look === 'drift' ? 4 : 0, toonBands: toonB, toonShade: toonS, glassRefl, art: artOn, rays: raysOn, texK, lightK, aoK, reflK, bloomK, deep, day, photoGround: photoOn, hdri: hdriOn, dof, mb: blurOn && quality.tier !== 'low' && carStyle.mode !== 'frl' ? mbLevel * mbK / 1.6 : 0, mbDt: el, outW, outK, inner: innerOn === 'auto' ? undefined : innerOn === 'on', inK, smoke: smokeNow() === 'off' ? undefined : smokeDraw, fx: fxMode, fxK, fxPx: Math.max(1, Math.round(VH / 480)), trails, guide: guideNow() }); heldAt = clock; drewGl = true;
    if (fxMode === 1 && filmRate) { if (held.width !== VW || held.height !== VH) { held.width = VW; held.height = VH; } held.getContext('2d')!.drawImage(glCanvas, 0, 0); } }   /* the picture kept aside only for the hand-cranked camera's held frames (docs/systems/151: one full-screen copy less) */
  if (look !== 'split') main.drawImage(drewGl ? glCanvas : held, 0, 0);
  if (smoke.veil > 0 && smokeNow() !== 'off') { main.fillStyle = `rgba(248,248,248,${smoke.veil})`; main.fillRect(0, 0, VW, VH); }   /* the eye inside a leader's smoke: a thin white veil (docs/systems/143 §4.6) */
  drawDebris(el);
  if (car.speed > 30) { main.globalAlpha = Math.min(1, (car.speed - 30) / 30) * 0.35; main.fillStyle = vignette(); main.fillRect(0, 0, VW, VH); main.globalAlpha = 1; }   /* the gradient made once a picture size */
}

/** the speed's dark vignette, its strength set by the alpha it is drawn with (made once a picture size) */
let vigG: CanvasGradient | null = null, vigAt = '';
function vignette(): CanvasGradient { const k = `${VW}x${VH}`; if (vigG && vigAt === k) return vigG; const g = main.createRadialGradient(VW / 2, VH / 2, VH * 0.35, VW / 2, VH / 2, VW * 0.62); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,1)'); vigG = g; vigAt = k; return g; }
function choose(id: string) { carId = id; dcam.reset(); propSprites.clear(); broken.clear(); debris.length = 0; debris3.pieces.length = 0; fenceGpu.clear(); const spec = raceSpec(id), m = MESH_CARS.find(c => c.id === id)!;
  car = COL.equip(new Vehicle(spec, T)); car.auto = st.auto; car.place(START + 30, 0, 0); manualGear = 1; ignite(false);
  sprites = new CarSprites(meshOf(id, myNum), mm, pitchDeg, spec.steerLock * Math.PI / 180, { outline: 3, glass: 0.8 }, matchMedia('(pointer: coarse)').matches ? 1200 : 2400); sprites.prepare([0]); (live ? 0 : sprites.work(500)); sprites.prepare([-1, 1, -2, 2, -3, -4, -5]); camAng = car.yaw;
  car.damperMode = $<HTMLSelectElement>('damper').value as 'sport' | 'comfort'; pilot = new Driver(T); lapStart = -1; lastLap = 0; bestLap = 0; lapsDone = 0; traceCur = []; traceBest = []; traceBestT = 0; skids.length = 0; puffs.length = 0; say(`${spec.name} · 출발선 뒤에서 시작${car.engine.fuelled ? '' : ' · 시동: I/Enter 길게 (화면 버튼: 시동)'}`); }
/** the player's car's ignition (docs/systems/110 G1, race/ignition.ts): off on a practice run in the direct mode, running in a race and in the automatic mode */
function ignite(inRace: boolean) { car.engine = new Ignition(carStartsOff(st.ignition, inRace) ? 'off' : 'running', Math.floor(Math.random() * 1e9)); if (!carStartsOff(st.ignition, inRace)) car.rpm = Math.max(car.rpm, car.spec.idle); else car.rpm = 0; engineMode(); }
function engineMode() { car.engine.auto = st.ignition === 'auto'; car.engine.stallable = st.stall; }
const ENGINE_SAY: Partial<Record<string, string>> = { catch: '시동이 걸렸습니다', stall: '시동이 꺼졌습니다 — I/Enter 길게 눌러 다시 시동', off: '엔진을 껐습니다', crankStop: '' };
function say(t: string) { msg = t; msgT = 3; }
// ---- the world to the picture ----
// world to picture: the camera turned so that the heading camAng points up the screen (fixed camera: north up)
let cA = 0, sA = 1; const turnCam = () => { const a = (turning() ? camAng : Math.PI / 2) - Math.PI / 2; cA = Math.cos(a); sA = Math.sin(a); };
const P = (x: number, y: number, z: number): [number, number] => { const dx = x - camX, dy = y - camY, rx = dx * cA + dy * sA, ry = -dx * sA + dy * cA; return [rx * 1000 / mm + VW / 2, (-ry * SP - (z - camZ) * CP) * 1000 / mm + VH * (st.chase ? 0.66 : 0.55)]; };
const sx = (x: number, y = camY) => P(x, y, 0)[0], sy = (y: number, z: number, x = camX) => P(x, y, z)[1]; void sx; void sy;
function drawTrack() {
  // grass, with a little texture fixed to the ground
  ctx.fillStyle = '#5d7348'; ctx.fillRect(0, 0, VW, VH);
  const cell = 2.4, reach = Math.hypot(VW, VH / SP) * mm / 2000 + 4, gx0 = Math.floor((camX - reach) / cell), gx1 = Math.ceil((camX + reach) / cell), rng = (a: number, b: number) => { let h = (a * 374761393 + b * 668265263) >>> 0; h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0; return (h >>> 8) / 16777216; };
  const vy0 = camY - reach, vy1 = camY + reach;
  for (let gx = gx0; gx <= gx1; gx++) for (let gy = Math.floor(vy0 / cell); gy <= Math.ceil(vy1 / cell); gy++) { const v = rng(gx, gy); if (v < 0.55) continue; const [X, Y] = P(gx * cell + rng(gy, gx) * cell, gy * cell, 0); if (X < -2 || Y < -2 || X > VW || Y > VH) continue; ctx.fillStyle = v > 0.85 ? '#6b8253' : '#53683f'; ctx.fillRect(Math.round(X), Math.round(Y), 2, 1); }
  // the ground's own features: the paddock's gravel and the mown strip, the railway's ballast and rails, the river
  const poly = (pts: [number, number][], fill: string) => { ctx.fillStyle = fill; ctx.beginPath(); pts.forEach(([x, y], i) => { const [X, Y] = P(x, y, 0); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.closePath(); ctx.fill(); };
  for (const a of SCN.areas) poly(a.pts, a.kind === 'apron' ? '#a49a83' : '#6a8452');
  for (const l of SCN.lines) { const near = l.pts.some(([x, y]) => Math.abs(x - camX) < reach + 40 && Math.abs(y - camY) < reach + 40); if (!near) continue;
    const band = (w: number, col: string) => { ctx.strokeStyle = col; ctx.lineWidth = w * 1000 / mm; ctx.lineJoin = 'round'; ctx.beginPath(); l.pts.forEach(([x, y], i) => { const [X, Y] = P(x, y, 0); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.stroke(); };
    if (l.kind === 'river') { band(l.width + 3, '#4b5c3b'); band(l.width, '#5b7a86'); band(l.width * 0.4, '#6c8c98'); }
    else if (l.kind === 'rail') { band(l.width, '#8a7f6e'); for (let k = 0; k + 1 < l.pts.length; k++) { const [x0, y0] = l.pts[k]!, [x1, y1] = l.pts[k + 1]!, dx = x1 - x0, dy = y1 - y0, n = Math.hypot(dx, dy), ux = dx / n, uy = dy / n;
        if (Math.abs(x0 - camX) > reach + 40 || Math.abs(y0 - camY) > reach + 40) continue; ctx.strokeStyle = '#5a4a3a'; ctx.lineWidth = 1; for (let d = 0; d < n; d += 0.9) { const a = P(x0 + ux * d - uy * 1.3, y0 + uy * d + ux * 1.3, 0), b = P(x0 + ux * d + uy * 1.3, y0 + uy * d - ux * 1.3, 0); ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.stroke(); }
        for (const g of [-0.72, 0.72]) { ctx.strokeStyle = '#3c3e42'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(...P(x0 - uy * g, y0 + ux * g, 0.15)); ctx.lineTo(...P(x1 - uy * g, y1 + ux * g, 0.15)); ctx.stroke(); } } } }
  // the concrete: strips across the track from far to near, every metre in view
  const near = T.locate(camX, camY, car.s).s, W2 = T.spec.width / 2, span = 70;
  const strips: { s: number; y: number }[] = []; for (let d = -span; d <= span; d += 1) { const s = near + d, n = T.at(s); strips.push({ s, y: -(n.x - camX) * sA + (n.y - camY) * cA }); }
  strips.sort((a, b) => b.y - a.y);   // far first
  for (const { s } of strips) { const L = 9; for (let k = 0; k < L; k++) { const o0 = -W2 + k * 2 * W2 / L, o1 = o0 + 2 * W2 / L;
      const p = [T.point(s, o0), T.point(s, o1), T.point(s + 1.05, o1), T.point(s + 1.05, o0)], z = (p[0]!.z + p[1]!.z) / 2, slope = Math.abs(T.slope(s, (o0 + o1) / 2).across);
      const g = Math.round(156 + z * 5 - slope * 34);
      ctx.fillStyle = `rgb(${g},${g - 2},${g - 9})`; ctx.beginPath(); p.forEach((q, i) => { const [X, Y] = P(q.x, q.y, q.z); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.closePath(); ctx.fill(); }
    if (Math.abs((s % T.spec.joints + T.spec.joints) % T.spec.joints) < 1) { const a = T.point(s, -W2), b = T.point(s, W2); ctx.strokeStyle = 'rgba(70,66,58,0.55)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(...P(a.x, a.y, a.z)); ctx.lineTo(...P(b.x, b.y, b.z)); ctx.stroke(); }   // the expansion joints across
    // behind a banking, its earth bank falling away to the fields; the fence along both edges
    { const out = T.at((s)).k >= 0 || T.bankAt(s).b ? (T.bankAt(s).b && T.at((T.bankAt(s).b!.s0 + T.bankAt(s).b!.s1) / 2).k < 0 ? 1 : -1) : -1, H = T.height(s, out * W2) - T.bump(s);
      if (H > 0.3) { const q = [T.point(s, out * W2), T.point(s + 1.05, out * W2)], f = [T.point(s + 1.05, out * (W2 + H * 2.4)), T.point(s, out * (W2 + H * 2.4))]; ctx.fillStyle = '#4c6340'; ctx.beginPath(); ctx.moveTo(...P(q[0]!.x, q[0]!.y, H)); ctx.lineTo(...P(q[1]!.x, q[1]!.y, H)); ctx.lineTo(...P(f[0]!.x, f[0]!.y, 0)); ctx.lineTo(...P(f[1]!.x, f[1]!.y, 0)); ctx.closePath(); ctx.fill(); } }
    for (const o of [-(W2 + 1.5), W2 + 1.5]) { if (!fenceOk(Math.sign(o), Math.floor(s))) continue; const a = T.point(s, o), b = T.point(s + 1.05, o), za = T.height(s, o) + 0.9, zb = T.height(s + 1.05, o) + 0.9; ctx.strokeStyle = 'rgba(232,227,214,0.9)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(...P(a.x, a.y, za)); ctx.lineTo(...P(b.x, b.y, zb)); ctx.stroke(); }   // the fence's rail
    if (Math.round(s) % 3 === 0) for (const o of [-(W2 + 1.5), W2 + 1.5]) { if (!fenceOk(Math.sign(o), Math.floor(s))) continue; const z = T.height(s, o), [X, Y] = P(T.point(s, o).x, T.point(s, o).y, z), [, Yt] = P(T.point(s, o).x, T.point(s, o).y, z + 1); ctx.fillStyle = '#e8e3d6'; ctx.fillRect(Math.round(X), Math.round(Yt), 1, Math.max(1, Math.round(Y - Yt))); }
    for (const o of [-W2, W2]) { const a = T.point(s, o), b = T.point(s + 1.05, o); ctx.strokeStyle = '#3b3a35'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(...P(a.x, a.y, a.z)); ctx.lineTo(...P(b.x, b.y, b.z)); ctx.stroke(); } }
  // the start line
  { const a = T.point(START, -W2), b = T.point(START, W2); ctx.strokeStyle = '#f2efe6'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(...P(a.x, a.y, a.z)); ctx.lineTo(...P(b.x, b.y, b.z)); ctx.stroke(); }
  // skid marks
  for (const m of skids) { const [X, Y] = P(m.x, m.y, m.z); if (X < -4 || Y < -4 || X > VW + 4 || Y > VH + 4) continue; ctx.fillStyle = `rgba(30,28,26,${m.a})`; ctx.fillRect(Math.round(X) - 1, Math.round(Y), 3, 2); } }
function drawBridges() { for (const l of T.spec.landmarks) { if (l.kind !== 'bridge') continue; const W2 = T.spec.width / 2 + 6, a = T.point(l.s, -W2), b = T.point(l.s, W2), h = 5.5, d = T.at(l.s);
  if (Math.hypot(a.x - camX, a.y - camY) > 90) continue;
  // its shadow on the concrete, then the deck above
  ctx.fillStyle = 'rgba(20,20,18,0.35)'; const q = (s: number, o: number) => T.point(s, o);
  ctx.beginPath(); for (const [s, o] of [[l.s - 2, -W2], [l.s - 2, W2], [l.s + 3, W2], [l.s + 3, -W2]] as const) { const p = q(s, o); ctx.lineTo(...P(p.x + 2, p.y - 2, p.z)); } ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#7d756a'; ctx.strokeStyle = '#2a2622'; ctx.lineWidth = 2; ctx.beginPath(); for (const [s, o] of [[l.s - 1.5, -W2], [l.s - 1.5, W2], [l.s + 1.5, W2], [l.s + 1.5, -W2]] as const) { const p = q(s, o); ctx.lineTo(...P(p.x, p.y, h + Math.max(a.z, b.z))); } ctx.closePath(); ctx.fill(); ctx.stroke(); void d; } }
// ---- the inspector (docs/systems/152): on by default in the developers' mode; the game's settings set it (ui/shell/play.ts) ----
const insp = new Inspector($<HTMLCanvasElement>('insp')); insp.shown = isDev((() => { try { return localStorage; } catch { return null; } })());
// ---- the minimap: the circuit, the line, every car ----
const MINI = $<HTMLCanvasElement>('mini'), mctx = MINI.getContext('2d')!; let mbox = { x0: 0, y0: 0, k: 1 }, miniPath: Path2D | null = null;
function miniBox() { let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity; for (const n of T.nodes) { x0 = Math.min(x0, n.x); x1 = Math.max(x1, n.x); y0 = Math.min(y0, n.y); y1 = Math.max(y1, n.y); } miniPath = null; const k = 130 / Math.max(x1 - x0, y1 - y0); mbox = { x0: x0 - (150 / k - (x1 - x0)) / 2, y0: y1 + (150 / k - (y1 - y0)) / 2, k }; }
miniBox();
const mp = (x: number, y: number): [number, number] => [(x - mbox.x0) * mbox.k, (mbox.y0 - y) * mbox.k];
/** the user's "미니맵 동그란 칸 없애고 반투명하게 크게": no disc behind it; the line see-through with a thin dark edge so it reads
 *  on sky and road alike, the dots whole (mine vermilion and larger, the rivals sumi ringed in washi). Drawn in 150 units
 *  on a canvas of any size (sharp on a phone) */
function mini() { mctx.setTransform(MINI.width / 150, 0, 0, MINI.height / 150, 0, 0); mctx.clearRect(0, 0, 150, 150); mctx.lineJoin = 'round'; mctx.globalAlpha = 0.6; mctx.strokeStyle = '#121212'; mctx.lineWidth = 6.6;
  const path = miniPath ??= (() => { const p = new Path2D(), every = Math.max(8, Math.round(T.length / 600)); T.nodes.forEach((n, i) => { if (i % every) return; const [X, Y] = mp(n.x, n.y); if (i) p.lineTo(X, Y); else p.moveTo(X, Y); }); p.closePath(); return p; })();   /* the track's line made once a track (docs/systems/151) */
  mctx.stroke(path); mctx.globalAlpha = 0.72; mctx.strokeStyle = '#f3eee4'; mctx.lineWidth = 4; mctx.stroke(path);
  { const a = T.point(START, -18), b = T.point(START, 18), [ax, ay] = mp(a.x, a.y), [bx, by] = mp(b.x, b.y); mctx.globalAlpha = 1; mctx.strokeStyle = '#121212'; mctx.lineWidth = 2; mctx.beginPath(); mctx.moveTo(ax, ay); mctx.lineTo(bx, by); mctx.stroke(); }
  mctx.globalAlpha = 1; const dots = race ? race.cars.map(e => ({ c: e.car, me: !e.driver })) : [{ c: car, me: true }];
  for (const d of [...dots.filter(q => !q.me), ...dots.filter(q => q.me)]) { const [X, Y] = mp(d.c.x, d.c.y); mctx.beginPath(); mctx.arc(X, Y, d.me ? 5.2 : 3.6, 0, Math.PI * 2);
    mctx.fillStyle = d.me ? '#e0401c' : '#121212'; mctx.fill(); mctx.strokeStyle = d.me ? '#121212' : '#f3eee4'; mctx.lineWidth = d.me ? 1.6 : 1.2; mctx.stroke(); } }
// ---- steam from a boiling radiator or a blown gasket ----
/** the gauges and the touch controls' poses (docs/systems/110 G3, ui/hud): the car's own tachometer with its boost dial,
 *  the speed in big digits, the gear; the needles swept by the ignition coming on, at rest while it is off */
let stillT = 0, stillAt = 0;
function dials() { const E = car.engine, d = DESIGN && carId === DESIGN.id ? DESIGN.d : null;
  HUD.setCar({ gauges: hudGaugeCar(car.spec), wheel: wheelStyleOf(d?.kit.interior), gearbox: car.gearboxType });
  const still = car.speed < 0.6 && E.ignition && !(race && race.clock < race.player!.start + 1);   // docs/systems/145 U4: the reset shows only for a car stuck or off the road
  stillT = still ? stillT + (clock - stillAt) : 0; stillAt = clock;
  HUD.frame({ stuck: stillT > 2.5 || car.onGrass.every(Boolean), rpm: car.rpm, kmh: car.speed * 3.6, boost: car.boost * (car.spec.tech?.turbo?.boost ?? 0), gear: car.gear, reverse: car.reverse, auto: st.auto, phase: E.phase, on: E.ignition, sweep: E.gaugeSweep, lamps: E.lamps, tell: (() => { const l = lampsLit(lampSt); return { high: E.ignition && !!l.high && lampSt.low, left: E.ignition && l.left, right: E.ignition && l.right }; })(),
    gas: Math.max(0, pedal.gas), brake: Math.max(0, pedal.brake), hand: input.hand, wheelRad: car.sw }); twIcon(); }
/** the touch wheel's icon turned as far as the car's steering wheel (its lock-to-lock range, wheelLockOf): at full lock a
 *  540° wheel shows 270°. Once a frame with the HUD, written only when it moves by half a degree */
function twIcon(): void { if (!twEl) return; const a = wheelAngle(car.steer / Math.max(1e-3, car.spec.steerLock * Math.PI / 180), wheelLockOf()), d = Math.round(-a * 360 / Math.PI) / 2;
  if (d !== twDeg) { twDeg = d; twEl.style.setProperty('--a', `${d}deg`); } }
function drawSteam(el: number) { const h = car.health; if ((h.water >= WARN.boil || h.failed === 'gasket') && Math.random() < 0.5) { const f = car.spec.wheelbase * (1 - car.spec.frontShare) + 0.4; steam.push({ x: car.x + Math.cos(car.yaw) * f, y: car.y + Math.sin(car.yaw) * f, z: T.height(car.s, car.off) + 1.2, r: 0.3, a: 0.5 }); smoke.emit('steam', car.x + Math.cos(car.yaw) * f, car.y + Math.sin(car.yaw) * f, T.height(car.s, car.off) + 1.1, car.vx * Math.cos(car.yaw) * 0.5, car.vx * Math.sin(car.yaw) * 0.5, 0.8, 1, T.height(car.s, car.off)); }
  for (const p of steam) { p.z += 1.2 * el; p.r += 0.8 * el; p.a -= 0.35 * el; } for (let i = steam.length - 1; i >= 0; i--) if (steam[i]!.a <= 0) steam.splice(i, 1);
  if (!live) for (const p of steam) { ctx.fillStyle = `rgba(245,245,245,${p.a})`; ctx.beginPath(); ctx.arc(...P(p.x, p.y, p.z), p.r * 1000 / mm, 0, Math.PI * 2); ctx.fill(); } }
// ---- sounds ----
const ENGINE = (specsData as { cars: Record<string, { engine: { kind: string; layout: string } }> }).cars;
/** the field's designed cars' own voices (a package car's: the AE86's twin-cam four, the E46's six, the N33's twin-turbo six), by their race ids */
const FIELD_VOICE = new Map<string, EngineVoiceSpec>();
const voiceOf = (id: string): EngineVoiceSpec => { if (DESIGN && id === DESIGN.id) return designVoice(DESIGN.d.engine);   /* a designed engine's own voice (alpha 0.12) */
  { const v = FIELD_VOICE.get(id); if (v) return v; }
  const e = ENGINE[id]?.engine ?? EXP_ENGINE[id]!; return { cylinders: +e.layout.replace(/\D/g, '') || 4, kind: (e.kind === 'sleeve' ? 'sleeve' : e.kind === 'ohv' ? 'ohv' : 'sv') as 'sv' | 'ohv' | 'sleeve', supercharged: id === 'dueSSJ35' || !!EXP_ENGINE[id]?.supercharged }; };
function sounds() { if (!snd) return; const me = race?.player, keep = new Set<unknown>(['me']);
  { const v = snd.voice('me', voiceOf(carId)), E = car.engine; v.set(car.rpm, st.pilot ? 0.7 : input.throttle, 1, 0, car.health.running && E.fuelled); v.starter(E.starter, car.rpm); }   /* off: silent; cranking: the starter's whirr (docs/systems/110 G1) */
  if (race) for (const e of race.cars) { if (e === me) continue; const d = Math.hypot(e.car.x - car.x, e.car.y - car.y); if (d > 220) continue; keep.add(e); const [X] = P(e.car.x, e.car.y, 0);
    snd.voice(e, voiceOf(e.id)).set(e.car.rpm, 0.8, 1 / (1 + (d / 30) ** 2), (X - VW / 2) / (VW / 2), e.car.health.running); }
  snd.dropVoices(keep);
  let others = 0; if (race) for (const e of race.cars) { if (!e.driver) continue; const d = Math.hypot(e.car.x - car.x, e.car.y - car.y); if (d < 120) for (let i = 0; i < 4; i++) others = Math.max(others, skidOf(e.car, i).amount / (1 + (d / 20) ** 2)); }
  snd.update({ wheels: [0, 1, 2, 3].map(i => ({ skid: skidOf(car, i), surface: roadOf(car, i) })), others, speed: car.speed, inside: camView === 'cabin', brake: st.pilot ? 0 : input.brake, abs: car.absOn,
    where: { piece: T.pieceAt(car.s), s: car.s, startDist: Math.abs(T.gap(START, car.s)) } });
  // the concrete's joints under the front and then the rear wheels
  { const J = T.spec.joints, a = Math.floor(car.s / J), b = Math.floor(lastS / J); if (a !== b && car.speed > 4 && !car.onGrass[0]) { snd.hit('joint', Math.min(1, car.speed / 30)); const delay = car.spec.wheelbase / car.speed * 1000; if (delay < 400) setTimeout(() => snd?.hit('joint', Math.min(1, car.speed / 30) * 0.8), delay); } lastS = car.s; }
  if (car.gear !== lastGear) { snd.hit('shift'); lastGear = car.gear; }
  if (Math.abs(car.speed - lastV) > 2.5) snd.hit('knock', Math.min(1.5, Math.abs(car.speed - lastV) / 4)); lastV = car.speed;
  const air = car.airborne.filter(Boolean).length >= 2; if (wasAir && !air && car.speed > 20) snd.hit('thud'); wasAir = air; }
/** what a wheel runs on, for its sound (docs/systems/128): the track's concrete (asphalt where it has no joints), or the
 *  surface off it (race/collide.ts: kerb, painted line, gravel, grass) */
function roadOf(c: Vehicle, i: number): RoadKind { if (c.airborne[i]) return 'air'; const k = (c.offSurf[i] as { kind?: string } | null)?.kind, own: RoadKind = T.spec.joints > 0 ? 'concrete' : 'asphalt';
  return !c.onGrass[i] || k === 'paint' ? own : k === 'kerb' ? 'kerb' : k === 'gravel' ? 'gravel' : 'grass'; }
/** how hard a wheel skids, 0..1: what lays its mark and sounds its squeal; and how (sideways, locked, spinning): read
 *  against its own tyre's peak (docs/systems/131 item 3, ui/gripcue.ts) */
function skidOf(c: Vehicle, i: number): Skid { return gripCue(c, i); }
/** the exhaust's tips in the world, where the body is drawn now, and the way each points (unit): found on the car's own
 *  mesh (render/live/exhaust.ts: twin, quad, side exits each theirs); a mesh without an exhaust part, the old guess (the
 *  tail's middle, low) */
function tipsOf(c: Vehicle, q: { x: number; y: number; z: number; yaw: number; g: { len: number } }, M: Mesh): { x: number; y: number; z: number; d: [number, number, number] }[] {
  const cy = Math.cos(q.yaw), sy = Math.sin(q.yaw); let mt = tipsMesh.get(M); if (!mt) { mt = exhaustTips(M); tipsMesh.set(M, mt); }
  if (!mt.length) { const L = c.spec.wheelbase * c.spec.frontShare + 0.9; return [{ x: c.x - cy * L, y: c.y - sy * L, z: T.height(c.s, c.off) + 0.35, d: [-cy, -sy, 0] }]; }
  return mt.map(t => { const f = (q.g.len / 2 - t.p[0]) / 1000, l = t.p[1] / 1000;   /* as placeMesh lays the mesh: forward from its middle, to the left */
    return { x: q.x + f * cy - l * sy, y: q.y + f * sy + l * cy, z: q.z + t.p[2] / 1000, d: [-t.d[0] * cy - t.d[1] * sy, -t.d[0] * sy + t.d[1] * cy, t.d[2]] as [number, number, number] }; }); }
const tipsMesh = new WeakMap<Mesh, ExhaustTip[]>();
const bfState = backfireState(); let flameLeft = 0;
let markTick = 0;
/** each car's drawn tyres (along the heading and to the left of the middle, m; the drawn middle less the physics' x, y),
 *  from the last frame; and each wheel's share of a puff owed (the smoke's rate ramps with the slip, no bursts) */
const tyreAt = new WeakMap<Vehicle, ([number, number, number, number] | null)[]>(), puffOwed = new WeakMap<Vehicle, number[]>();
/** where a tyre meets the road (world x, y): the drawn tyre where there is one, else the physics' wheel */
function tyreSpot(c: Vehicle, i: number): [number, number] { const cy = Math.cos(c.yaw), sy = Math.sin(c.yaw), d = tyreAt.get(c)?.[i];
  if (d) return [c.x + d[2] + d[0] * cy - d[1] * sy, c.y + d[3] + d[0] * sy + d[1] * cy];
  const [px, py] = c.wheelAt(i); return [c.x + px * cy - py * sy, c.y + px * sy + py * cy]; }
function marks(c: Vehicle) { markTick++; for (let i = 0; i < 4; i++) { const k = skidOf(c, i), sl = 1 + k.amount * 0.6;
    const trap = (c.offSurf[i]?.drag ?? 0) > 0; if (c.onGrass[i] && c.speed > (trap ? 2 : 4) && markTick % 2 === 0 && Math.random() < Math.min(trap ? 0.9 : 0.5, c.speed / (trap ? 20 : 60))) { const cy = Math.cos(c.yaw), sy2 = Math.sin(c.yaw), [x, y] = tyreSpot(c, i);
      smoke.emit('dust', x, y, 0.2, -cy * 1.5 + (Math.random() - 0.5) * 2, -sy2 * 1.5 + (Math.random() - 0.5) * 2, trap ? 2 : 1.2, Math.min(1, c.speed / (trap ? 12 : 25)), 0); }   /* dust thrown up off the grass, a cloud of it out of a gravel trap */
    if (k.amount > 0) { const owed = puffOwed.get(c) ?? [0, 0, 0, 0]; puffOwed.set(c, owed); owed[i] = owed[i]! + smoke.rate(k.amount, c.x, c.y) * DT;   /* 14·a^1.5 puffs a second a wheel, none under 0.12, half far from the camera (docs/systems/143 §4.5) */
      const [tx, ty] = tyreSpot(c, i), sp = Math.hypot(c.v[0], c.v[1]) || 1, tq = T.locate(tx, ty, c.s), z = T.height(tq.s, tq.off);
      while (owed[i]! >= 1) { owed[i] = owed[i]! - 1; const back = 0.15 + 0.2 * Math.random();   // at the contact patch, a little behind it on the ground's way past
        smoke.emit('tyre', tx - c.v[0] / sp * back, ty - c.v[1] / sp * back, z + 0.08, c.v[0] * 0.15 + (Math.random() - 0.5) * 0.4, c.v[1] * 0.15 + (Math.random() - 0.5) * 0.4, 0.35, k.amount, z, c === car, c.speed < 5 ? 1.35 : 1); } }   /* the live picture's tyre smoke: low at the tyre, slow, dragged a little by the car */
    if (k.amount <= 0 || markTick % 2) continue;
    const [x, y] = tyreSpot(c, i), q = T.locate(x, y, c.s), z = T.height(q.s, q.off);
    skids.push({ x, y, z, a: Math.min(0.6, 0.12 + 0.45 * k.amount) * (k.kind === 'lock' ? 1.2 : 1) }); if (skids.length > 9000) skids.shift(); if (Math.random() < 0.12 * (0.3 + k.amount)) puffs.push({ x, y, z: z + 0.2, r: 0.3, a: 0.35, vx: (Math.random() - 0.5) * 0.6, vy: (Math.random() - 0.5) * 0.6 }); } }
/** every car in view, the farthest first */
/** the scenery and the cars together, the farthest first; decks over the track after them all */
/** what the scene holds this frame, each with its depth (screen Y of its ground point), its picture and where it lands */
interface Drawn { Y: number; img: HTMLCanvasElement; X0: number; Y0: number; car?: Vehicle; over?: boolean; glints?: [number, number][] }
function scene(): Drawn[] { const a = (turning() ? camAng : Math.PI / 2) - Math.PI / 2, reach = Math.hypot(VW, VH / SP) * mm / 2000 + 30, out: Drawn[] = [];
  const seen = (x: number, y: number) => Math.abs(x - camX) < reach && Math.abs(y - camY) < reach;
  const prop = (q: Placed) => { if (!seen(q.x, q.y)) return; const ps = propPic(q.kind, q.arg); if (!ps) return; const [X, Y] = P(q.x, q.y, q.z ?? 0), f = ps.get(q.heading - a);
    out.push({ Y: P(q.x, q.y, 0)[1], img: f.canvas, X0: Math.round(X - f.ax), Y0: Math.round(Y - f.ay), over: q.overhead }); };
  for (const q of SCN.props) prop(q); for (const q of trainCars()) prop(q);
  const cars = race ? race.cars.map(e => ({ c: e.car, sp: e.driver ? others.get(e)! : sprites, turn: e.wheelTurn })) : [{ c: car, sp: sprites, turn: wheelTurn }];
  for (const { c, sp, turn } of cars) { const z = T.height(c.s, c.off) + c.zb, [X, Y] = P(c.x, c.y, z); if (X < -150 || X > VW + 150 || Y < -150 || Y > VH + 150) continue;
    const f = sp.get(sp.key(c.yaw - a, c.tilt + c.roll * 1.5, c.steer, turn, c.speed)); out.push({ Y: P(c.x, c.y, 0)[1], img: f.canvas, X0: Math.round(X - f.ax), Y0: Math.round(Y - f.ay), car: c, glints: f.glints }); }
  return out.sort((p, q) => (p.over ? 1 : 0) - (q.over ? 1 : 0) || p.Y - q.Y); }
const boxes = (a: Drawn, b: Drawn) => a.X0 < b.X0 + b.img.width && b.X0 < a.X0 + a.img.width && a.Y0 < b.Y0 + b.img.height && b.Y0 < a.Y0 + a.img.height;
const alphas = new WeakMap<HTMLCanvasElement, Uint8Array>();
const alphaOf = (c: HTMLCanvasElement) => { let a = alphas.get(c); if (!a) { const d = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data; a = new Uint8Array(c.width * c.height); for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3]!; alphas.set(c, a); } return a; };
/** does b cover any of a at all (a few solid pixels: a tree's trunk across a car counts) */
function covers(a: Drawn, b: Drawn): boolean { if (!boxes(a, b)) return false; const A = alphaOf(a.img), B = alphaOf(b.img), aw = a.img.width, bw = b.img.width; let n = 0;
  const x0 = Math.max(a.X0, b.X0), x1 = Math.min(a.X0 + aw, b.X0 + bw), y0 = Math.max(a.Y0, b.Y0), y1 = Math.min(a.Y0 + a.img.height, b.Y0 + b.img.height);
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (A[(y - a.Y0) * aw + (x - a.X0)]! > 128 && B[(y - b.Y0) * bw + (x - b.X0)]! > 128 && ++n > 3) return true;
  return false; }
/** the car's outline only where the things before it hide it (their solid pixels, not their shadows), in one light colour */
const hidCv = document.createElement('canvas'), hidCx = hidCv.getContext('2d')!;
function hiddenPart(c: Drawn, by: Drawn[]): HTMLCanvasElement | null { const w = c.img.width, h = c.img.height, A = alphaOf(c.img); if (hidCv.width < w || hidCv.height < h) { hidCv.width = Math.max(hidCv.width, w); hidCv.height = Math.max(hidCv.height, h); }
  const im = hidCx.createImageData(w, h), d = im.data; let any = false;
  for (const o of by) { const B = alphaOf(o.img), bw = o.img.width, x0 = Math.max(0, o.X0 - c.X0), x1 = Math.min(w, o.X0 + bw - c.X0), y0 = Math.max(0, o.Y0 - c.Y0), y1 = Math.min(h, o.Y0 + o.img.height - c.Y0);
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = y * w + x; if (A[i]! > 128 && B[(y + c.Y0 - o.Y0) * bw + (x + c.X0 - o.X0)]! > 128) { d[i * 4] = 255; d[i * 4 + 1] = 226; d[i * 4 + 2] = 168; d[i * 4 + 3] = 255; any = true; } } }
  if (!any) return null; hidCx.clearRect(0, 0, hidCv.width, hidCv.height); hidCx.putImageData(im, 0, 0); return hidCv; }
/** the whole picture: the layer behind (blurred by the camera's motion), the player's car sharp, what stands before it, the hidden cars' outlines */
// ---- crash damage (review 121): each car's structure of nodes and beams (race/damage.ts), built at its first blow; the
// blows the physics recorded bend it, the skin drawn bent (rebuilt at most five times a second), a wheel knocked askew
// steers the car off true, a crushed radiator cools less and leaks, a part come away flies off as a piece ----
/** off for now (review 122): the driving, the pictures and the game come first; the structure comes back later as detail */
const DAMAGE = false;
const dmg = new WeakMap<Vehicle, { D: Damage; M: Mesh; t: number }>();
function bend(c: Vehicle, base: Mesh, L: LiveRenderer) { let e = dmg.get(c);
  if (c.hits.length) { if (!e) { e = { D: new Damage(base), M: base, t: 0 }; dmg.set(c, e); } const D = e.D, len = base.length, rest = c.rings[0]!.rest, cg = c.spec.cgH;
    for (const h of c.hits.splice(0)) D.impact([len / 2 - h.at[0] * 1000, h.at[1] * 1000, (h.at[2] + cg + rest) * 1000], [-h.dir[0], h.dir[1], h.dir[2]], h.E, h.r * 1000);
    for (const w of wheelsOf(base)) { const i = (w.front ? 0 : 2) + (w.hy > 0 ? 0 : 1), a = D.askew([w.hx, w.hy, w.hz]); c.toeDmg[i] = a.toe; c.camDmg[i] = a.camber; }
    c.health.radiator = 1 - 0.9 * D.radiator;
    for (const l of D.loose.splice(0)) { const m = D.piece(l), wp = c.toWorld([(len / 2 - l.centre[0]) / 1000, l.centre[1] / 1000, l.centre[2] / 1000 - cg - rest]), v = c.velAt(wp); let ext = 0; for (let q = 0; q < m.pos.length; q++) ext = Math.max(ext, Math.abs(m.pos[q]!));
      debris3.add({ kind: 'part', len: ext / 500, mesh: m, key: `loose${c.spec.id}${l.part}${Math.random()}`, x: wp[0], y: wp[1], z: wp[2], vx: v[0] * 0.8 + (Math.random() - 0.5) * 3, vy: v[1] * 0.8 + (Math.random() - 0.5) * 3, vz: 1.5 + Math.random() * 3,
        yaw: c.yaw + Math.PI, pitch: 0, roll: 0, wy: (Math.random() - 0.5) * 8, wp: (Math.random() - 0.5) * 8, wr: (Math.random() - 0.5) * 8, life: 120 }); } }
  if (e && e.D.dirty && performance.now() - e.t > 200) { const old = e.M; e.M = e.D.rebuild(); L.swapCar(old, e.M); e.t = performance.now(); } }

// ---- the fence: a car that reaches it smashes a few metres of it into flying pieces ----
const debris3 = new Debris(), dirtyChunks = new Set<string>(), fenceGpu = new Map<string, { g: ReturnType<LiveRenderer['car']>; m: Float32Array; x: number; y: number } | null>();   /* the fence as solid things, its pieces as bodies (review 112) */
const broken = new Set<string>(), debris: { x: number; y: number; z: number; vx: number; vy: number; vz: number; a: number; va: number; len: number; col: string; life: number }[] = [];
let FENCE = T.spec.width / 2 + 1.5; const fenceOk = (side: number, m: number) => !SCN.edge && !broken.has(`${side}:${((m % Math.round(T.length)) + Math.round(T.length)) % Math.round(T.length)}`);
function fence(c: Vehicle) { const side = Math.sign(c.off), reach = Math.abs(c.off) + c.spec.track / 2 + 0.3; if (reach < FENCE || Math.abs(c.off) > FENCE + 3) return; const m = Math.floor(c.s); if (!fenceOk(side, m)) return;
  const sp = Math.hypot(c.vx, c.vy); if (sp < 2) return;
  for (let k = -2; k <= 3; k++) broken.add(`${side}:${((m + k) % Math.round(T.length) + Math.round(T.length)) % Math.round(T.length)}`);
  const vxW = c.vx * Math.cos(c.yaw) - c.vy * Math.sin(c.yaw), vyW = c.vx * Math.sin(c.yaw) + c.vy * Math.cos(c.yaw), n = 10 + Math.floor(Math.min(14, sp / 3));
  for (let k = -2; k <= 3; k++) dirtyChunks.add(`${side}:${Math.floor((((m + k) % Math.round(T.length)) + Math.round(T.length)) % Math.round(T.length) / CHUNK)}`);
  for (let k = 0; k < n; k++) { const p = T.point(c.s + (Math.random() - 0.3) * 5, side * FENCE), post = Math.random() < 0.3, f = 0.35 + Math.random() * 0.6;
    debris3.add({ kind: post ? 'post' : 'rail', len: post ? 1 : 0.6 + Math.random() * 1.6, x: p.x, y: p.y, z: T.height(c.s, side * FENCE) + 0.4 + Math.random() * 0.6, vx: vxW * f + (Math.random() - 0.5) * 5, vy: vyW * f + (Math.random() - 0.5) * 5, vz: 2 + Math.random() * sp * 0.22,
      yaw: T.at(c.s).h + (Math.random() - 0.5), pitch: post ? 0 : (Math.random() - 0.5) * 0.4, roll: 0, wy: (Math.random() - 0.5) * 16, wp: (Math.random() - 0.5) * 18, wr: (Math.random() - 0.5) * 18, life: 40 });
    debris.push({ x: p.x, y: p.y, z: T.height(c.s, side * FENCE) + 0.3 + Math.random() * 0.7, vx: vxW * f + (Math.random() - 0.5) * 5, vy: vyW * f + (Math.random() - 0.5) * 5, vz: 2 + Math.random() * sp * 0.22, a: Math.random() * 6, va: (Math.random() - 0.5) * 22, len: post ? 0.9 : 0.6 + Math.random() * 1.6, col: post ? '#d9d2bf' : '#efe9dc', life: 6 + Math.random() * 3 }); }
  while (debris.length > 160) debris.shift();
  c.vx *= 0.86; c.vy *= 0.9; c.r += (Math.random() - 0.5) * 0.4;   // the blow costs speed and turns the car a little
  { const h = T.at(c.s).h, into: [number, number, number] = [Math.sin(h) * side, -Math.cos(h) * side, 0], at = c.toWorld([0.3, side * c.box.hw * Math.sign(Math.cos(c.yaw - h) || 1), 0.1]); c.blow(at, into, Math.min(25000, 0.5 * c.spec.mass * sp * sp * 0.03), 0.6); }   /* the rails and posts dent its flank (review 121) */
  if (c === car) { snd?.crash(Math.min(1.3, sp / 20)); shake = 4; crashK = Math.max(crashK, 4 * Math.min(1.3, sp / 20)); vibrate(Math.round(30 + 25 * Math.min(1.3, sp / 20))); } else { const d = Math.hypot(c.x - car.x, c.y - car.y); if (d < 120) snd?.crash(Math.min(1, sp / 20) / (1 + (d / 25) ** 2)); } }
/** a blow against a barrier or a tree (race/collide.ts): the crash heard, the picture shaken */
function hits() { COL.onHit = (c, h) => { const k = Math.min(1.3, Math.sqrt(h.E / 4e4)) * (h.mat === 'tyres' ? 0.6 : 1); if (c === car) { snd?.crash(k); shake = 4 * k; crashK = Math.max(crashK, 4 * k); vibrate(Math.round(30 + 25 * k)); } else { const d = Math.hypot(c.x - car.x, c.y - car.y); if (d < 120) snd?.crash(k / (1 + (d / 25) ** 2)); } }; }
hits();
function stepDebris3(el: number) { const cs = (race ? race.cars.map(e => e.car) : [car]).map(c => ({ x: c.x, y: c.y, vx: c.vx * Math.cos(c.yaw) - c.vy * Math.sin(c.yaw), vy: c.vx * Math.sin(c.yaw) + c.vy * Math.cos(c.yaw), r: c.spec.wheelbase * 0.7 }));
  debris3.step(Math.min(0.05, el), (x, y) => { const q = T.locate(x, y, car.s); return Math.abs(q.off) < T.spec.width / 2 ? T.height(q.s, q.off) : 0; }, cs); }
function drawDebris(el: number) { stepDebris3(el); if (!live) for (const d of debris3.pieces) { const L2 = (d.kind === 'rail' ? d.len : 1) / 2, ex = Math.cos(d.yaw) * Math.cos(d.pitch) * L2, ey = Math.sin(d.yaw) * Math.cos(d.pitch) * L2, ez = (d.kind === 'post' ? Math.cos(d.pitch) : Math.sin(d.pitch)) * L2;
    const [X, Y] = P(d.x - ex, d.y - ey, d.z - ez), [X2, Y2] = P(d.x + ex, d.y + ey, d.z + ez); main.globalAlpha = Math.min(1, d.life / 1.5); main.strokeStyle = '#3a352c'; main.lineWidth = 3; main.beginPath(); main.moveTo(X, Y); main.lineTo(X2, Y2); main.stroke(); main.strokeStyle = '#efe9dc'; main.lineWidth = 1.5; main.beginPath(); main.moveTo(X, Y); main.lineTo(X2, Y2); main.stroke(); main.globalAlpha = 1; }
  return;  for (let k = debris.length - 1; k >= 0; k--) { const d = debris[k]!; d.life -= el; if (d.life <= 0) { debris.splice(k, 1); continue; }
    d.vz -= 9.81 * el; d.x += d.vx * el; d.y += d.vy * el; d.z += d.vz * el; d.a += d.va * el; const q = T.locate(d.x, d.y, car.s), floor = Math.abs(q.off) < T.spec.width / 2 ? T.height(q.s, q.off) : 0;
    if (d.z < floor) { d.z = floor; d.vz = Math.abs(d.vz) * 0.3; d.vx *= 0.6; d.vy *= 0.6; d.va *= 0.6; if (Math.abs(d.vz) < 0.5) { d.vz = 0; d.va *= 0.8; } }
    const [X, Y] = P(d.x, d.y, d.z), [X2, Y2] = P(d.x + Math.cos(d.a) * d.len, d.y + Math.sin(d.a) * d.len, d.z + Math.sin(d.a * 0.7) * d.len * 0.3);
    main.globalAlpha = Math.min(1, d.life / 1.5); main.strokeStyle = '#3a352c'; main.lineWidth = 3; main.beginPath(); main.moveTo(X, Y); main.lineTo(X2, Y2); main.stroke(); main.strokeStyle = d.col; main.lineWidth = 1.5; main.beginPath(); main.moveTo(X, Y); main.lineTo(X2, Y2); main.stroke(); main.globalAlpha = 1; } }
function drawWorld(el: number) { if (live) { drawLive(el); return; } const all = scene(), cars = all.filter(d => d.car), props = all.filter(d => !d.car);
  if (bg.width !== VW || bg.height !== VH) { bg.width = VW; bg.height = VH; } ctx = bgx; bgx.imageSmoothingEnabled = false; drawTrack();
  // the still world (ground and buildings) on the layer behind; what stands before a car is drawn again over it
  const front = new Set<Drawn>(); for (const d of props) { bgx.drawImage(d.img, d.X0, d.Y0); for (const c of cars) if ((d.over || d.Y > c.Y) && covers(c, d)) front.add(d); }
  ctx = main;
  // motion blur by each thing's own motion across the picture: the ground by the camera's, a car by its speed against the camera's
  const cvx = (camX - lastCamX) / Math.max(el, 1e-3), cvy = (camY - lastCamY) / Math.max(el, 1e-3); lastCamX = camX; lastCamY = camY;
  const streak = (vx: number, vy: number): [number, number] => { const [x0, y0] = P(camX, camY, camZ), [x1, y1] = P(camX + vx * 0.05, camY + vy * 0.05, camZ); const bx = x1 - x0, by = y1 - y0, l = Math.hypot(bx, by); return l > 40 ? [bx / l * 40, by / l * 40] : [bx, by]; };
  shake = car.speed > 25 ? (car.speed - 25) * 0.012 + Math.min(1.5, Math.abs(car.vzb) * 3) : Math.min(1.5, Math.abs(car.vzb) * 3);
  const jx = Math.round((Math.random() - 0.5) * shake), jy = Math.round((Math.random() - 0.5) * shake);
  const smear = (img: CanvasImageSource, x: number, y: number, b: [number, number]) => { main.drawImage(img, x + jx, y + jy); const l = Math.hypot(b[0], b[1]); if (!blurOn || l < 1.5) return;
    const n = 6; for (let k = 1; k <= n; k++) { main.globalAlpha = 0.42 * (1 - k / (n + 1)); main.drawImage(img, Math.round(x + jx - b[0] * k / n), Math.round(y + jy - b[1] * k / n)); } main.globalAlpha = 1; };
  main.clearRect(0, 0, VW, VH); { const b = streak(cvx, cvy); smear(bg, 0, 0, [-b[0], -b[1]]); }   // the ground streams back against the camera
  for (const c of cars) { const v = c.car!, wx = v.vx * Math.cos(v.yaw) - v.vy * Math.sin(v.yaw), wy = v.vx * Math.sin(v.yaw) + v.vy * Math.cos(v.yaw); smear(c.img, c.X0, c.Y0, streak(wx - cvx, wy - cvy)); }
  for (const d of [...front].sort((a, b) => (a.over ? 1 : 0) - (b.over ? 1 : 0) || a.Y - b.Y)) main.drawImage(d.img, d.X0 + jx, d.Y0 + jy);
  // a car hidden by anything that stands before it (a stand, a tree, a bush, the railway, a bridge): its outline, faint,
  // over just the part that is hidden; the rest of the car shows as itself
  for (const c of cars) { const by = props.filter(d => (d.over || d.Y > c.Y) && covers(c, d)); if (!by.length) continue; const s = hiddenPart(c, by); if (!s) continue;
    main.globalAlpha = c.car === car ? 0.6 : 0.4; main.drawImage(s, 0, 0, c.img.width, c.img.height, c.X0 + jx, c.Y0 + jy, c.img.width, c.img.height); main.globalAlpha = 1; }
  drawDebris(el);
  // speed: the edges darken a little
  if (car.speed > 30) { const v = Math.min(1, (car.speed - 30) / 30) * 0.35, g = main.createRadialGradient(VW / 2, VH / 2, VH * 0.35, VW / 2, VH / 2, VW * 0.62); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${v})`); main.fillStyle = g; main.fillRect(0, 0, VW, VH); } }
/** the train's pieces where it is on the line (locomotive, tender, three carriages), or none */
function trainCars(): Placed[] { if (train.d < 0) return []; const R = SCN.railway, out: Placed[] = []; let acc = 0; const at = (d: number): Placed | null => { acc = 0; for (let k = 0; k + 1 < R.length; k++) { const [x0, y0] = R[k]!, [x1, y1] = R[k + 1]!, n = Math.hypot(x1 - x0, y1 - y0); if (acc + n >= d) { const f = (d - acc) / n; return { kind: '', x: x0 + (x1 - x0) * f, y: y0 + (y1 - y0) * f, heading: Math.atan2(y1 - y0, x1 - x0) }; } acc += n; } return null; };
  for (const [kind, back] of [['locomotive', 6], ['tender', 15.9], ['carriage', 27.3], ['carriage', 42.5], ['carriage', 57.7]] as const) { const q = at(train.d - back); if (q) out.push({ ...q, kind }); } return out; }
function drawCars() { if (!race) { drawCar(); return; } const a = (turning() ? camAng : Math.PI / 2) - Math.PI / 2;
  const list = race.cars.map(e => { const c = e.car, z = T.height(c.s, c.off) + c.zb, [X, Y] = P(c.x, c.y, z); return { e, c, X, Y }; }).filter(q => q.X > -150 && q.X < VW + 150 && q.Y > -150 && q.Y < VH + 150).sort((p, q) => p.Y - q.Y);
  for (const { e, c, X, Y } of list) { const sp = e.driver ? others.get(e)! : sprites, f = sp.get(sp.key(c.yaw - a, c.tilt + c.roll * 1.5, c.steer, e.wheelTurn, c.speed)); ctx.drawImage(f.canvas, Math.round(X - f.ax), Math.round(Y - f.ay)); } }
function drawCar() { const z = T.height(car.s, car.off) + car.zb, roll = car.tilt + car.roll * 1.5, a = (turning() ? camAng : Math.PI / 2) - Math.PI / 2;
  const f = sprites.get(sprites.key(car.yaw - a, roll, car.steer, wheelTurn, car.speed)), [X, Y] = P(car.x, car.y, z); ctx.drawImage(f.canvas, Math.round(X - f.ax), Math.round(Y - f.ay)); }
function drawPuffs() { if (live) return; for (const p of puffs) { ctx.fillStyle = `rgba(205,200,190,${p.a})`; const r = p.r * 1000 / mm; ctx.beginPath(); ctx.arc(...P(p.x, p.y, p.z), r, 0, Math.PI * 2); ctx.fill(); } }
const fmt = (t: number) => t > 0 ? `${Math.floor(t / 60)}:${(t % 60).toFixed(2).padStart(5, '0')}` : '-';
/** the readouts written only when they change (docs/systems/151: no layout work for an unchanged line, every frame) */
const shown = new Map<string, string>(), changed = (k: string, v: string) => { if (shown.get(k) === v) return false; shown.set(k, v); return true; };
const putHTML = (id: string, v: string) => { if (changed(`h:${id}`, v)) $(id).innerHTML = v; }, putText = (id: string, v: string) => { if (changed(`t:${id}`, v)) $(id).textContent = v; };
const putCss = (id: string, h: string) => { if (changed(`c:${id}`, h)) ($(id) as HTMLElement).style.height = h; };
function hud() { for (const ev of car.engine.take()) { if (ev === 'catch') snd?.hit('catch'); const t = ENGINE_SAY[ev]; if (t) say(t); }
  // docs/systems/145 U4: the old readouts (the LAP/LAST/BEST cards, the status chips, the hint lines) are gone from the picture;
  // the engine's and the technology's readouts and the notes go to the debug panel's sinks, the HUD keeps the minimal set
  { const h = car.health, w = h.warnings(car.rpm, car.spec.redline), cls = (k: string) => w.includes(k) ? (k === 'boil' ? 'boil' : 'hot') : '';
    putHTML('heat', `<span class="${cls('boil') || cls('water')}">물 ${h.water.toFixed(0)}°</span><span class="${cls('oil')}">오일 ${h.oil.toFixed(0)}°</span>${h.level < 0.98 ? `<span class="hot">냉각수 ${(h.level * 100).toFixed(0)}%</span>` : ''}${w.includes('revs') ? '<span class="boil">과회전</span>' : ''}${h.failed ? `<span class="boil">${({ gasket: '개스킷 파손', valve: '밸브 손상', bearing: '베어링 소착', seized: '엔진 고착' } as Record<string, string>)[h.failed]}</span>` : ''}${techHud()}`);
    hotNow = w.some(k => k !== 'revs') || !!h.failed || h.level < 0.98; }
  if (car.lastFailure) { const f = car.lastFailure; car.lastFailure = null; snd?.hit('bang'); say(({ gasket: '헤드 개스킷이 나갔습니다 — 출력이 떨어지고 더 뜨거워집니다', valve: '과회전으로 밸브가 상했습니다 — 출력이 떨어집니다', bearing: '오일이 너무 뜨거워 베어링이 녹아붙었습니다 — 엔진이 멈췄습니다', seized: '과열로 엔진이 고착됐습니다 — 엔진이 멈췄습니다' } as Record<string, string>)[f]!); msgT = 6; }
  putCss('gasbar', `${Math.round(input.throttle * 100)}%`); putCss('brakebar', `${Math.round(input.brake * 100)}%`);
  putText('bake', sprites.pending && sprites.count > 0 ? `그림 굽는 중 ${sprites.count}장` : ''); putText('msg', msgT > 0 ? msg : '');
  let top: HudRace;
  if (race) { const me = race.player!, ord = race.order(), pos = ord.indexOf(me) + 1, wait = me.start - race.clock;
    top = { pos, of: race.cars.length, lap: me.lapAt.length, laps: race.laps, time: wait > 0 ? 0 : me.finish ? me.finish - (me.lapAt.length <= 1 ? me.start : me.lapAt[me.lapAt.length - 1]!) : race.clock - (me.lapAt.length <= 1 ? me.start : me.lapAt[me.lapAt.length - 1]!), delta: me.finish || wait > 0 ? null : lapDelta(), warn: hotNow };
    if (++boardTick % 6 === 0) { $('board').innerHTML = ord.map((e, k) => `<li${e === me ? ' class="me"' : ''}>${k + 1}. ${e.name}${e === me ? ' (나)' : ''} <span>${e.finish ? fmt(e.finish - e.start) : race!.clock < e.start ? `출발 ${Math.ceil(e.start - race!.clock)}초 뒤` : `${(e.dist / 1000).toFixed(2)} km`}</span></li>`).join(''); }
    myLaps(); }
  else top = { pos: 0, of: 0, lap: lapsDone + 1, laps: 0, time: lapStart >= 0 ? clock - lapStart : 0, delta: lapStart >= 0 ? lapDelta() : null, warn: hotNow };
  HUD.race(top, clock); raceCardsNow(); }
// ---- the race on the picture (review 162): the standings, my times; a best lap's notice; the results ----
/** the cars' names cut short for the standings */
const SHORT: Record<string, string> = { fordT23: 'Ford T', chevAB28: 'Chevrolet AB', plymU29: 'Plymouth U', pontiac29: 'Pontiac 6-29', dodgeV28: 'Dodge Victory', willys27: 'Willys 70A', buick28: 'Buick Six', fnTT33: 'Frazer Nash', bmw315: 'BMW 315', dueSSJ35: 'Duesenberg SSJ', dueA21: 'Duesenberg A', auburn851: 'Auburn 851', mb540k: 'Mercedes 540K', eb110: 'EB110', xj220: 'XJ220', diablo: 'Diablo', f355: 'F355', f355f1: 'F355 F1', nsx: 'NSX', napier33: 'Napier-Railton', jagD55: 'Jaguar D' };
const shortName = (id: string) => SHORT[id] ?? raceSpec(id).name.replace(/^\d{4}\s+/, '').replace(/\s*\(.*\)$/, '').slice(0, 16);
let boardTick = 0, seenLaps = 0;
// ---- the race's cards (docs/systems/142 item 4): the start lights, a place won or lost, the last lap, the finish ----
let cards = cardStart(), cardUntil = 0, finishAt = -1;
// docs/systems/145 U4: the cards in the kanban manner: sumi plates, washi figures, one vermilion accent, square lamps
const LIGHTS = (n: number, go = false) => `<span class="rlights${go ? ' go' : ''}">${[1, 2, 3, 4, 5].map(k => `<i class="${!go && k <= n ? 'on' : ''}"></i>`).join('')}</span>`;
const TRI = (up: boolean) => `<svg class="rtri" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="${up ? 'M12 3L22 20H2Z' : 'M12 21L22 4H2Z'}"/></svg>`;
function showCard(c: Card) { const el = $('rcard'), html = c.kind === 'light' ? LIGHTS(c.n) : c.kind === 'go' ? `${LIGHTS(0, true)}<b class="rword rgo">GO</b>`
    : c.kind === 'up' || c.kind === 'down' ? `<span class="rplate r${c.kind}">${TRI(c.kind === 'up')}<b>${c.pos}</b><small>${race ? `/${race.cars.length}` : ''}</small></span>`
    : c.kind === 'final' ? '<span class="rplate rfinal"><i class="kb-kan">終</i><b class="rword">FINAL LAP</b></span>'
    : `<span class="rplate rfin">${c.pos === 1 ? '<i class="kb-hanko kb-big">優</i>' : sil('flag', { cls: 'rflag' })}<b>${c.pos}</b><small>FINISH</small></span>`;
  el.className = `rcard k-${c.kind}`; el.innerHTML = html; el.hidden = false; void el.offsetWidth; el.classList.add('in'); cardUntil = clock + CARD_TIME[c.kind];
  if (c.kind === 'finish') finishAt = clock;
  snd?.cue(c.kind === 'light' ? 'beep' : c.kind === 'go' ? 'go' : c.kind === 'final' ? 'bell' : c.kind); }
function raceCardsNow() { const r = race; if (!r) { if (cardUntil) { $('rcard').hidden = true; cardUntil = 0; } return; } const me = r.player!;
  for (const c of raceCards(cards, { wait: me.start - r.clock, pos: r.order().indexOf(me) + 1, lap: me.lapAt.length, laps: r.laps, finished: me.finish > 0 })) showCard(c);
  if (cardUntil && clock > cardUntil && !(cards.lights > 0 && !cards.go)) { $('rcard').hidden = true; cardUntil = 0; } }
/** my laps in a race, each taken once as it is done (its notice, the record) */
function myLaps() { const me = race?.player; if (!me) return; const laps = lapTimes(me); if (laps.length > seenLaps) { seenLaps = laps.length; designRun(laps[laps.length - 1]!); lapTrace(laps[laps.length - 1]!); if (!st.pilot) onLap(laps[laps.length - 1]!, bestOf(laps.slice(0, -1))); } }
// the best laps kept in this browser, per track and car
const REC_KEY = 'gearhouse.drive.bestlaps.v1';
function records(): Record<string, Record<string, number>> { try { const v = JSON.parse(localStorage.getItem(REC_KEY) ?? '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } }
const trackKey = () => T.spec.id ?? 'millbrook';
function recordOf(id: string): number { return records()[trackKey()]?.[id] ?? 0; }
/** a lap of mine done: its notice on a best, and the record kept if it beats this browser's */
function onLap(t: number, before: number) { const rec = recordOf(carId); let note = '';
  if (before && t < before) note = `최고 랩 ${fmt(t)}`;
  if (!rec || t < rec) { try { const all = records(), k = trackKey(); all[k] = { ...all[k], [carId]: +t.toFixed(3) }; localStorage.setItem(REC_KEY, JSON.stringify(all)); } catch { /* storage refused: the record is not kept */ }
    if (rec) note = `트랙 기록 갱신 ${fmt(t)} (전 ${fmt(rec)})`; }
  if (note) say(note); }
function resultsTable(r: Race): string { const me = r.player!, ord = r.order(), win = ord[0]!, all = ord.map(e => lapTimes(e)), fastest = bestOf(all.flat());
  const rows = ord.map((e, k) => { const laps = all[k]!, best = bestOf(laps), g = k === 0 ? '' : e.finish && win.finish ? `+${(e.finish - win.finish).toFixed(2)}` : (() => { const q = Math.floor((win.dist - e.dist) / r.track.length); return q >= 1 ? `+${q}랩` : '주행 중'; })();
    return `<tr${e === me ? ' class="me"' : ''}><td>${k + 1}</td><td>${e.name}${e === me ? ' (나)' : ''}</td><td class="t">${e.finish ? fmt(e.finish - e.start) : '-'}</td><td class="t">${g}</td><td class="t${best && best === fastest ? ' best' : ''}">${fmt(best)}</td><td class="laps">${laps.map((t, i) => `${i + 1}: ${fmt(t)}`).join(' · ')}</td></tr>`; }).join('');
  const rec = recordOf(carId);
  return `<table class="restab"><thead><tr><th>순위</th><th>차</th><th>총 시간</th><th>차이</th><th>최고 랩</th><th>랩별</th></tr></thead><tbody>${rows}</tbody></table>`
    + `<p class="note">${r.mode === 'scratch' ? '동시 출발' : '핸디캡'} ${r.laps}바퀴 · ${trackTitle()} · 총 시간은 각 차의 출발부터${rec ? ` · 이 브라우저의 ${raceSpec(carId).name} 최고 랩: ${fmt(rec)}` : ''}</p>`; }
function results() { const r = race!, me = r.player!, ord = r.order(); $('results').dataset.shown = '1'; myLaps();
  $('results').innerHTML = resultsTable(r);   /* the debug panel's; the game's results are a screen of the shell's (ui/shell/play.ts) */
  say(`결승 ${ord.indexOf(me) + 1}위 — ${ord[0]!.name} 우승`); }
/** every car that can race, and the two eras' (the period's before 1945, the later cars from 1980) */
const ALL_CARS = [...RACE_CARS, ...NEW_CARS, ...EXP_CARS], yearOf = (id: string) => parseInt(raceSpec(id).name, 10) || 1930;
const ERA = { period: ALL_CARS.filter(id => yearOf(id) < 1945), modern: ALL_CARS.filter(id => yearOf(id) >= 1980), mix: ALL_CARS };
/** the opponents as the race tab sets them: so many, from an era, mixed, or picked by hand */
function opponents(seed: number): { ids: string[]; note: string; drivers?: Record<string, { dare: number; pace: number }> } { const n = +$<HTMLSelectElement>('opp').value, how = $<HTMLSelectElement>('lineup').value as keyof typeof ERA | 'pick' | 'p959' | 'pkg';
  if (how === 'p959' || how === 'pkg') return oneMake(n, how);
  if (how === 'pick') { const ids = Array.from($('picklist').querySelectorAll<HTMLInputElement>('input:checked')).map(i => i.value).filter(id => id !== carId).slice(0, 7);
    if (ids.length) return { ids, note: '' }; }
  const pool = (how === 'pick' ? ERA.period : ERA[how]).filter(id => id !== carId), want = Math.min(n, pool.length), out: string[] = []; let r = seed;
  while (out.length < want) { r = (r * 16807) % 2147483647; const id = pool[r % pool.length]!; if (!out.includes(id)) out.push(id); }
  return { ids: out, note: how === 'pick' ? '고른 차가 없어 1930년대 차로 채웠습니다' : want < n ? `이 구성에는 ${want}대뿐입니다` : '' }; }
/** a 959 one-make field (docs/systems/113 V0): each opponent a 959 design of its own, made a car of the lists (its mesh kept by
 *  its shape and painted, render/car/fieldmesh.ts); the field drawn again only when a race is asked for anew (fieldSeed), not on a restart */
let fieldSeed = 11;
/** the package cars' field (docs/systems/145 U4): the R33 and the E46 packages mixed, each car its paint, on its package's
 *  physics (race/pkgcars.ts pkgCarSpec) and mesh (painted, kept by package and paint); a package not fetched yet is left
 *  out (the shell fetches both before a race), and with neither the 959s run instead */
const pkgPainted = new Map<string, Mesh>();
function oneMake(n: number, how: 'p959' | 'pkg' = 'p959'): { ids: string[]; note: string; drivers: Record<string, { dare: number; pace: number }> } { const ids: string[] = [], drivers: Record<string, { dare: number; pace: number }> = {};
  const skill = $<HTMLSelectElement>('skill').value as Skill, ready = PKG_STOCK.filter(f => { const p = f().pkg; return !!p && !!pkgReady(p); });
  if (how === 'pkg' && ready.length) { for (const f of pkgField(Math.min(7, n), fieldSeed, skill, ready)) { const P = pkgReady(f.design.pkg!)!, spec = pkgCarSpec(f.design, P); addRaceCar(spec); EXP_ENGINE[spec.id] = { kind: 'ohv', layout: f.design.engine.layout }; FIELD_VOICE.set(spec.id, designVoice(f.design.engine));
      const key = `${f.design.pkg}|${f.paint}`, mc = { id: spec.id, name: f.design.name, mesh: () => { let m = pkgPainted.get(key); if (!m) pkgPainted.set(key, m = pkgMesh(P.pkg, P.files, { paint: f.paint, base: P.base })); return m; } };
      const i = MESH_CARS.findIndex(c => c.id === spec.id); if (i >= 0) MESH_CARS[i] = mc; else MESH_CARS.push(mc);
      ids.push(spec.id); drivers[spec.id] = { dare: f.dare, pace: f.pace }; }
    return { ids, note: '', drivers }; }
  for (const f of oneMakeField(Math.min(7, n), fieldSeed, skill)) { const spec = designSpec(f.design); addRaceCar(spec); EXP_ENGINE[spec.id] = { kind: 'ohv', layout: f.design.engine.layout }; FIELD_VOICE.set(spec.id, designVoice(f.design.engine));
    const mc = { id: spec.id, name: f.design.name, mesh: () => fieldMesh(f.design, 1) }, i = MESH_CARS.findIndex(c => c.id === spec.id); if (i >= 0) MESH_CARS[i] = mc; else MESH_CARS.push(mc);
    ids.push(spec.id); drivers[spec.id] = { dare: f.dare, pace: f.pace }; }
  return { ids, note: 'RR959 원메이크', drivers }; }
function startRace() { const laps = +$<HTMLSelectElement>('laps').value; raceSeed = (raceSeed * 48271) % 2147483647;
  const { ids: pick, note, drivers } = opponents(raceSeed), skill = $<HTMLSelectElement>('skill').value as Skill;
  const mode = handicapOK() && !drivers ? $<HTMLSelectElement>('mode').value as 'handicap' | 'scratch' : 'scratch'; race = new Race(T, [carId, ...pick], laps, carId, raceSeed, mode, skill, drivers);   /* a one-make field: one car, so one start (the book has no times between them) */ for (const e of race.cars) COL.equip(e.car); const me = race.player!; car = me.car; car.auto = st.auto; ignite(true); manualGear = 1; pilot = new Driver(T);
  seenLaps = 0; boardTick = 0; lapsDone = 0; traceCur = []; traceBest = []; traceBestT = 0; cards = cardStart(); finishAt = -1; cardUntil = 0; $('rcard').hidden = true; $('results').innerHTML = '';
  others.clear(); const small = matchMedia('(pointer: coarse)').matches;
  for (const e of race.cars) if (e.driver) { const sp = new CarSprites(meshOf(e.id, numOf(e)), mm, pitchDeg, e.car.spec.steerLock * Math.PI / 180, { outline: 3, glass: 0.8 }, small ? 400 : 900); sp.prepare([0]); others.set(e, sp); }
  sprites = new CarSprites(meshOf(carId, myNum), mm, pitchDeg, car.spec.steerLock * Math.PI / 180, { outline: 3, glass: 0.8 }, small ? 800 : 1800); sprites.prepare([0]); (live ? 0 : sprites.work(300));
  skids.length = 0; puffs.length = 0; delete $('results').dataset.shown; camX = car.x; camY = car.y; camAng = car.yaw;
  const starts = [...race.cars].sort((a, b) => a.start - b.start).map(e => `${e.name}${e.driver ? '' : ' (나)'} ${e.start ? `+${e.start.toFixed(0)}초` : '맨 먼저'}`).join(' · ');
  say(`${mode === 'scratch' ? `동시 출발 ${laps}바퀴 · 5초 뒤 출발` : `핸디캡 ${laps}바퀴 · ${starts}`}${note ? ` · ${note}` : ''}`); msgT = 8; $('race').textContent = '레이스 다시'; }
function stopRace() { race = null; others.clear(); $('board').innerHTML = ''; choose(carId); }
/** a handicap needs the track's book (the speed track has none: its races are scratch) */
const handicapOK = () => !!bookFor(trackKey());
const trackTitle = () => T.spec.name;
// ---- controls ----
// one press, from a key or a screen button
function press(k: string) { const lk = (Object.entries(LAMP_KEYS) as [keyof typeof LAMP_KEYS, string][]).find(([, v]) => v === k)?.[0];
  if (lk) { lampSwitch(lampSt, lk); lampsOn = lampSt.low; $<HTMLInputElement>('lamps').checked = lampsOn; say(lk === 'lamps' ? (lampSt.low ? '전조등 켬' : '전조등 끔') : lk === 'high' ? (lampSt.high ? '상향등 켬' : lampSt.low ? '상향등 끔' : '상향등은 전조등을 켠 뒤에') : lk === 'hazard' ? (lampSt.hazard ? '비상등 켬' : '비상등 끔') : lampSt.turn ? (lampSt.turn > 0 ? '왼쪽 방향지시등' : '오른쪽 방향지시등') : '방향지시등 끔'); return; }   /* the lamps' switches (docs/systems/127 §4) */
  if (k === 'm') { st.auto = !st.auto; car.auto = st.auto; manualGear = car.gear; ($('auto') as HTMLInputElement).checked = st.auto; say(st.auto ? '자동 변속' : '수동 변속 (Q/E)'); }
  if (!st.auto && (k === 'e' || k === 'x')) manualGear = Math.min(car.spec.gears.length, manualGear + 1); if (!st.auto && (k === 'q' || k === 'z')) manualGear = Math.max(1, manualGear - 1);
  if (k === 'r') { car.place(car.s, 0, 0); dcam.reset(); say('트랙으로 복귀'); }
  if (k === 'c') useView(nextView(camView, viewOk), true); }
addEventListener('keydown', e => { if (!running) return; const k = e.key.toLowerCase(); if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', ' '].includes(k)) e.preventDefault(); keys.add(k);
  if (!e.repeat) press(k); });
addEventListener('keyup', e => keys.delete(e.key.toLowerCase()));
// the screen buttons: held while a finger is on them (several at once), a tap for gears and reset
for (const b of Array.from(R.querySelectorAll<HTMLButtonElement>('#pad button[data-key]'))) { const k = b.dataset.key!, hold = k.startsWith('arrow') || k === 'i' || k === ' ' || k === 'v';   /* the start button (시동) is held to crank, the handbrake held to lock the rears, the mirror held to look back */
  const on = (e: PointerEvent) => { e.preventDefault(); b.setPointerCapture(e.pointerId); b.classList.add('on'); if (hold) keys.add(k); else press(k); };
  const off = (e: PointerEvent) => { e.preventDefault(); b.classList.remove('on'); if (hold) keys.delete(k); };
  b.addEventListener('pointerdown', on); b.addEventListener('pointerup', off); b.addEventListener('pointercancel', off); b.addEventListener('lostpointercapture', () => { b.classList.remove('on'); if (hold) keys.delete(k); });
  b.addEventListener('contextmenu', e => e.preventDefault()); }
$<HTMLInputElement>('touch').checked = matchMedia('(pointer: coarse)').matches; document.body.classList.toggle('touch', $<HTMLInputElement>('touch').checked);
$<HTMLInputElement>('touch').addEventListener('change', e => document.body.classList.toggle('touch', (e.target as HTMLInputElement).checked));
// the HUD's settings (docs/systems/110 G3): the touch controls' size and opacity, the left-handed layout, the lever or buttons
{ const prefs = () => { const v = (id: string) => +$<HTMLInputElement>(id).value; $('hudSizev').textContent = `${Math.round(v('hudSize') * 100)}%`; $('hudAlphav').textContent = `${Math.round(v('hudAlpha') * 100)}%`;
    HUD.setPrefs({ size: v('hudSize'), alpha: v('hudAlpha'), left: $<HTMLInputElement>('hudLeft').checked, shifter: $<HTMLSelectElement>('shifter').value === 'buttons' ? 'buttons' : 'lever' }); };
  for (const id of ['hudSize', 'hudAlpha']) $(id).addEventListener('input', prefs); for (const id of ['hudLeft', 'shifter']) $(id).addEventListener('change', prefs); prefs(); }
const down = (...ks: string[]) => ks.some(k => keys.has(k));
// the touch pedals (alpha 0.12): upright throttles, pressed and slid; the finger's height on a pedal is its opening (the
// bottom closed, the top wide open), its fill showing how far; let go, it closes. -1: no finger on it
/** the pad read this frame, and its rumble (docs/systems/131 item 3) */ let pad: Gamepad | null | undefined = null; const rumble = new Rumble();
const pedal = { gas: -1, brake: -1 }, padIn = { gas: 0, brake: 0, steer: 0, start: false, clutch: 0 };   /* padIn: a gamepad's triggers and stick, read each frame */
for (const b of Array.from(R.querySelectorAll<HTMLElement>('#pad .pedal'))) { const which = b.classList.contains('gas') ? 'gas' : 'brake';
  const show = () => { b.setAttribute('aria-valuenow', Math.max(0, pedal[which]).toFixed(2)); };   /* the plate and its bar drawn by the HUD each frame (ui/hud) */
  const at = (e: PointerEvent) => { const r = b.getBoundingClientRect(); pedal[which] = pedalValue(e.clientY, r.top, r.height); show(); };
  b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture(e.pointerId); b.classList.add('on'); at(e); });
  b.addEventListener('pointermove', e => { if (b.hasPointerCapture(e.pointerId)) at(e); });
  const off = () => { b.classList.remove('on'); pedal[which] = -1; show(); };
  b.addEventListener('pointerup', off); b.addEventListener('pointercancel', off); b.addEventListener('lostpointercapture', off); b.addEventListener('contextmenu', e => e.preventDefault()); }
/** a gamepad's right and left triggers (throttle and brake, as far as pressed) and left stick (steering), where the browser has one */
function readPad() { padIn.gas = 0; padIn.brake = 0; padIn.steer = 0; padIn.start = false; padIn.clutch = 0; let g: Gamepad | null | undefined; try { g = Array.from(navigator.getGamepads?.() ?? []).find(q => q?.connected); } catch { g = null; } pad = g; if (!g) return;
  if (g.buttons.some(b => b.pressed) || g.axes.some(a => Math.abs(a) > 0.3)) HUD.keysUsed();   /* docs/systems/110 G3 */
  padIn.gas = g.buttons[7]?.value ?? 0; padIn.brake = g.buttons[6]?.value ?? 0; padIn.start = !!g.buttons[3]?.pressed; padIn.clutch = g.buttons[4]?.value ?? 0;   /* Y: the start (held), LB: the clutch */ const a = g.axes[0] ?? 0; padIn.steer = Math.abs(a) > 0.08 ? -a : 0; }
function controls(dt: number): Controls { const left = down('arrowleft', 'a'), right = down('arrowright', 'd'), want = left === right ? 0 : left ? 1 : -1;
  if (wheelHeld) input.steer = wheelSteer; else if (padIn.steer && !left && !right) input.steer = padIn.steer; else
  { /* docs/systems/131 item 1: on the path steering the middle is the way the front axle goes, so the keys come back to it (and across it) quickly */
    const back = st.pathSteer ? 8 : 4, k = st.pathSteer && (want - input.steer) * input.steer < 0 ? back : 2.6;
    input.steer += want === 0 ? -Math.sign(input.steer) * Math.min(Math.abs(input.steer), dt * back) : Math.max(-dt * k, Math.min(dt * k, want - input.steer)); }
  // review 169: reverse. Holding the brake at a standstill for half a second engages it; then the brake drives backwards
  // (capped about 20 km/h) and the accelerator brakes; the accelerator at a standstill puts it back in first
  const gasA = Math.max(pedal.gas, padIn.gas > 0.02 ? padIn.gas : -1), brakeA = Math.max(pedal.brake, padIn.brake > 0.02 ? padIn.brake : -1);   // the analog pedals' own amounts (-1: none)
  const ps = { throttle: input.throttle, brake: input.brake, reverse: car.reverse, revHold }, said = pedalStep(ps, { gasA, brakeA, gasKey: down('arrowup', 'w'), brakeKey: down('arrowdown', 's'), shift: down('shift'), progressive: st.progressive, speed: car.speed }, dt);   // ui/drivecam.ts
  input.throttle = ps.throttle; input.brake = ps.brake; car.reverse = ps.reverse; revHold = ps.revHold; if (said) say(said); input.hand = down(' ') ? 1 : 0;
  let steer = input.steer; if (st.pathSteer) steer = pathSteer(car, steer, st.assist ? 0.5 : 0); else if (st.assist) { const over = car.r - car.speed * T.at(car.s).k; if (Math.abs(over) > 0.1 && Math.sign(over) === Math.sign(-car.vy)) steer += Math.atan2(car.vy, Math.max(5, car.vx)) / usefulLock(car.spec, car.speed, car.tyre.mu) * 0.7; }
  const most = car.spec.steerLock * Math.PI / 180 / usefulLock(car.spec, car.speed, car.tyre.mu);
  // the traction assist (review 147, for the keyboard, which cannot feather a pedal): the throttle eased while a driven wheel spins past about 10 %
  let thr = input.throttle; if (st.tcs && car.speed > 2) { const f = car.spec.tech?.drive?.front ?? 0, sx = Math.max(...[0, 1, 2, 3].filter(i => (i < 2 ? f : 1 - f) > 0).map(i => car.slipX[i]!)); if (sx > 0.08) thr *= Math.max(0.15, 1 - (sx - 0.08) / 0.12); }
  if (car.reverse && car.speed * 3.6 > 20) thr = 0;
  // docs/systems/110 G1: the start control held (I or Enter, the 시동 button, a gamepad's Y); the clutch (F, a gamepad's LB) only for a manual box, else the automatic clutch alone
  const clutch = !st.auto ? Math.max(down('f') ? 1 : 0, padIn.clutch) : 0;
  return { steer: Math.max(-most, Math.min(most, steer)), throttle: thr, brake: input.brake, handbrake: input.hand, gear: manualGear, start: down('i', 'enter') || padIn.start, ...(clutch > 0 || car.engine.stallable ? { clutch } : {}) }; }
// ---- the loop ----
/** docs/systems/131 item 2: the drawn pose between physics steps */ const interp = new Interp(); let wheelTurnPrev = 0;
let last = performance.now(), acc = 0, running = true, looping = true;   // running: wanted on (a host pauses it); looping: a frame asked for
function frame(now: number) { const el = Math.min(0.1, (now - last) / 1000); pace(now - last); last = now; acc += el; clock += el; msgT -= el; readPad();
  const drawn = race ? race.cars.map(e => e.car) : [car];
  while (acc >= DT) { acc -= DT; for (const c of drawn) interp.keep(c); wheelTurnPrev = wheelTurn; if (st.pilot && !car.engine.fuelled) car.engine.startNow(); const u = burn ? { ...controls(DT), throttle: 0.35, brake: 0, steer: 0 } : st.pilot ? pilot.drive(car) : controls(DT);
    if (race) { race.step(DT, u); wheelTurn = race.player!.wheelTurn; if (race.done && !$('results').dataset.shown && finishAt >= 0 && clock - finishAt > 2.4) results();   /* the finish's card first (docs/systems/142 item 4) */ } else { car.step(DT, u); wheelTurn += (car.w[0]! + car.w[1]!) / 2 * DT; }
    if (tele.on) tele.tele.record(car, clock, u, st.pilot ? u.steer : input.steer);
    if (burn) { car.p.splice(0, 3, ...burn.p); car.q.splice(0, 4, ...burn.q); car.v.fill(0); car.om.fill(0); car.w[2] = car.w[3] = 14; if ((burn.t -= DT) <= 0) burn = null; }   /* the rear tyres spinning on the spot */
    for (const c of race ? race.cars.map(e => e.car) : [car]) { marks(c); fence(c); }
    // lap: forward across the start line
    if (!race && T.gap(prevS, START) > 0 && T.gap(car.s, START) <= 0 && car.vx > 1) { if (lapStart >= 0) { lastLap = clock - lapStart; const before = bestLap; if (!bestLap || lastLap < bestLap) bestLap = lastLap; say(`한 바퀴 ${fmt(lastLap)}`); designRun(lastLap); lapTrace(lastLap); if (!st.pilot) onLap(lastLap, before); } traceCur = []; lapStart = clock; }
    prevS = car.s;
    if (dirtGrows && car.speed > 1) { const grass = car.onGrass.filter(Boolean).length / 4; myWear[2] = Math.min(1, myWear[2] + DT * car.speed * (grass * 0.0012 + 0.000004)); }   /* mud off the grass quickly, road dust slowly */
    if (car.over) { say('뱅크 꼭대기를 넘어갔습니다 — 트랙으로 복귀'); car.over = false; car.place(car.s, 0, 0); } if (car.upset && car.speed < 3) { say('차가 뒤집혔습니다 — 트랙으로 복귀'); car.place(car.s, 0, 0); } }
  designRun();
  interp.apply(drawn, acc / DT); const wheelTurnNow = wheelTurn; if (Math.abs(wheelTurn - wheelTurnPrev) < 5) wheelTurn = wheelTurnPrev + (wheelTurn - wheelTurnPrev) * Math.min(1, acc / DT);   // drawn between the steps; the physics' own pose put back below
  for (const p of puffs) { p.x += p.vx * el; p.y += p.vy * el; p.z += 0.4 * el; p.r += 0.9 * el; p.a -= 0.4 * el; } while (puffs.length && puffs[0]!.a <= 0) puffs.shift(); for (let i = puffs.length - 1; i >= 0; i--) if (puffs[i]!.a <= 0) puffs.splice(i, 1);
  // the camera: on the car, a little ahead of where it is going
  const lead = Math.min(10, car.speed * 0.2), tx = car.x + Math.cos(car.yaw) * lead, ty = car.y + Math.sin(car.yaw) * lead, tz = T.height(car.s, car.off);
  camX += (tx - camX) * Math.min(1, el * 5); camY += (ty - camY) * Math.min(1, el * 5); camZ += (tz - camZ) * Math.min(1, el * 5);
  if (lookAt) { camX = lookAt[0]; camY = lookAt[1]; camZ = lookAt[2]; }   /* a page test's fixed view of some place (review 148) */
  if (!st.free) { const vh = car.speed > 2 ? Math.atan2(Math.sin(car.yaw) * car.vx + Math.cos(car.yaw) * car.vy, Math.cos(car.yaw) * car.vx - Math.sin(car.yaw) * car.vy) : car.yaw, d = Math.atan2(Math.sin(vh - camAng), Math.cos(vh - camAng)); camAng += d * Math.min(1, el * 2.5); }   // the turning camera follows where the car goes, gently
  turnCam();
  camShot = null;
  crashK *= Math.exp(-el * 6); camCut = false;
  { const bk = keys.has('v'); if (bk !== dcam.back) { dcam.back = bk; camCut = true; } }   /* the look back (V, the mirror button): held; a cut each way, no smear */
  if (live && camView === 'cine' && !lookAt && !st.free) { const b = car.base, q = tshot.step(TCAMS, { x: b[0], y: b[1], z: b[2] - (car.rings[0]!.rest + car.rings[2]!.rest) / 2, yaw: car.yaw, vx: car.v[0], vy: car.v[1], speed: car.speed, r: car.r, pitch: car.pitchW, roll: car.rollW }, car.s, (a, c) => T.gap(a, c), VW / VH, el);
    if (q) { camShot = q.shot; camCut = q.cut; } }
  else if (live && perspective(camView) && !lookAt && !st.free) { const b = car.base, E = eyes(), W2 = T.spec.width / 2;
    const ground = (x: number, y: number) => { const q = T.locate(x, y, car.s); return T.height(q.s, Math.max(-W2, Math.min(W2, q.off))); };
    camShot = dcam.step(camView === 'cabin' && !E.seat ? 'hood' : camView, { x: b[0], y: b[1], z: b[2] - (car.rings[0]!.rest + car.rings[2]!.rest) / 2, yaw: car.yaw, vx: car.v[0], vy: car.v[1], speed: car.speed, r: car.r, pitch: car.pitchW, roll: car.rollW + car.roll * 0.5 }, E, ground, VW / VH, el, carAim(), camView === 'cabin' ? headOf() : undefined); }
  if (camShot && shakeK > 0) camShot = shaken(camShot, camShake({ t: clock, kmh: car.speed * 3.6, kerb: [0, 1, 2, 3].filter(i => roadOf(car, i) === 'kerb').length, heave: car.vzb, crash: crashK }, shakeK, camView === 'cabin' && !eyes().seat ? 'hood' : camView));
  { const kb = [0, 1, 2, 3].filter(i => roadOf(car, i) === 'kerb').length; if (kb > vibKerb && car.speed > 8) vibrate(8); vibKerb = kb; if (car.gear !== vibGear) { if (car.speed > 1) vibrate(10); vibGear = car.gear; } }
  document.body.classList.toggle('cab-nowheel', camView === 'cabin' && !!camShot && !cabinHudWheel);   /* docs/systems/118 D1: the real wheel is in sight */
  { const R = SCN.railway; let len = 0; for (let k = 0; k + 1 < R.length; k++) len += Math.hypot(R[k + 1]![0] - R[k]![0], R[k + 1]![1] - R[k]![1]);   // the train: now and then along the line
    if (train.d < 0) { train.wait -= el; if (train.wait <= 0) train.d = 0; } else { train.d += 24 * el; if (train.d > len + 80) { train.d = -1; train.wait = 70 + Math.random() * 120; } }
    if (snd) { const q = trainCars()[0]; snd.train = q ? Math.max(0, 1 - Math.hypot(q.x - car.x, q.y - car.y) / 400) : 0; } }
  stepLamps(lampSt, el, car.sw ?? 0); drawWorld(el); drawPuffs(); drawSteam(el); dials(); hud(); mini(); insp.update(car, performance.now()); sounds(); tele.draw(car, input.steer); if (pad && !st.pilot) rumble.feel(pad, rumbleOf({ cues: [0, 1, 2, 3].map(i => skidOf(car, i)), kerb: [0, 1, 2, 3].map(i => roadOf(car, i) === 'kerb'), speed: car.speed, abs: car.absOn, t: clock }), clock); else rumble.feel(pad, { strong: 0, weak: 0 }, clock); (live ? 0 : sprites.work(5)); if (!live) for (const sp of others.values()) sp.work(2); interp.restore(); wheelTurn = wheelTurnNow; paceEnd(); if (running) requestAnimationFrame(frame); else looping = false; }
// ---- page ----
const pick = $<HTMLSelectElement>('car'); if (!H.oneMake) { for (const id of RACE_CARS) pick.add(new Option(raceSpec(id).name, id));   // the game's page: the design alone (docs/systems/113 V0)
{ const g = document.createElement('optgroup'); g.label = '새 3D 차 (레퍼런스 시트로 제작)'; for (const id of NEW_CARS) g.append(new Option(raceSpec(id).name, id)); pick.append(g); }
{ const g = document.createElement('optgroup'); g.label = '실험: 시대 밖의 차'; for (const id of EXP_CARS) g.append(new Option(`${raceSpec(id).name} — ${raceSpec(id).era}`, id)); pick.append(g); } }
// the 959 one-make field (docs/systems/113 V0): offered on the page of its own, the only field on the game's (the choice hidden)
{ const lu = $<HTMLSelectElement>('lineup'); lu.add(new Option('959 원메이크', 'p959')); lu.add(new Option('꾸러미 차', 'pkg')); if (H.oneMake) { lu.value = H.field ?? 'p959'; (lu.closest('.row') as HTMLElement).hidden = true; } }
/** the design driven: first in the car list, a way back to the builder and a note in the drive tab */
const designBits: HTMLElement[] = [];
function showDesign() { for (const el of designBits.splice(0)) el.remove(); if (!DESIGN) return; const g = document.createElement('optgroup'); g.label = '부품 빌더의 설계'; g.append(new Option(`${DESIGN.d.name} (설계)`, DESIGN.id)); pick.prepend(g); SHORT[DESIGN.id] = DESIGN.d.name.slice(0, 16);
  const a = document.createElement('a'); a.className = 'btn'; a.href = 'builder.html'; a.textContent = '← 부품 빌더로'; const n = document.createElement('p'); n.className = 'note'; n.textContent = `설계 "${DESIGN.d.name}"을 시험 주행합니다. 랩 타임과 낸 최고 속도가 설계에 기록되어 빌더의 "측정"에 나옵니다.`;
  if (H.onDesign) a.addEventListener('click', e => { e.preventDefault(); H.onDesign!(); });
  R.querySelector('section[data-tab="drive"]')?.prepend(a, n); designBits.push(g, a, n); }
showDesign();
pick.value = carId;
// the race tab's own list of cars to pick as opponents (review 162)
{ const box = $('picklist'); for (const id of ALL_CARS) { const l = document.createElement('label'); l.className = 'check'; const c = document.createElement('input'); c.type = 'checkbox'; c.value = id; c.checked = ['dueSSJ35', 'fnTT33', 'bmw315'].includes(id); l.append(c, ` ${shortName(id)}`); box.append(l); }
  box.addEventListener('change', () => { const on = Array.from(box.querySelectorAll<HTMLInputElement>('input:checked')); if (on.length > 7) (on.find(i => i !== document.activeElement) ?? on[0]!).checked = false; }); }
if (!H.oneMake) $<HTMLSelectElement>('lineup').addEventListener('change', e => { $('pickbox').hidden = (e.target as HTMLSelectElement).value !== 'pick'; ($('opp').closest('.row') as HTMLElement).hidden = !$('pickbox').hidden; });
pick.addEventListener('change', () => { carId = pick.value; if (race) stopRace(); else choose(pick.value); pick.blur(); });
/** where the bonnet's and the driver's eyes are on this car's mesh (worked out once a mesh) */
const eyes = (): CarEyes => { const M = sprites.mesh; let e = eyesOf.get(M); if (!e) { e = carEyes(M); eyesOf.set(M, e); } return e; };
/** a view this car and browser can have: the perspective ones need the live renderer, the driver's seat a seat */
const viewOk = (v: CamView) => v === 'cabin' ? !!live && !!eyes().seat : perspective(v) ? !!live : true;
/** a view taken (kept in this browser, told to the host); announce: a line on the picture */
function useView(v: CamView, announce = false) { if (perspective(v) && !live) v = 'top';   /* a seatless car's driver's seat: the bonnet's eye, the choice kept */ camView = v; if (st.free) setFree(false);
  if ((v === 'cine') !== st.cine) setCine(v === 'cine'); $<HTMLSelectElement>('camview').value = v; dcam.reset(); camAng = car.yaw; R.querySelector('#pad')?.toggleAttribute('data-noback', v === 'cine' || v === 'top');
  try { localStorage.setItem(CAM_KEY, v); } catch { /* not kept */ } H.onCamera?.(v); if (announce) say(`카메라: ${CAM_VIEWS.find(c => c.id === v)!.name}`); camShow(); }
/** where the car sits on the picture (0 top .. 1 bottom) so the screen's controls and the gauges below the middle of the
 *  picture leave it clear (none: the rig's own); measured again after each resize */
let aimY: number | undefined, aimAt = -1;
function carAim(): number | undefined { if (aimAt === fitN) return aimY; aimAt = fitN; aimY = undefined; const W = innerWidth, Hh = innerHeight, x0 = W * 0.32, x1 = W * 0.68; let top = 0;
  const pad = document.getElementById('pad'); if (pad && getComputedStyle(pad).display !== 'none') for (const e of Array.from(pad.querySelectorAll<HTMLElement>('button, .wheel, .lever'))) { const r = e.getBoundingClientRect(); if (r.width && r.right > x0 && r.left < x1) top = Math.max(top, (Hh - r.top) / Hh); }
  { const g = document.getElementById('hcl')?.getBoundingClientRect(); if (g && g.width && g.right > x0 && g.left < x1) top = Math.max(top, (Hh - g.top) / Hh); }   /* the gauges (docs/systems/110 G3) */
  if (top > 0) aimY = Math.min(0.66, Math.max(0.52, 1 - top - 0.12)); return aimY; }
const setCine = (on: boolean) => { st.cine = on; ($('cine') as HTMLInputElement).checked = on; tshot.cam = -1; };
$<HTMLInputElement>('cine').addEventListener('change', e => useView((e.target as HTMLInputElement).checked ? 'cine' : CAM_DEFAULT));
$<HTMLInputElement>('blur').addEventListener('change', e => { blurOn = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('lamps').addEventListener('change', e => { lampsOn = (e.target as HTMLInputElement).checked; lampSt.low = lampsOn; if (!lampsOn) lampSt.high = false; });   /* the head lamps (review 117) */
$<HTMLSelectElement>('fx').addEventListener('change', e => { fxMode = +(e.target as HTMLSelectElement).value; heldAt = -1; (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('fxK').addEventListener('input', e => { fxK = +(e.target as HTMLInputElement).value; });
$<HTMLInputElement>('filmRate').addEventListener('change', e => { filmRate = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('photoGround').addEventListener('change', e => { photoOn = (e.target as HTMLInputElement).checked; });   /* review 124 */
$<HTMLInputElement>('hdri').addEventListener('change', e => { hdriOn = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('progressive').addEventListener('change', e => { st.progressive = (e.target as HTMLInputElement).checked; document.body.classList.toggle('progressive', st.progressive); });
$<HTMLInputElement>('sound').addEventListener('change', e => { if ((e.target as HTMLInputElement).checked) { snd = new Sound(); snd.volume = +$<HTMLInputElement>('vol').value; snd.fxVolume = +$<HTMLInputElement>('fxvol').value; } else { snd?.close(); snd = null; } });
// a context made outside a gesture (the shell turns the sound on after the page's load) starts suspended on phones: woken by the next touch or key
for (const ev of ['pointerdown', 'touchend', 'keydown'] as const) addEventListener(ev, () => { if (snd && snd.ctx.state !== 'running' && running) void snd.ctx.resume().catch(() => {}); }, { capture: true, passive: true });
$<HTMLInputElement>('vol').addEventListener('input', e => { if (snd) snd.volume = +(e.target as HTMLInputElement).value; });
$<HTMLInputElement>('fxvol').addEventListener('input', e => { if (snd) snd.fxVolume = +(e.target as HTMLInputElement).value; });
$('repair').addEventListener('click', e => { car.health = new Health(car.spec.hp, car.spec.cooling, Math.floor(Math.random() * 1e9)); say('엔진을 새것처럼 고쳤습니다'); (e.target as HTMLElement).blur(); });
// full screen (docs/systems/145 §4-5 (5)): asked for at the first touch on a phone (no button); where the browser cannot (an iPhone) the page fills the screen as it is
if (matchMedia('(pointer: coarse)').matches) addEventListener('pointerdown', () => { const el = document.documentElement as HTMLElement & { webkitRequestFullscreen?: () => void };
  if (!running || document.fullscreenElement) return; if (el.requestFullscreen) void el.requestFullscreen().catch(() => {}); else el.webkitRequestFullscreen?.(); setTimeout(fit, 150); }, { once: true, capture: true });
// the debug panel of the drive's fields (ui/drivefields.ts): the developers' mode and the page of its own; Tab opens and closes it, Esc closes it
const panelOn = H.panel ?? !H.root;
if (panelOn) { const host = (R === document ? document.body : R as HTMLElement); mountPanel(host, F); if (!document.getElementById('gh-dbg-css')) { const st = document.createElement('style'); st.id = 'gh-dbg-css'; st.textContent = PANEL_CSS; document.head.append(st); } }
const drawer = (open?: boolean) => { if (!panelOn) return; const on = open ?? !document.body.classList.contains('drawer-open'); document.body.classList.toggle('drawer-open', on); if (!on) (document.activeElement as HTMLElement | null)?.blur(); };
addEventListener('keydown', e => { if (!running || !panelOn) return; if (e.key === 'Tab' && !(e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement || e.target instanceof HTMLButtonElement)) { e.preventDefault(); drawer(); } else if (e.key === 'Escape' && document.body.classList.contains('drawer-open')) drawer(false); });
// the surface (review 145): the period's concrete with its five bumps, or resurfaced smooth for the fast cars; the drawn ground follows
// the track (review 162): everything that hangs on it built again: the scenery, the ground, the fence, the cameras,
// the minimap, the rubbered line, the props at the pits; the car put back behind the line; a race stopped
const TRACK_NOTE: Record<string, string> = { millbrook: '1907년 콘크리트 오벌을 본뜬 트랙. 두 뱅크와 요철이 있습니다. 핸디캡 기록이 있습니다.', road: '가상의 1930년대 로드 코스: 3.77 km, 폭 13 m, 완전히 평평합니다(뱅크·요철 없음). 느린 헤어핀(반지름 25 m), 빠른 스위퍼(250 m), S자, 채플 복합 코너, 긴 직선 둘. 핸디캡 기록이 있습니다.', speed: '최고 속도 시험장: 15 km 직선 둘과 반지름 1.2 km의 평평한 180° 곡선 둘, 폭 16 m, 한 바퀴 37.5 km. 출발선에서 400 m, 1 km, 1 km마다 거리판, 11~12 km에 플라잉 1 km 계측 기둥. 핸디캡 기록이 없어 레이스는 동시 출발만 됩니다.' };
function showTrack() { const name = TD.label.replace(/\s*\(.*$/, ''); $('title').textContent = `${name} 시험 주행`; document.title = `${name} 시험 주행`; $('tracknote').textContent = TRACK_NOTE[TD.id] ?? '';
  $('surfaceBox').hidden = !T.spec.bumps.length; const ok = handicapOK(), mode = $<HTMLSelectElement>('mode'); (mode.options[0] as HTMLOptionElement).disabled = !ok; if (!ok) mode.value = 'scratch'; }
function useTrack(id: string) { if (race) { race = null; others.clear(); $('board').innerHTML = ''; $('race').textContent = '레이스 시작'; }
  TD = trackDef(id); T = TD.make(); T.bumpK = $<HTMLSelectElement>('surface').value === 'smooth' ? 0 : 1; START = startOf(T); SCN = TD.scenery(T); COL = Collider.of(T, SCN); hits(); if (car) COL.equip(car); TCAMS = trackCams(T); FENCE = T.spec.width / 2 + 1.5; miniBox();
  broken.clear(); dirtyChunks.clear(); fenceGpu.clear(); debris.length = 0; debris3.pieces.length = 0; skids.length = 0; puffs.length = 0; train.d = -1; train.wait = 40; tshot.cam = -1;
  if (liveR) { const t0 = performance.now(), g = groundData(T, SCN, START, TD.groundStep); liveR.setGround(g); liveR.setTrack(T.length, T.spec.width, T.spec.joints, START, rubberLine(T)); if (propBase) placeProps(liveR, T, propPlaces(), propBase); console.info(`track ${TD.id}: ${T.length} m, ground ${g.n} vertices, ${Math.round(performance.now() - t0)} ms`); }
  try { localStorage.setItem(TRACK_KEY, TD.id); } catch { /* not kept */ }
  showTrack(); choose(carId); camX = car.x; camY = car.y; camZ = 0; camAng = car.yaw; }
{ const sel = $<HTMLSelectElement>('trackSel'); for (const t of TRACKS) sel.add(new Option(t.label, t.id)); sel.value = TD.id; sel.addEventListener('change', () => { useTrack(sel.value); sel.blur(); say(`트랙: ${TD.label}`); }); }
$<HTMLSelectElement>('surface').addEventListener('change', e => { T.bumpK = (e.target as HTMLSelectElement).value === 'smooth' ? 0 : 1; liveR?.setGround(groundData(T, SCN, START, TD.groundStep)); say(T.bumpK ? '노면: 1930년대 원형 (요철 있음)' : '노면: 재포장 (요철 없음)'); });
document.addEventListener('fullscreenchange', () => setTimeout(fit, 100));
$('race').addEventListener('click', e => { startRace(); (e.target as HTMLElement).blur(); });
$('practice').addEventListener('click', e => { stopRace(); $('race').textContent = '레이스 시작'; (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('auto').addEventListener('change', e => { st.auto = (e.target as HTMLInputElement).checked; car.auto = st.auto; manualGear = car.gear; });
$<HTMLInputElement>('pilot').addEventListener('change', e => { st.pilot = (e.target as HTMLInputElement).checked; if (st.pilot) { car.auto = true; } else car.auto = st.auto; });
$<HTMLInputElement>('assist').addEventListener('change', e => { st.assist = (e.target as HTMLInputElement).checked; });
$<HTMLSelectElement>('guide').addEventListener('change', e => { guideSet = (e.target as HTMLSelectElement).value as GuideSetting; (e.target as HTMLElement).blur(); });   /* 주행 가이드라인 (docs/systems/133 §5) */
$<HTMLInputElement>('pathSteer').addEventListener('change', e => { st.pathSteer = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('rumble').addEventListener('change', e => { rumble.on = (e.target as HTMLInputElement).checked; });
$<HTMLSelectElement>('ignition').addEventListener('change', e => { st.ignition = (e.target as HTMLSelectElement).value === 'auto' ? 'auto' : 'direct'; engineMode(); if (st.ignition === 'auto' && !car.engine.fuelled) car.engine.startNow(); (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('stall').addEventListener('change', e => { st.stall = (e.target as HTMLInputElement).checked; engineMode(); });
$<HTMLSelectElement>('damper').addEventListener('change', e => { car.damperMode = (e.target as HTMLSelectElement).value as 'sport' | 'comfort'; });   /* review 158 */
$<HTMLInputElement>('tcs').addEventListener('change', e => { st.tcs = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('chase').addEventListener('change', e => { st.chase = (e.target as HTMLInputElement).checked; camAng = car.yaw; if (camView !== 'top') useView('top'); });
// ---- the free camera: drag to turn it round the car and tilt it, the wheel or a pinch to come closer or go further ----
// The pictures are baked for one height and one scale, so a new height or scale bakes them again (a moment after the
// gesture ends); turning needs nothing new (the pictures are kept for 64 headings).
const ZOOM = [4, 6, 8, 12, 16, 20, 25, 30, 40, 50, 65, 80, 100, 130], PMIN = 15, PMAX = 85;
let bakeT = 0;
function rebake(full = !live) { SP = Math.sin(pitchDeg * Math.PI / 180); CP = Math.cos(pitchDeg * Math.PI / 180); ($('pitch') as HTMLInputElement).value = String(pitchDeg); $('pitchv').textContent = `${pitchDeg}°`; camShow(); if (!full) return;   // live: nothing to bake
  propSprites.clear(); const small = matchMedia('(pointer: coarse)').matches;
  sprites = new CarSprites(meshOf(carId, myNum), mm, pitchDeg, car.spec.steerLock * Math.PI / 180, { outline: 3, glass: 0.8 }, small ? 1200 : 2400); sprites.prepare([0]); (live ? 0 : sprites.work(300));
  for (const e of [...others.keys()]) { const sp = new CarSprites(meshOf(e.id, numOf(e)), mm, pitchDeg, e.car.spec.steerLock * Math.PI / 180, { outline: 3, glass: 0.8 }, small ? 400 : 900); sp.prepare([0]); others.set(e, sp); }
  ($('pitch') as HTMLInputElement).value = String(pitchDeg); $('pitchv').textContent = `${pitchDeg}°`; camShow(); }
const camShow = () => { $('camv').textContent = perspective(camView) && live ? `${CAM_VIEWS.find(c => c.id === camView)!.name} · V(거울 버튼)를 누르는 동안 뒤 보기 · C로 시점 바꾸기` : `${st.free ? '자유' : st.chase ? '따라 돎' : '북쪽 위'} · 높이 ${pitchDeg}° · ${mm} mm/픽셀 · 방향 ${Math.round(((90 - camAng * 180 / Math.PI) % 360 + 360) % 360)}°`; };
/** a new height or scale, baked once the gesture has rested */
function want(p: number, m: number) { p = Math.max(PMIN, Math.min(PMAX, Math.round(p / (live ? 1 : 5)) * (live ? 1 : 5)));   /* live: any whole degree, at once */ if (p === pitchDeg && m === mm) return; pitchDeg = p; mm = m; SP = Math.sin(p * Math.PI / 180); CP = Math.cos(p * Math.PI / 180);
  ($('scale') as HTMLSelectElement).value = String(m); camShow(); clearTimeout(bakeT); if (live) rebake(); else bakeT = setTimeout(rebake, 250) as unknown as number; }
const zoom = (step: number) => { const i = ZOOM.indexOf(mm), k = Math.max(0, Math.min(ZOOM.length - 1, (i < 0 ? ZOOM.findIndex(z => z >= mm) : i) + step)); want(pitchDeg, ZOOM[k]!); };
const setFree = (on: boolean) => { st.free = on; ($('free') as HTMLInputElement).checked = on; if (!on) camAng = car.yaw; camShow(); };
{ const ptrs = new Map<number, { x: number; y: number }>(); let pinch0 = 0, pitch0 = 0, dy0 = 0;
  cv.style.touchAction = 'none';
  cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY }); pitch0 = pitchDeg; dy0 = 0;
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch0 = Math.hypot(a!.x - b!.x, a!.y - b!.y); } });
  cv.addEventListener('pointermove', e => { const p = ptrs.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
    if (camShot) return;   /* the perspective views follow the car on their own: the player does not turn them (the user's "추격 카메라 못 돌리게") */
    if (ptrs.size === 1) { if (!st.free) setFree(true); camAng -= dx * 0.008; dy0 += dy; const np = Math.max(PMIN, Math.min(PMAX, pitch0 + dy0 * 0.25)); if (Math.round(np / (live ? 1 : 5)) * (live ? 1 : 5) !== pitchDeg) want(np, mm); camShow(); }
    else if (ptrs.size === 2 && pinch0 > 0) { const [a, b] = [...ptrs.values()], d = Math.hypot(a!.x - b!.x, a!.y - b!.y); if (d / pinch0 > 1.3) { zoom(-1); pinch0 = d; } else if (pinch0 / d > 1.3) { zoom(1); pinch0 = d; } } });
  const up = (e: PointerEvent) => { ptrs.delete(e.pointerId); pinch0 = 0; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', e => { e.preventDefault(); zoom(e.deltaY > 0 ? 1 : -1); }, { passive: false });
  cv.addEventListener('dblclick', () => setFree(false));
  addEventListener('keydown', e => { if (!running || e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return; const k = e.key;
    if (camShot && (k === ',' || k === '<' || k === '.' || k === '>')) return;   /* nor the keys */
    if (k === ',' || k === '<') { if (!st.free) setFree(true); camAng += 0.12; camShow(); } if (k === '.' || k === '>') { if (!st.free) setFree(true); camAng -= 0.12; camShow(); }
    if (k === '-' || k === '_') zoom(1); if (k === '=' || k === '+') zoom(-1);
    if (k === 'PageUp') { e.preventDefault(); want(pitchDeg + 5, mm); } if (k === 'PageDown') { e.preventDefault(); want(pitchDeg - 5, mm); } if (k === 'Home') setFree(false); }); }
{ const t = $<HTMLInputElement>('live'); t.checked = liveOK; t.disabled = !liveOK; if (!liveOK) $('livenote').textContent = '이 브라우저는 WebGL2가 없어 구운 그림으로 그립니다';
  t.addEventListener('change', () => { live = t.checked ? liveR : null; if (!live) rebake(true); t.blur(); }); }
const toonRows = () => { for (const id of ['toonBRow', 'toonSRow', 'glassReflRow']) $(id).hidden = look !== 'toon'; };
$<HTMLSelectElement>('look').addEventListener('change', e => { look = (e.target as HTMLSelectElement).value as typeof look; toonRows(); (e.target as HTMLElement).blur();
  // the machinery's look follows (the drift look's engines and suspensions: render/car/powertrain/style.ts); the cars built again in it
  const ps = styleForLook(look === 'drift' ? 4 : 2); if (ps !== partStyle()) { setPartStyle(ps); wingMeshes.clear(); lampMeshes.clear(); rebake(true); } }); toonRows();
$<HTMLInputElement>('toonB').addEventListener('input', e => { toonB = +(e.target as HTMLInputElement).value; $('toonBv').textContent = String(toonB); });
$<HTMLSelectElement>('smokeSize').addEventListener('change', e => { smoke.size = (e.target as HTMLSelectElement).value === 'normal' ? 0.7 : 1; (e.target as HTMLElement).blur(); });   /* 연기 크기 */
$<HTMLSelectElement>('smokeQ').addEventListener('change', e => { smokeSet((e.target as HTMLSelectElement).value); (e.target as HTMLElement).blur(); });
$<HTMLSelectElement>('glassRefl').addEventListener('change', e => { glassRefl = GLASS_REFL[(e.target as HTMLSelectElement).value as GlassRefl] ?? 1; (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('toonS').addEventListener('input', e => { toonS = +(e.target as HTMLInputElement).value; });
for (const [id, k] of [['wrust', 0], ['wfade', 1], ['wdirt', 2]] as const) $<HTMLInputElement>(id).addEventListener('input', e => { myWear[k] = +(e.target as HTMLInputElement).value; });
for (const [id, set] of [['mbK', (v: number) => { mbK = v; }], ['aoK', (v: number) => { aoK = v; }], ['reflK', (v: number) => { reflK = v; }], ['bloomK', (v: number) => { bloomK = v; }], ['deep', (v: number) => { deep = v; }], ['day', (v: number) => { day = v; }], ['dof', (v: number) => { dof = v; }]] as const) $<HTMLInputElement>(id).addEventListener('input', e => set(+(e.target as HTMLInputElement).value));
$<HTMLInputElement>('outW').addEventListener('input', e => { outW = +(e.target as HTMLInputElement).value; });
$<HTMLInputElement>('outK').addEventListener('input', e => { outK = +(e.target as HTMLInputElement).value; });
$<HTMLInputElement>('inK').addEventListener('input', e => { inK = +(e.target as HTMLInputElement).value; });
$<HTMLSelectElement>('innerOn').addEventListener('change', e => { innerOn = (e.target as HTMLSelectElement).value as typeof innerOn; (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('texK').addEventListener('input', e => { texK = +(e.target as HTMLInputElement).value; });
$<HTMLInputElement>('lightK').addEventListener('input', e => { lightK = +(e.target as HTMLInputElement).value; });
$<HTMLInputElement>('raysOn').addEventListener('change', e => { raysOn = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('artOn').addEventListener('change', e => { artOn = (e.target as HTMLInputElement).checked; });
$<HTMLInputElement>('wgrow').addEventListener('change', e => { dirtGrows = (e.target as HTMLInputElement).checked; });
$('wclean').addEventListener('click', e => { myWear[2] = 0; $<HTMLInputElement>('wdirt').value = '0'; say('차를 씻었습니다'); (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('num').addEventListener('change', e => { const el = e.target as HTMLInputElement, v = el.value.replace(/\D/g, '').slice(0, 3); el.value = v || myNum; if (v && v !== myNum) { myNum = v; rebake(true); say(`차 번호 ${v}`); } el.blur(); });
$<HTMLInputElement>('free').addEventListener('change', e => setFree((e.target as HTMLInputElement).checked));
$<HTMLInputElement>('pitch').addEventListener('change', e => { want(+(e.target as HTMLInputElement).value, mm); (e.target as HTMLElement).blur(); });
$<HTMLInputElement>('pitch').addEventListener('input', e => { $('pitchv').textContent = `${(e.target as HTMLInputElement).value}°`; if (live) want(+(e.target as HTMLInputElement).value, mm); });
$<HTMLSelectElement>('scale').addEventListener('change', e => { want(pitchDeg, +(e.target as HTMLSelectElement).value); (e.target as HTMLElement).blur(); });
let fitN = 0;
function fit() {   // the picture fills the window (review 145), in big pixels: one picture pixel to k screen pixels
  fitN++;
  // the low tier's picture at the frame time's scale of the window's pixels (docs/systems/151), stretched to the window
  const k = Math.max(1, Math.round(innerWidth / 900)), r = quality.tier === 'low' ? dyn.scale : 1, W0 = Math.ceil(innerWidth / k / 2) * 2, H0 = Math.ceil(innerHeight / k);
  VW = Math.ceil(W0 * r / 2) * 2; VH = Math.ceil(H0 * r);
  cv.width = VW; cv.height = VH; cv.style.width = `${W0 * k}px`; cv.style.height = `${H0 * k}px`; ctx.imageSmoothingEnabled = false; }
// ---- the frame's pace (docs/systems/151): the resolution following the frame time on the low tier; under ?dev=1 a
// small readout of the frames a second, the frame time (mean and worst), the script's time a frame and the picture ----
const dyn = new DynRes({ ...DYNRES_DEFAULT, get min() { return dynResMin(DYNRES_DEFAULT.min); } });   /* the look trial keeps the picture sharper: its floor 0.8 (render/live/carstyle.ts) */ let paceT0 = 0, paceN = 0, paceMs = 0, paceWorst = 0, paceJs = 0, paceAt = 0;
const paceBox = isDev((() => { try { return localStorage; } catch { return null; } })()) ? (() => { const d = document.createElement('div'); d.id = 'gh-fps';
  d.style.cssText = 'position:fixed;left:4px;top:4px;z-index:99;font:11px/1.25 ui-monospace,monospace;color:#fff;background:rgba(0,0,0,.6);padding:3px 5px;pointer-events:none;white-space:pre'; document.body.append(d); return d; })() : null;
function pace(ms: number) { paceT0 = performance.now(); if (!(ms > 0) || ms > 250) return; paceN++; paceMs += ms; paceWorst = Math.max(paceWorst, ms);
  if (live && quality.tier === 'low' && running && dyn.step(ms)) fit(); }
function paceEnd() { paceJs += performance.now() - paceT0; if (!paceBox || !paceN || paceT0 - paceAt < 500) return; paceAt = paceT0;
  if (!paceBox.isConnected) document.body.append(paceBox);
  paceBox.textContent = `${(1000 / (paceMs / paceN)).toFixed(0)} fps  ${(paceMs / paceN).toFixed(1)} ms (최대 ${paceWorst.toFixed(0)})\nJS ${(paceJs / paceN).toFixed(1)} ms  ${VW}x${VH} ×${quality.tier === 'low' ? dyn.scale.toFixed(1) : '1'}  ${quality.tier}`;
  paceN = 0; paceMs = 0; paceWorst = 0; paceJs = 0; }
addEventListener('resize', fit); addEventListener('orientationchange', () => setTimeout(fit, 200)); fit(); showTrack(); choose(carId); camX = car.x; camY = car.y; camZ = 0;
{ const sel = $<HTMLSelectElement>('camview'); for (const c of CAM_VIEWS) sel.add(new Option(c.name, c.id)); sel.addEventListener('change', () => { useView(sel.value as CamView); sel.blur(); }); }
useView(camView); camShow(); requestAnimationFrame(frame);
(globalThis as { __drive?: unknown }).__drive = { /** the drive's sound (null while off): the page tests read its context and gains */ get sound() { return snd; }, /** a race card shown now (the pictures' tools) */ card(c: Card) { showCard(c); }, set look(v: [number, number, number] | null) { lookAt = v; }, get car() { return car; }, /** the cockpit's steering wheel held at an angle (deg, left +; null: the drive's): the pictures' tools */ get wheelHold() { return wheelHold; }, set wheelHold(v: number | null) { wheelHold = v; }, get tele() { return tele; }, /** the perspective camera (its drag's orbit: the pictures' tools) */ get dcam() { return dcam; }, get L() { return live; }, get damage() { const e = dmg.get(car); return e ? { worst: e.D.worst, taken: e.D.taken } : null; }, get race() { return race; }, /** a race started with these fields (the page tools: tools/ref/perfcount.mjs) */ startRace(o: Record<string, string>) { for (const [k, v] of Object.entries(o)) F.set(k, v); startRace(); }, /** run the world on by t seconds at once, the test driver at the wheel (page tests on slow software GL) */ advance(t: number) { for (let k = 0; k < t / DT; k++) { const u = pilot.drive(car); if (race) race.step(DT, u); else car.step(DT, u); } }, get SCN() { return SCN; }, get T() { return T; }, /** the controls as the car gets them, the touch pedals' own amounts, the camera's last shot (alpha 0.12) */ get input() { return input; }, /** 연기 품질 now, and the smoke itself (its puffs, veil) */ get smokeTier() { return smokeNow(); }, get smoke() { return smoke; }, /** spin the rear wheels at a standstill for t seconds (the burnout's smoke) */ burnout(t: number) { burn = { t, p: [...car.p], q: [...car.q] }; }, /** the free orthographic view looking along `ang` (rad, world), tilted `pitch` degrees, `m` mm a pixel (the smoke's pictures) */ orbit(ang: number, pitch: number, m: number) { useView('top'); setFree(true); camAng = ang; want(pitch, m); }, get pedal() { return pedal; }, get shot() { return camShot; }, /** the trackside cameras (docs/systems/142 item 6) and the one on air */ get trackCams() { return TCAMS; }, get trackCam() { return tshot.cam; }, /** the chase camera (its orbit and tilt set by the smoke's pictures) */ get cam() { return dcam; }, /** a puff of smoke put out (the smoke's pictures) */ puff(k: SmokeKind, x: number, y: number, z: number, vx: number, vy: number, vz: number, a = 1) { smoke.emit(k, x, y, z, vx, vy, vz, a, z - 0.15); } };   // for the page tests (tools): place the car, read the scenery
const ready = Promise.all(loads).then(() => undefined);
return {
  pause() { if (!running) return; running = false; if (paceBox) paceBox.hidden = true; keys.clear(); input.throttle = 0; input.brake = 0; input.hand = 0; void snd?.ctx.suspend().catch(() => {}); },
  resume() { running = true; if (paceBox) paceBox.hidden = false; dyn.reset(); fit(); void snd?.ctx.resume().catch(() => {}); if (!looping) { looping = true; last = performance.now(); acc = 0; requestAnimationFrame(frame); } },
  get paused() { return !running; },
  restart() { if (race) { startRace(); return; } choose(carId); camX = car.x; camY = car.y; camZ = 0; camAng = car.yaw; },
  useDesign(d: Design | null) { DESIGN = d ? addDesign(d) : H.oneMake ? addDesign(stockOf()) : null; if (!DESIGN && carId.startsWith('design:')) carId = RACE_CARS[0]!; dTop = 0; dTopKept = 0; showDesign(); pick.value = carId;
    if (race) stopRace(); else choose(carId); camX = car.x; camY = car.y; camZ = 0; camAng = car.yaw; },
  setTrack(id: string) { if (id === TD.id) return; $<HTMLSelectElement>('trackSel').value = id; useTrack(id); },
  get track() { return TD.id; },
  race(o) { const set = (id: string, v: unknown) => { if (v !== undefined) $<HTMLSelectElement>(id).value = String(v); }; set('opp', o.opp); set('lineup', H.oneMake ? H.field ?? 'p959' : o.lineup); set('laps', o.laps); set('mode', o.mode); fieldSeed = (fieldSeed * 48271) % 2147483647;
    $('pickbox').hidden = $<HTMLSelectElement>('lineup').value !== 'pick'; startRace(); $('race').textContent = '다시 시작'; },
  get camera() { return camView; }, set camera(v: CamView) { if (v !== camView) useView(v); }, get cameras() { return CAM_VIEWS.map(c => c.id).filter(viewOk); },
  get speedFx() { return speedFxK; }, set speedFx(k: number) { speedFxK = Math.max(0, Math.min(1, k)); },
  get motionBlur() { return mbLevel; }, set motionBlur(k: number) { mbLevel = Math.max(0, Math.min(1, k)); }, get shake() { return (Object.keys(SHAKE_K) as ShakeLevel[]).find(l => SHAKE_K[l] === shakeK) ?? 'mid'; }, set shake(l: ShakeLevel) { shakeK = SHAKE_K[l] ?? SHAKE_K.mid; },
  get vibrate() { return vibOn; }, set vibrate(v: boolean) { vibOn = !!v; }, get inspector() { return insp.shown; }, set inspector(v: boolean) { insp.shown = !!v; },
  get cabinFov() { return dcam.cabinFov; }, set cabinFov(v: number) { dcam.cabinFov = v; }, get headMove() { return headMove; }, set headMove(v: HeadMove) { headMove = v; }, get cabinHudWheel() { return cabinHudWheel; }, set cabinHudWheel(v: boolean) { cabinHudWheel = v; },
  get raceNow() { return race; }, get engine() { return car.engine.label; }, ready, get drawerOpen() { return document.body.classList.contains('drawer-open'); }, drawer(open: boolean) { drawer(open); },
  set(id: string, v: boolean | string | number) { F.set(id, v); }, get(id: string) { return F.read(id); } };
}
// a page of its own: the drive's markup is on it (the game's page mounts it on a screen instead)
if (typeof document !== 'undefined' && document.getElementById('view') && !document.getElementById('gh-app')) mountDrive();
