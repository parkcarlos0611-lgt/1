// A one-make race's field (docs/systems/113 V0): the opponents all 959s, each made from the 959's own design (core
// design DESIGN_P959) with its swaps (bumpers, head lamps, wheels), its colour from a 1980s palette, its plate and its
// driver's skill drawn from a seeded random, so that a race's field is the same for the same seed. Pure: the meshes are
// the drive's (render/car/fieldmesh.ts caches them by swaps and paints each car).
import { BUMPERS959, LAMPS959, WHEELS959, type Design } from '../core/design';
import { stockP959, stockN33Pkg, stockE46 } from '../core/bodies';
import { plateText } from '../render/car/p959/parts';
import { SKILL, type Skill } from './race';

/** the 1980s colours a 959 was sold in (and a few more of the time) */
export const PAINTS_1980S: readonly { name: string; hex: string }[] = [
  { name: '크림 화이트', hex: '#eeece4' }, { name: '실버', hex: '#b8bcc2' }, { name: '벽돌 레드', hex: '#b3201d' }, { name: '블랙', hex: '#141416' },
  { name: '시그널 레드', hex: '#d0161b' }, { name: '바다 블루', hex: '#1e3f7a' }, { name: '숲 그린', hex: '#2f4f3a' }, { name: '슬레이트 그레이', hex: '#5e6468' }, { name: '라이트 옐로', hex: '#e7c94a' }];
/** an opponent: its design (its id its own), and its driver's dare and pace */
export interface FieldCar { design: Design; dare: number; pace: number; paint: string }
/** the ids the field's cars race under (race/design.ts designSpec: 'design:' + the design's id) */
export const FIELD_PREFIX = 'p959field';

/** `n` opponents for a 959 one-make race, drawn from `seed`: each its swaps, colour, plate and skill within the race's
 *  skill (its dare and pace spread over that skill's range, a little past its ends, so the field strings out) */
export function oneMakeField(n: number, seed: number, skill: Skill = 'normal'): FieldCar[] {
  let s = (seed >>> 0) % 2147483647 || 1; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }, of = <T>(a: readonly T[]): T => a[Math.floor(rnd() * a.length)]!;
  const base = stockP959(), K = SKILL[skill], out: FieldCar[] = [], used = new Map<string, number>();
  for (let k = 0; k < n; k++) { const paint = of(PAINTS_1980S), bumper = of(BUMPERS959), lamp = of(LAMPS959), wheel = of(WHEELS959), p = plateText(Math.floor(rnd() * 4294967295));
    const seen = (used.get(paint.name) ?? 0) + 1; used.set(paint.name, seen);
    const t = rnd(), spread = (r: [number, number]) => r[0] - (r[1] - r[0]) * 0.25 + t * (r[1] - r[0]) * 1.5;   // one draw for both: a bold driver presses on too
    const d: Design = { ...structuredClone(base), id: `${FIELD_PREFIX}${k + 1}`, name: `RR959 ${paint.name}${seen > 1 ? ` ${seen}` : ''}`,
      body: { ...structuredClone(base.body), paint: paint.hex, model: { bumperF: bumper, bumperR: bumper, lamp, wheel, plate: `${p.top} ${p.big}` } } };
    out.push({ design: d, paint: paint.hex, dare: Math.min(0.75, spread(K.dare)), pace: Math.min(1, spread(K.pace)) }); }
  return out; }

// ---- the package cars' field (docs/systems/145 U4, 2026-11-30: the old cars off the lists, ui/features.ts legacyCars) ----
/** the 1990s colours a package car of the field wears (its own stock paint among them) */
export const PAINTS_PKG: readonly { name: string; hex: string }[] = [
  { name: '화이트', hex: '#eeece4' }, { name: '실버', hex: '#b8bcc2' }, { name: '건메탈', hex: '#4a4f55' }, { name: '블랙', hex: '#141416' },
  { name: '레드', hex: '#c0161b' }, { name: '블루', hex: '#2a4f8f' }, { name: '그린', hex: '#2f5a3e' }, { name: '옐로', hex: '#e7c94a' }];
/** the ids the package field's cars race under */
export const PKG_FIELD_PREFIX = 'pkgfield';
/** the package cars a field is drawn from (their packages' ids: render/car/pkg.ts) */
export const PKG_FIELD_CARS: readonly (() => Design)[] = [stockN33Pkg, stockE46];
/** `n` opponents of package cars drawn from `seed`: the cars taken in turn from `cars` (by default both, so the field
 *  mixes them), each its colour and its driver's skill within the race's skill as the one-make's; its design is the
 *  package car's stock one (its physics: race/pkgcars.ts pkgCarSpec once its package is fetched) */
export function pkgField(n: number, seed: number, skill: Skill = 'normal', cars: readonly (() => Design)[] = PKG_FIELD_CARS): FieldCar[] {
  let s = (seed >>> 0) % 2147483647 || 1; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }, of = <T>(a: readonly T[]): T => a[Math.floor(rnd() * a.length)]!;
  const K = SKILL[skill], out: FieldCar[] = [], used = new Map<string, number>(), first = Math.floor(rnd() * Math.max(1, cars.length));
  for (let k = 0; k < n && cars.length; k++) { const base = cars[(first + k) % cars.length]!(), paint = of(PAINTS_PKG), key = `${base.name} ${paint.name}`;
    const seen = (used.get(key) ?? 0) + 1; used.set(key, seen);
    const t = rnd(), spread = (r: [number, number]) => r[0] - (r[1] - r[0]) * 0.25 + t * (r[1] - r[0]) * 1.5;
    const d: Design = { ...structuredClone(base), id: `${PKG_FIELD_PREFIX}${k + 1}`, name: `${key}${seen > 1 ? ` ${seen}` : ''}`, body: { ...structuredClone(base.body), paint: paint.hex } };
    out.push({ design: d, paint: paint.hex, dare: Math.min(0.75, spread(K.dare)), pace: Math.min(1, spread(K.pace)) }); }
  return out; }
