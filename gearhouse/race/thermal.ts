// The wheels' heat (docs/systems/152): each brake as one lump of iron and each tyre as two (its tread's surface and its
// carcass), heated by the work done at them and cooled by the air, stepped with the car. Pure: the state is plain typed
// arrays the car owns (four entries, FL FR RL RR), the step allocates nothing.
//
// Brakes: the friction ring's heat capacity C (J/K, the part of the disc a stop heats: about half its iron, plus the
// pads' share), fed by the brake's power (torque x wheel speed, nine tenths into the disc); cooled by convection, its
// coefficient rising with the speed (h A = a0 + a1 v^0.8, W/K) and, at the glowing temperatures, by radiation
// (eps sigma A_r (T^4 - Ta^4)). A disc of a 1,400 kg car stopped from 200 km/h warms by about 250 K; it glows dull red
// past about 500 C, orange past 750 C. A drum is heavier and enclosed: more capacity, far less cooling.
// Tyres: the slip's work at the contact patch (|Fx| |wR - vx| + |Fy| |vy|, half of it into the tread) heats the surface;
// the carcass's flexing (a share of the rolling resistance's work) heats the core; the surface passes heat to the core
// and to the air (more with the speed) and a little to the road; the core to the rim. The grip follows a window about
// the tyre's working temperature (a mild loss cold, a larger one overheated).
import type { RaceSpec } from './cars';

/** the air (and the road) around the car (C) */
export const AMBIENT = 20;
const SIGMA = 5.67e-8, K0 = 273.15;

/** one brake's figures: heat capacity (J/K), convection's still and moving parts (W/K, W/K per (m/s)^0.8), radiating area x emissivity (m^2), fade start (C) and its width (K) */
export interface BrakeHeat { C: number; a0: number; a1: number; rad: number; fade0: number; fadeW: number }
/** one tyre's figures: the tread surface's and the carcass's capacities (J/K), surface-core conduction, surface to air
 *  (still, and per (m/s)^0.8), surface to the road (loaded), core to the rim (W/K); the slip work's share into the tread;
 *  the rolling work's coefficient; the working window (C) */
export interface TyreHeatK { Cs: number; Cc: number; kSC: number; h0: number; h1: number; kRoad: number; kRim: number; slipShare: number; hyst: number; opt: number; coldW: number; hotW: number }

/** the brakes' figures for a car: front and rear (a heavier car, bigger discs) */
export function brakeHeatOf(c: Pick<RaceSpec, 'mass' | 'brakes'>): [BrakeHeat, BrakeHeat] {
  const disc = c.brakes === 'disc', mF = (disc ? 3 : 4.5) + c.mass * (disc ? 0.004 : 0.005);   // the front disc's (drum's) iron, kg
  const one = (m: number): BrakeHeat => disc
    ? { C: 0.55 * m * 480 + 300, a0: 2 + 0.6 * m, a1: 0.42 * m, rad: 0.012 * m, fade0: 550, fadeW: 400 }
    : { C: 0.7 * m * 480 + 300, a0: 1 + 0.3 * m, a1: 0.12 * m, rad: 0.004 * m, fade0: 250, fadeW: 200 };   // a drum: shut in behind its back plate
  return [one(mF), one(mF * 0.8)]; }   // the rear smaller, and braking less

/** the tyres' figures for a car: the tread's size from the tyre's radius and width, the window by its kind */
export function tyreHeatOf(c: Pick<RaceSpec, 'tyreR' | 'tyreKind'> & { tyreW?: number; tech?: { tyreWF?: number; tyreWR?: number } }): [TyreHeatK, TyreHeatK] {
  const opt = c.tyreKind === 'radial' ? 85 : c.tyreKind === 'racing50' ? 80 : c.tyreKind === 'racing30' ? 70 : 60;
  const one = (w: number): TyreHeatK => { const s = (c.tyreR / 0.31) ** 2 * (w / 225);
    return { Cs: 500 * s, Cc: 11000 * s, kSC: 70 * s, h0: 4 * s, h1: 2.4 * s, kRoad: 12 * s, kRim: 6 * s, slipShare: 0.5, hyst: 0.01, opt, coldW: 75, hotW: 60 }; };
  const w = c.tyreW ?? 0.205;   // m
  return [one((c.tech?.tyreWF ?? w) * 1000), one((c.tech?.tyreWR ?? c.tech?.tyreWF ?? w) * 1000)]; }

/** one brake's step: its temperature `T` (C) after `dt` s with `P` W of braking at it (ambient Ta) */
export function brakeStep(T: number, P: number, v: number, k: BrakeHeat, dt: number, Ta = AMBIENT): number {
  const tk = T + K0, ta = Ta + K0, conv = (k.a0 + k.a1 * Math.pow(Math.max(0, v), 0.8)) * (T - Ta), rad = 0.8 * SIGMA * k.rad * (tk * tk * tk * tk - ta * ta * ta * ta);
  const next = T + (0.9 * P - conv - rad) / k.C * dt; return next < Ta && P <= 0 && T >= Ta ? Ta : next; }
/** how much of its torque a brake at T (C) still gives (1 cold; its pads and its iron fading past fade0) */
export const brakeFade = (T: number, k: BrakeHeat): number => 1 / (1 + Math.max(0, T - k.fade0) / k.fadeW);

/** four tyres' temperatures (C): the tread's surface and the carcass; FL FR RL RR */
export interface TyreTemps { surf: Float32Array; core: Float32Array }
export const tyreTemps = (t0 = AMBIENT): TyreTemps => ({ surf: new Float32Array(4).fill(t0), core: new Float32Array(4).fill(t0) });
/** tyre i's step: `slipP` the slip's work at the patch (W), `load` (N), `v` the car's speed (m/s) */
export function tyreStep(s: TyreTemps, i: number, slipP: number, load: number, v: number, k: TyreHeatK, dt: number, Ta = AMBIENT): void {
  const Ts = s.surf[i]!, Tc = s.core[i]!, va = Math.abs(v), on = load > 0 ? 1 : 0;
  const qSC = k.kSC * (Ts - Tc), qAir = (k.h0 + k.h1 * Math.pow(va, 0.8)) * (Ts - Ta), qRoad = on * k.kRoad * (Ts - Ta - 8);   // the road a little warmer than the air in the sun
  const qIn = k.slipShare * slipP, qHy = k.hyst * Math.max(0, load) * va;
  s.surf[i] = Ts + (qIn - qSC - qAir - qRoad) / k.Cs * dt; s.core[i] = Tc + (qHy + qSC - k.kRim * (Tc - Ta)) / k.Cc * dt; }
/** the tyre's working temperature (C): mostly its surface, the carcass behind it */
export const tyreWork = (s: TyreTemps, i: number): number => 0.65 * s.surf[i]! + 0.35 * s.core[i]!;
/** the grip's share at a working temperature T (1 in the window; down to 0.94 cold, 0.88 overheated) */
export function tyreGrip(T: number, k: Pick<TyreHeatK, 'opt' | 'coldW' | 'hotW'>): number {
  const d = T - k.opt; if (Math.abs(d) < 8) return 1;
  if (d < 0) { const x = Math.min(1, ((-d - 8) / k.coldW) ** 2); return 1 - 0.06 * x; }
  const x = Math.min(1, ((d - 8) / k.hotW) ** 2); return 1 - 0.12 * x; }
/** a thermal state's colour band for the screens: -1 cold, 0 in the window, 1 hot, 2 overheated */
export function tyreBand(T: number, k: Pick<TyreHeatK, 'opt'>): -1 | 0 | 1 | 2 { const d = T - k.opt; return d < -25 ? -1 : d <= 20 ? 0 : d <= 45 ? 1 : 2; }
