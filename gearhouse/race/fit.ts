// The fit of a design's parts (docs/systems/99 part 2, C2): whether its engine goes into its base's engine bay, its
// torque into the base's mounts and gearbox, its tyres under the arches. Each check gives one of three verdicts (doc 99
// 2-4): 'ok' (it fits), 'modified' (it fits with work: the work's cost, mass and reliability go into the car's
// figures, race/design.ts), 'blocked' (it cannot be built so) — and the fixes that would make it fit, each a change to
// the design the builder can apply (DesignPatch) with its rough cost. Pure; the fixes are found by trying them (the
// fit itself says when a change resolves a check), so a fix offered always does what it says.
//   The bays: each base's engine bay from its sheet (data/cars/spec/<id>.json engineBay.box, the space an engine and its
//   gearbox may fill). The NSX's is across the car: its C30A V6 sits transversely behind the seats with its gearbox at the
//   car's left end (the sheet; Honda's own cutaways); the F355's lengthwise: its F129B V8 longitudinal, the gearbox
//   behind it under the tail. A longer wheelbase lengthens the bay by as much (the stretch is between the arches, the
//   cabin kept: the bay takes it); a wider body widens it by twice the half-width added.
//   Across the car (a transverse bay): the engine's crank length and its gearbox at its end must fit across; with the
//   gearbox at the end the final drive sits half the engine's length off the centre line, and the base's half-shafts
//   take that only to 0.45 m (a V6's or a V8's; a V12's is 0.5-0.55). Past it the engine needs the Miura's arrangement
//   (Lamborghini's transverse V12, 1966): the gearbox behind the engine in its sump's casting, a bespoke transaxle:
//   'modified' (its cost, mass, reliability), the engine's crank length alone across the bay; 'blocked' when even that
//   does not fit across.
//   The arches: the room a tyre has is its base's own car's tyre (render/car/cars/<id>.kit.ts wheels, the same as its
//   design's: tests/fit.test.ts holds them together) plus 40 mm, plus the half-width added (the arches' lips go out
//   with the body: flared); its radius against the arch's (the sheet's arches, which the kit's lines use) with 15 mm
//   left for the suspension's travel. A tyre a little past either takes flared or rolled arches ('modified').
//   The mounts and the gearbox: each base's transaxle and engine mounts take its own engine's torque with a margin;
//   past it they are reinforced (an uprated gearbox: a little heavier, dearer, less durable the further past), up to
//   twice; past that no reinforcement in the kit takes it ('blocked').
//   The EB110's bay (K1): lengthwise, as the F355's, its quad-turbo V12 ahead of the rear axle with its gearbox (the kit's
//   bay and engine: render/car/cars/eb110.kit.ts), from the cabin's back to the tail's lid [~: its sheet has no bay box].
//   The body's dimensions (E1): moving the cabin forward lengthens the bay behind it by as much (a V12 fits a cab-forward
//   body), back shortens it; a wider track moves the tyres out toward the arches' lips (the room shrinks by as much as a
//   tyre that much wider), a lower body brings the arches down onto the tyres (less travel left). The ground clearance:
//   below 100 mm a body grounds on speed bumps, kerbs and ramps ('modified': a nose lift and skid plates, a stiffer
//   ride); below 70 mm it is a race car's, not one for the road ('blocked').
import { LIMITS, BASES, BODY_LIMITS, applyPatch, gradeFor, isModelBase, DESIGN_NSX, DESIGN_F355, DESIGN_EB110, DESIGN_P959, DESIGN_BNR33, DESIGN_S180, type BodyBase, type Design, type DesignPatch } from '../core/design';
import { BODY_NAME } from '../core/names';
import { enginePackage, engineFigures, tyreR } from './designparts';
import nsxSheet from '../data/cars/spec/nsx.json';
import f355Sheet from '../data/cars/spec/f355.json';
import p959Sheet from '../data/cars/spec/p959.json';
import bnr33Sheet from '../data/cars/spec/bnr33.json';

export type Verdict = 'ok' | 'modified' | 'blocked';
export interface Fix { /** what it does (Korean) */ label: string; patch: DesignPatch; /** rough cost (the car's cost index points, race/design.ts) */ cost: number }
export interface FitResult {
  part: 'bayLength' | 'bayWidth' | 'bayHeight' | 'gearboxPlace' | 'mount' | 'gearbox' | 'archF' | 'archR' | 'clearance' | 'cooling';
  /** the part checked (Korean) */ name: string; verdict: Verdict; /** why (Korean) */ reason: string; fixes: Fix[];
  /** what a 'modified' verdict's work adds: kg (at `at`), the cost index, reliability points lost, drag area (m²) */
  mass: number; at: 'engine' | 'front' | 'rear'; cost: number; reliability: number; cdA: number }

type Orient = 'mid-longitudinal' | 'mid-transverse' | 'rear-longitudinal' | 'front-longitudinal';
interface Bay { orient: Orient; length: number; width: number; height: number; /** Nm: the mounts', the gearbox's */ mount: number; gearbox: number }
const box = (s: { engineBay: { box: { x: number[]; y: number[]; z: number[] } } }) => { const b = s.engineBay.box; return { length: (b.x[1]! - b.x[0]!) / 1000, width: (b.y[1]! - b.y[0]!) / 1000, height: (b.z[1]! - b.z[0]!) / 1000 }; };
/** the bases' bays (m) and torque limits: the NSX's transaxle (its own 284 Nm) to 360, its mounts 400; the F355's
 *  (363 Nm) to 430, its mounts 450; the EB110's (611 Nm) to 680, its mounts 720 [~: margins of the kind such parts
 *  carry, no maker's figure]. The EB110's bay: from the cabin's back (2,530) to the tail's lid (4,050), 1.24 m across
 *  between the side pods, from the floor at 150 to the glass cover at 850 */
export const BAYS: Record<BodyBase, Bay> = {
  nsx: { orient: 'mid-transverse', ...box(nsxSheet), mount: 400, gearbox: 360 },
  f355: { orient: 'mid-longitudinal', ...box(f355Sheet), mount: 450, gearbox: 430 },
  eb110: { orient: 'mid-longitudinal', length: 1.52, width: 1.24, height: 0.7, mount: 720, gearbox: 680 },
  /** the 959's: the flat six behind the rear axle under the engine lid (the cabin's back at 2,960 to the tail's panel at
   *  4,100), its gearbox ahead of the axle under the rear seats' tunnel; 1.24 m between the rear wells, from the floor at
   *  200 to the lid at 820; its own 500 Nm with margins of the kind */
  p959: { orient: 'rear-longitudinal', length: 1.6, width: 1.24, height: 0.62, mount: 650, gearbox: 600 },
  /** the N33's: the straight six lengthwise under the bonnet, from the radiator's back (x 420) to the bulkhead under the
   *  screen's foot (1,450; the gearbox behind it in the tunnel, not in the bay's length), 0.98 m between the front wells,
   *  from the floor at 220 to the bonnet at 880; its own 368 Nm with the margins of the kind (the six's block was known
   *  for taking far more) [~] */
  bnr33: { orient: 'front-longitudinal', length: 1.03, width: 0.98, height: 0.66, mount: 600, gearbox: 480 },
  /** the large saloon's bay [~]: between the lamps' band and the bulkhead, between the inner wings (K4 measures it on the shell) */
  s180: { orient: 'front-longitudinal', length: 0.95, width: 1.0, height: 0.68, mount: 600, gearbox: 480 } };
/** the arches' radii (m), front and rear, from the sheets (the kit's lines take theirs from the same place); the EB110's
 *  half-ellipses by their height over the hub (render/car/cars/eb110.kit.ts arches rz) */
export const ARCHES: Record<BodyBase, [number, number]> = {
  nsx: [nsxSheet.arches.front.radius / 1000, nsxSheet.arches.rear.radius / 1000], f355: [f355Sheet.arches.front.radius / 1000, f355Sheet.arches.rear.radius / 1000], eb110: [0.362, 0.392], p959: [0.355, 0.355], bnr33: [0.368, 0.368], s180: [0.358, 0.358] };   // the 959's cage: render/car/p959/cage.ts DIM.archR
/** the base's own car's tyres (mm): the room under its arches is set by them */
export const OWN_TYRES: Record<BodyBase, [number, number]> = { nsx: DESIGN_NSX.kit.tyres, f355: DESIGN_F355.kit.tyres, eb110: DESIGN_EB110.kit.tyres, p959: DESIGN_P959.kit.tyres, bnr33: DESIGN_BNR33.kit.tyres, s180: DESIGN_S180.kit.tyres };
/** each base's own ground clearance (mm, the sheets' overall.groundClearance; the EB110's 100) */
export const CLEARANCE: Record<BodyBase, number> = { nsx: nsxSheet.overall.groundClearance, f355: f355Sheet.overall.groundClearance, eb110: 100, p959: p959Sheet.overall.groundClearance, bnr33: bnr33Sheet.overall.groundClearance, s180: 140 };
/** the clearance a road car needs (mm): below the first it grounds on bumps and ramps, below the second it is a race car's */
export const CLEAR_OK = 100, CLEAR_MIN = 70;
/** how much wider than its base's own tyre a tyre fits before the arch is flared (mm); the travel left above a tyre (m) */
export const ARCH_ROOM = 40, ARCH_TRAVEL = 0.015;
/** how far past its room a part may be and still be fitted with work (the engine's bay 10 %, a tyre 30 mm, the torque
 *  twice its limit) */
const OVER_BAY = 0.1, OVER_TYRE = 30, OVER_DIA = 0.03, OVER_TORQUE = 2;
/** a final drive at the end of a transverse engine sits this far off the centre line at most (m) */
const HALF_SHAFT = 0.45;

const mm = (m: number) => Math.round(m * 1000);
const none = { mass: 0, at: 'engine' as const, cost: 0, reliability: 0, cdA: 0 };
const worst = (a: Verdict, b: Verdict): Verdict => a === 'blocked' || b === 'blocked' ? 'blocked' : a === 'modified' || b === 'modified' ? 'modified' : 'ok';
const rank = { ok: 0, modified: 1, blocked: 2 } as const;

/** the engine's footprint in the bay (m): along the car, across it, its height; whether it needs the Miura's gearbox */
function footprint(d: Design) {
  const P = enginePackage(d), B = BAYS[d.body.base];
  if (B.orient === 'front-longitudinal') return { along: P.length, across: P.width, height: P.height, miura: false, P };   // the gearbox behind the bulkhead, in the tunnel
  if (B.orient !== 'mid-transverse') return { along: P.length + P.box, across: P.width, height: P.height, miura: false, P };
  const miura = P.length / 2 + 0.1 > HALF_SHAFT;
  return { along: P.width + (miura ? 0.25 : 0), across: P.length + (miura ? 0 : P.boxEnd), height: P.height, miura, P }; }
/** the bay as the design stretches it (m): the wheelbase's stretch and the cabin moved forward lengthen it; a bay behind
 *  the rear axle (the 959's) is lengthened by the rear overhang instead (its frame stretches the wheelbase ahead of it);
 *  a bay under the bonnet (the N33's) by the wheelbase, which its frame lays over the bonnet's back (render/car/n33/frame.ts),
 *  and by the front overhang, the radiator moving forward with the nose */
const bayOf = (d: Design) => { const B = BAYS[d.body.base]; return { length: B.length + (B.orient === 'rear-longitudinal' ? d.body.overhangR : B.orient === 'front-longitudinal' ? d.body.wheelbase + d.body.overhangF : d.body.wheelbase + d.body.cabin) / 1000, width: B.width + 2 * d.body.width / 1000, height: B.height }; };
const overVerdict = (need: number, room: number): Verdict => need <= room ? 'ok' : need <= room * (1 + OVER_BAY) ? 'modified' : 'blocked';

/** every check, without the fixes */
function checks(d: Design): Omit<FitResult, 'fixes'>[] {
  const out: Omit<FitResult, 'fixes'>[] = [], F = footprint(d), bay = bayOf(d), B = BAYS[d.body.base], across = B.orient === 'mid-transverse';
  const orientName = across ? '가로 배치' : B.orient === 'front-longitudinal' ? '앞 세로 배치' : '세로 배치', box = across || B.orient === 'front-longitudinal' ? '' : '과 변속기';
  // the bay: along the car, across, up
  { const v = overVerdict(F.along, bay.length), over = F.along - bay.length;
    out.push({ part: 'bayLength', name: '엔진룸 길이', verdict: v, ...none,
      reason: v === 'ok' ? `엔진${box} ${mm(F.along)} mm, 엔진룸 ${mm(bay.length)} mm (${orientName})` : `엔진${box}${box ? '가' : '이'} 엔진룸보다 ${mm(over)} mm 깁니다 (${mm(F.along)} / ${mm(bay.length)} mm)${v === 'modified' ? ': 격벽을 깎고 배기를 다시 짜서 넣습니다' : ''}`,
      ...(v === 'modified' ? { mass: 10, cost: 6 + 60 * over / bay.length, reliability: 4 } : {}) }); }
  { const v = overVerdict(F.across, bay.width), over = F.across - bay.width, what = across ? `엔진${F.miura ? '' : '과 끝의 변속기'}` : '엔진 폭';
    out.push({ part: 'bayWidth', name: '엔진룸 폭', verdict: v, ...none,
      reason: v === 'ok' ? `${what} ${mm(F.across)} mm, 엔진룸 ${mm(bay.width)} mm` : `${what}가 엔진룸 폭보다 ${mm(over)} mm 넓습니다 (${mm(F.across)} / ${mm(bay.width)} mm)${v === 'modified' ? ': 휠하우스 안쪽을 깎아 넣습니다' : ''}`,
      ...(v === 'modified' ? { mass: 8, cost: 6 + 60 * over / bay.width, reliability: 3 } : {}) }); }
  { const v = overVerdict(F.height, bay.height), over = F.height - bay.height;
    out.push({ part: 'bayHeight', name: '엔진룸 높이', verdict: v, ...none,
      reason: v === 'ok' ? `엔진 높이 ${mm(F.height)} mm, 엔진룸 ${mm(bay.height)} mm` : `엔진이 엔진 덮개보다 ${mm(over)} mm 높습니다${v === 'modified' ? ': 덮개에 돌출부(스쿠프)를 냅니다' : ''}`,
      ...(v === 'modified' ? { mass: 3, cost: 3, reliability: 1, cdA: 0.01 } : {}) }); }
  if (across) out.push({ part: 'gearboxPlace', name: '변속기 배치', verdict: F.miura ? 'modified' : 'ok', ...none,
    reason: F.miura ? `가로 엔진이 길어(${mm(F.P.length)} mm) 끝에 변속기를 달면 종감속기가 중심에서 너무 멉니다: 1960년대 가로 V12 미드십처럼 엔진 뒤 섬프 안에 변속기를 넣는 전용 변속기를 씁니다` : '변속기를 엔진 끝에 답니다 (옛 바탕 A와 같은 배치)',
    ...(F.miura ? { mass: 20, cost: 10, reliability: 4 } : {}) });
  // the torque
  const T = engineFigures(d).torquePeak;
  for (const [part, name, limit] of [['mount', '엔진 마운트', B.mount], ['gearbox', '변속기', B.gearbox]] as const) {
    const r = T / limit, v: Verdict = r <= 1 ? 'ok' : r <= OVER_TORQUE ? 'modified' : 'blocked';
    out.push({ part, name, verdict: v, ...none,
      reason: v === 'ok' ? `최대 토크 ${Math.round(T)} Nm, 한계 ${limit} Nm` : `최대 토크 ${Math.round(T)} Nm가 바탕의 ${name} 한계 ${limit} Nm를 ${Math.round((r - 1) * 100)} % 넘습니다${v === 'modified' ? (part === 'mount' ? ': 마운트를 보강합니다' : ': 강화 변속기(기어·케이스·클러치)를 씁니다') : `: 한계의 ${OVER_TORQUE}배를 넘는 보강은 없습니다`}`,
      ...(v === 'modified' ? part === 'mount' ? { mass: 4, cost: 2 + 4 * (r - 1), reliability: 1 + 2 * (r - 1) } : { mass: 10 + 20 * (r - 1), cost: 4 + 20 * (r - 1), reliability: 2 + 8 * (r - 1) } : {}) }); }
  // the tyres under the arches
  const own = OWN_TYRES[d.body.base], archR = ARCHES[d.body.base];
  for (const [i, part, name, at] of [[0, 'archF', '앞 휠아치', 'front'], [1, 'archR', '뒤 휠아치', 'rear']] as const) {
    const w = d.kit.tyres[i], room = own[i] + ARCH_ROOM + d.body.width - d.body.track, over = w - room, vw: Verdict = over <= 0 ? 'ok' : over <= OVER_TYRE ? 'modified' : 'blocked';
    const r = tyreR(w, d.kit.rim), short = ARCH_TRAVEL - (archR[i] + d.body.ride / 1000 - r), vd: Verdict = short <= 0 ? 'ok' : short <= OVER_DIA ? 'modified' : 'blocked', v = worst(vw, vd);
    const why: string[] = [];
    if (vw !== 'ok') why.push(`타이어 ${w} mm가 아치의 여유(${room} mm)보다 ${over} mm 넓습니다`);
    if (vd !== 'ok') why.push(`타이어 반지름 ${mm(r)} mm가 아치(${mm(archR[i] + d.body.ride / 1000)} mm${d.body.ride ? `, 지상고 ${d.body.ride > 0 ? '+' : ''}${d.body.ride} mm` : ''})에 서스펜션이 움직일 틈을 ${mm(short)} mm 덜 남깁니다`);
    out.push({ part, name, verdict: v, ...none, at,
      reason: v === 'ok' ? `타이어 ${w} mm (여유 ${room} mm), 반지름 ${mm(r)} mm (아치 ${mm(archR[i] + d.body.ride / 1000)} mm)` : why.join('; ') + (v === 'modified' ? `: ${vw !== 'ok' ? '펜더를 넓히고(오버펜더)' : ''}${vd !== 'ok' ? '아치 가장자리를 말아 올려' : ''} 넣습니다` : ''),
      ...(v === 'modified' ? { mass: (vw !== 'ok' ? 3 : 0) + (vd !== 'ok' ? 1 : 0), cost: (vw !== 'ok' ? 2 : 0) + (vd !== 'ok' ? 1.5 : 0), reliability: 0, cdA: vw !== 'ok' ? 0.004 : 0 } : {}) }); }
  // the ground clearance
  { const c = CLEARANCE[d.body.base] + d.body.ride, v: Verdict = c >= CLEAR_OK ? 'ok' : c >= CLEAR_MIN ? 'modified' : 'blocked';
    out.push({ part: 'clearance', name: '지상고', verdict: v, ...none, at: 'front',
      reason: v === 'ok' ? `지상고 ${Math.round(c)} mm` : v === 'modified' ? `지상고 ${Math.round(c)} mm: 과속방지턱·연석·경사로에 바닥이 닿을 위험이 있습니다. 코 들어올림 장치와 바닥 보호판을 달고 서스펜션을 단단히 합니다`
        : `지상고 ${Math.round(c)} mm는 도로용이 아닙니다 (${CLEAR_MIN} mm 이상)`,
      ...(v === 'modified' ? { mass: 8, cost: 3 + 0.1 * (CLEAR_OK - c), reliability: 2 } : {}) }); }
  return out; }

/** the first change of a series that brings a check to `want` (or better); null when none does */
function search(d: Design, part: FitResult['part'], want: Verdict, steps: Iterable<DesignPatch>): DesignPatch | null {
  for (const p of steps) { const c = checks(applyPatch(d, p)).find(x => x.part === part); if (c && rank[c.verdict] <= rank[want]) return p; }
  return null; }
function* range(a: number, b: number, step: number) { for (let v = a; step > 0 ? v <= b : v >= b; v += step) yield v; }

/** the fixes for a check that is not 'ok': to 'ok', and for a 'blocked' one also to 'modified' where that is cheaper */
function fixesFor(d: Design, c: Omit<FitResult, 'fixes'>): Fix[] {
  if (c.verdict === 'ok') return [];
  const out: Fix[] = [], targets: Verdict[] = c.verdict === 'blocked' ? ['ok', 'modified'] : ['ok'];
  const add = (f: Fix | null) => { if (f && !out.some(x => JSON.stringify(x.patch) === JSON.stringify(f.patch))) out.push(f); };
  const B = d.body;
  for (const want of targets) {
    const tag = want === 'ok' ? '' : ' (개조 장착)';
    if (c.part === 'bayLength') {
      const p = search(d, c.part, want, (function* () { for (const v of range(B.wheelbase + 10, LIMITS.wheelbase[1], 10)) yield { body: { wheelbase: v } }; })());
      if (p) add({ label: `휠베이스 +${p.body!.wheelbase! - B.wheelbase} mm${tag}`, patch: p, cost: 0.012 * (p.body!.wheelbase! - B.wheelbase) }); }
    if (c.part === 'bayWidth') {
      const p = search(d, c.part, want, (function* () { for (const v of range(B.width + 5, LIMITS.width[1], 5)) yield { body: { width: v } }; })());
      if (p) add({ label: `차체 폭 한쪽 +${p.body!.width! - B.width} mm${tag}`, patch: p, cost: 0.03 * (p.body!.width! - B.width) }); }
    if (c.part === 'bayHeight') {
      if (d.engine.sump === 'wet' && gradeFor('sump', 'dry') <= d.engine.grade) add(search(d, c.part, want, [{ engine: { sump: 'dry' } }]) ? { label: `드라이 섬프 (엔진을 70 mm 낮춤)${tag}`, patch: { engine: { sump: 'dry' } }, cost: 3 } : null);
      if (d.engine.intake !== 'single') add(search(d, c.part, want, [{ engine: { intake: 'single' } }]) ? { label: `단일 스로틀 흡기 (낮은 흡기)${tag}`, patch: { engine: { intake: 'single' } }, cost: 0 } : null); }
    if (c.part === 'mount' || c.part === 'gearbox') {
      if (d.engine.turbo) { const p = search(d, c.part, want, (function* () { for (const v of range(Math.round((d.engine.boost - 0.05) * 100) / 100, LIMITS.boost[0], -0.05)) yield { engine: { boost: Math.round(v * 100) / 100 } }; })());
        if (p) add({ label: `부스트 ${p.engine!.boost!.toFixed(2)} bar로 낮춤${tag}`, patch: p, cost: 0 }); }
      const p = search(d, c.part, want, (function* () { for (const v of range(d.engine.cc - 100, LIMITS.cc[0], -100)) yield { engine: { cc: v } }; })());
      if (p) add({ label: `배기량 ${p.engine!.cc!.toLocaleString()} cc로 줄임${tag}`, patch: p, cost: 0 }); }
    if (c.part === 'clearance' || ((c.part === 'archF' || c.part === 'archR') && d.body.ride < 0)) {
      const p = search(d, c.part, want, (function* () { for (const v of range(B.ride + 5, BODY_LIMITS(B.base).ride[1], 5)) yield { body: { ride: v } }; })());
      if (p) add({ label: `지상고 +${p.body!.ride! - B.ride} mm${tag}`, patch: p, cost: 0 }); }
    if ((c.part === 'archF' || c.part === 'archR') && d.body.track > 0) {
      const p = search(d, c.part, want, (function* () { for (const v of range(B.track - 10, BODY_LIMITS(B.base).track[0], -10)) yield { body: { track: v } }; })());
      if (p) add({ label: `윤거 ${p.body!.track! > 0 ? '+' : ''}${p.body!.track} mm로${tag}`, patch: p, cost: 0 }); }
    if (c.part === 'archF' || c.part === 'archR') {
      const i = c.part === 'archF' ? 0 : 1, T = d.kit.tyres, tyre = (w: number): DesignPatch => ({ kit: { tyres: (i ? [T[0], w] : [w, T[1]]) as [number, number] } });
      const n = search(d, c.part, want, (function* () { for (const w of range(T[i] - 5, LIMITS.tyre[0], -5)) yield tyre(w); })());
      if (n) add({ label: `${i ? '뒤' : '앞'} 타이어 ${n.kit!.tyres![i]} mm로${tag}`, patch: n, cost: 0 });
      const p = search(d, c.part, want, (function* () { for (const v of range(B.width + 5, LIMITS.width[1], 5)) yield { body: { width: v } }; })());
      if (p) add({ label: `차체 폭 한쪽 +${p.body!.width! - B.width} mm (아치가 함께 넓어짐)${tag}`, patch: p, cost: 0.03 * (p.body!.width! - B.width) });
      const r = search(d, c.part, want, ([16, 17, 18] as const).filter(x => x !== d.kit.rim).map(x => ({ kit: { rim: x } })));
      if (r) add({ label: `${r.kit!.rim}″ 림${tag}`, patch: r, cost: 0 }); }
    // the cabin moved forward: the bay behind it grows (a cab-forward body)
    if (c.part === 'bayLength') {
      const p = search(d, c.part, want, (function* () { for (const v of range(B.cabin + 10, BODY_LIMITS(B.base).cabin[1], 10)) yield { body: { cabin: v } }; })());
      if (p) add({ label: `캐빈 앞으로 ${p.body!.cabin! - B.cabin} mm${tag}`, patch: p, cost: 0.01 * (p.body!.cabin! - B.cabin) }); }
    // another base whose bay takes the engine: as it is, or stretched (its own dimensions brought inside its ranges)
    if (c.part === 'bayLength' || c.part === 'bayWidth' || c.part === 'gearboxPlace') {
      const bays = (x: Design) => checks(x).filter(y => y.part.startsWith('bay') || y.part === 'gearboxPlace');
      for (const other of BASES.filter(b => b !== B.base && !isModelBase(B.base))) for (const wb of range(B.wheelbase, LIMITS.wheelbase[1], 10)) { const p: DesignPatch = wb === B.wheelbase ? { body: { base: other } } : { body: { base: other, wheelbase: wb } };
        if (bays(applyPatch(d, p)).every(x => rank[x.verdict] <= rank[want])) {
          add({ label: `${BODY_NAME[other]} (${BAYS[other].orient === 'mid-transverse' ? '가로' : '세로'} 엔진룸)${wb !== B.wheelbase ? `, 휠베이스 ${wb > 0 ? '+' : ''}${wb} mm` : ''}${tag}`, patch: p, cost: 0.012 * Math.max(0, wb - B.wheelbase) }); break; } } }
  }
  return out.slice(0, 4); }

/** the design's fit, every check (the 'ok' ones too), each with its fixes */
export function fit(d: Design): FitResult[] { return checks(d).map(c => ({ ...c, fixes: fixesFor(d, c) })); }
/** the worst verdict of a design's fit */
export const fitVerdict = (r: FitResult[]): Verdict => r.reduce<Verdict>((a, x) => worst(a, x.verdict), 'ok');
/** what the 'modified' checks' work adds all told: kg (each at its place), the cost index, reliability points, drag area */
export function fitPenalty(d: Design): { mass: { m: number; at: FitResult['at'] }[]; cost: number; reliability: number; cdA: number } {
  const c = checks(d).filter(x => x.verdict === 'modified');
  return { mass: c.map(x => ({ m: x.mass, at: x.at })), cost: c.reduce((s, x) => s + x.cost, 0), reliability: c.reduce((s, x) => s + x.reliability, 0), cdA: c.reduce((s, x) => s + x.cdA, 0) }; }
