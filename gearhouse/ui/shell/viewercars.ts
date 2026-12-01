// The vehicle viewer's cars and their data (docs/systems/138): the stock models the game has (as they left the works),
// then the player's own saved designs on an enabled body. Pure of the page: the list and the info panel's lines are
// made here (the viewer screen, ui/shell/viewer.ts, draws them; tests/viewer.test.ts checks them).
import type { Design } from '../../core/design';
import { DESIGN_S180 } from '../../core/design';
import { stockP959, stockN33, stockN33Pkg, stockE46, stockAE86, enabledDesign } from '../../core/bodies';
import { savedDesigns, currentDesign, type KeyStore } from '../../core/designstore';
import { CAR_KREMLIN, TRIM_OLYMPIC, TRIM_TSAR, BODY_NAME } from '../../core/names';
import { designFigures } from '../../race/design';
import { pkgSpecOf, PKG_INFO } from '../../race/pkgcars';
import { engineFigures } from '../../race/designparts';
import { tierOf, tierLabel } from '../../race/tiers';
import { withPaint } from './paint';

export type Trim = 'olympic' | 'tsar';
export interface ViewerCar { id: string; name: string; kind: 'stock' | 'saved'; /** the design for a trim (the trim ignored by a car without trims) */ design(trim?: Trim): Design; trims?: [Trim, string][]; /** a car made in Blender, drawn from its package (render/car/pkg.ts) instead of the design's own mesh */ pkg?: string;
  /** its factory paint (the garage's first swatch); its design() is in the colour chosen in the garage (ui/shell/paint.ts) */ factory?: () => string }

/** the large saloon in one of its trims (its stock paint for each, as the style check shows them) */
export function kremlin(trim: Trim = 'olympic'): Design {
  const d = structuredClone(DESIGN_S180); return { ...d, id: 'kremlinstock', name: CAR_KREMLIN, body: { ...d.body, paint: trim === 'tsar' ? '#e9e6dc' : '#b9bdc3', model: { ...d.body.model!, trim } } }; }

/** the Blender package cars the viewer shows (`?pkg=<id>[,<id>]`; the N33 and E46 packages by default, `?pkg=off` hides them) */
export const PKG_DEFAULT = ['n33', 'e46', 'ae86'];
export const pkgFlag = (search: string): string[] | null => { const v = new URLSearchParams(search).get('pkg'); return v === 'off' ? null : v ? v.split(',').filter(Boolean) : PKG_DEFAULT; };
/** the package cars: their stock designs (core/bodies.ts, the ones the drive takes: docs/systems/139 §2-3e), named there */
const PKG_CARS: Record<string, () => Design> = { n33: stockN33Pkg, e46: stockE46, ae86: stockAE86 };

/** the cars the viewer offers: the stock models first (a package car after them when `o.pkg` names one), then the saved
 *  designs (and the one on the bench) on enabled bodies. `legacy` false (ui/features.ts legacyCars): the package cars alone */
export function viewerCars(s: KeyStore | null, o: { pkg?: string | string[] | null; legacy?: boolean } = {}): ViewerCar[] {
  const p = stockP959(), n = stockN33(), legacy = o.legacy ?? true;
  const out: ViewerCar[] = !legacy ? [] : [
    { id: p.id, name: p.name, kind: 'stock', design: () => structuredClone(p) },
    { id: n.id, name: n.name, kind: 'stock', design: () => structuredClone(n) },
    { id: 'kremlinstock', name: CAR_KREMLIN, kind: 'stock', design: t => kremlin(t), trims: [['olympic', TRIM_OLYMPIC], ['tsar', TRIM_TSAR]] } ];
  const pk = o.pkg == null ? [] : typeof o.pkg === 'string' ? [o.pkg] : o.pkg;
  for (const id of [...pk].reverse()) { const c = PKG_CARS[id]; if (!c) continue;
    out.unshift({ id: `pkg-${id}`, name: c().name, kind: 'stock', design: () => withPaint(s, c()), pkg: id, factory: () => c().body.paint }); }
  if (!legacy) return out;
  const all = savedDesigns(s), cur = currentDesign(s), list = cur && !all.some(d => d.id === cur.id) ? [cur, ...all] : all;
  for (const d of list) if (enabledDesign(d) && !out.some(c => c.id === d.id)) out.push({ id: d.id, name: d.name, kind: 'saved', design: () => withPaint(s, structuredClone(d)), factory: () => d.body.paint });
  return out; }

/** what a body is (the screens' words) */
const BODY_TYPE: Record<string, string> = { p959: '2도어 쿠페 · 뒤 엔진', bnr33: '2도어 쿠페 · 앞 엔진', s180: '4도어 세단 · 앞 엔진' };
const ENGINE_AT: Record<string, string> = { p959: 'R', bnr33: 'F', s180: 'F' };
const GEARBOX: Record<Design['drive']['gearbox'], string> = { manual: '수동', f1: '반자동 (패들)', auto: '자동 (토크 컨버터)' };

/** the info panel's rows: [label, value] (a row the figures cannot give is left out); `box`: the model's outside size (mm) */
export function carInfo(d: Design, box?: { l: number; w: number; h: number }): [string, string][] {
  const K = d.pkg ? PKG_INFO[d.pkg] : undefined;   /* a package car: its own form and tyres, not its design's stand-in base's */
  const rows: [string, string][] = [['이름', d.name], ['차체', K ? d.name : BODY_NAME[d.body.base] ?? d.body.base], ['형식', K?.form ?? BODY_TYPE[d.body.base] ?? '-']];
  const E = d.engine, at = ENGINE_AT[d.body.base] ?? 'F', wheels = d.drive.awd ? 'AWD' : 'RWD', dims = box ? `${Math.round(box.l).toLocaleString()} × ${Math.round(box.w).toLocaleString()} × ${Math.round(box.h).toLocaleString()} mm` : '';
  const engine = `${E.layout} ${(E.cc / 1000).toFixed(1)} L${E.turbo ? ` · 터보 ${E.turbo}개${E.sequential ? ' (순차)' : ''}` : ' · 자연흡기'}`;
  const tail: [string, string][] = [['레드라인', `${E.redline.toLocaleString()} rpm`], ['구동', `${at === 'R' ? '뒤' : '앞'} 엔진 · ${wheels} (${at}${wheels === 'AWD' ? '4' : 'R'})`],
    ['변속기', `${GEARBOX[d.drive.gearbox]} ${d.drive.gears}단${d.drive.lsd ? ' · LSD' : ''}`]];
  const tyres: [string, string] = ['타이어', K?.tyres ?? `앞 ${d.kit.tyres[0]} · 뒤 ${d.kit.tyres[1]} mm, ${d.kit.rim}인치 휠`];
  try { const sp = pkgSpecOf(d), f = designFigures(d, d.pkg ? sp : undefined);
    rows.splice(1, 0, ['등급', tierLabel(tierOf(f))]); if (dims) rows.push(['크기 (길이×폭×높이)', dims]);
    rows.push(['축간거리', `${Math.round(sp.wheelbase * 1000).toLocaleString()} mm`], ['무게', `${Math.round(f.kerb).toLocaleString()} kg (공차, 앞 ${Math.round(f.front * 100)} %)`], ['엔진', engine],
      ['출력', `${Math.round(f.hp)} hp @ ${sp.hpRpm.toLocaleString()} rpm (${Math.round(f.hp * 1.0139)} PS)`], ['토크', `${Math.round(f.torque)} N·m @ ${sp.torqueRpm.toLocaleString()} rpm`], ...tail,
      ['최고 속도 (계산)', `${f.topKmh} km/h${f.limiter ? ` (제한 ${f.limiter})` : ''}`], ['0-100 km/h (계산)', `${f.zeroTo100} s`], tyres); }
  catch {
    // a body the race's tables do not hold yet (its suspension, say): the engine's own figures, no mass or speeds
    try { const e = engineFigures(d); rows.splice(1, 0, ['등급', tierLabel(tierOf({ hp: e.hp, topKmh: 0 }))]); if (dims) rows.push(['크기 (길이×폭×높이)', dims]);
      rows.push(['엔진', engine], ['출력', `${Math.round(e.hp)} hp @ ${e.hpRpm.toLocaleString()} rpm`], ['토크', `${Math.round(e.torquePeak)} N·m @ ${e.torqueRpm.toLocaleString()} rpm`], ...tail,
        ['최고 속도 (계산)', '아직 계산할 수 없습니다 (주행 자료 준비 중)'], tyres); }
    catch { rows.push(['엔진', engine], ...tail, tyres); } }
  return rows; }
