// A Blender package car's physics (docs/systems/139 §2-3e): the design's (race/design.ts designSpec) with the package's
// geometry over it: the wheelbase, the track and the tyre's radius read off its wheels, and the suspension's hardpoints
// the picture's own (render/car/pkg.ts pkgSuspension: the same corners the drawn rig moves). A car with published figures
// (PKG_FIGURES) takes them over the design's estimate of its engine, gearbox and mass.
//   ae86 the AE86 Levin GT-Apex three-door (1985-87), the maker's published data [v]: 4A-GE 1,587 cc twin-cam four, 130 PS
//        (gross) at 6,600 rpm, 149 Nm at 5,200, red line 7,600; five-speed manual 3.587 2.022 1.384 1.000 0.861, final 4.30;
//        about 940 kg; 185/60 R14. [~]: the centre of gravity's height (0.50 m), the drag area (Cd 0.35 on about 1.9 m²),
//        the turning masses; its limited-slip differential the design's own (a plain LSD).
//   e46  the E46 M3 (2000-2006), from the maker's published data and the period's road tests [v]: S54 3,246 cc straight six,
//        343 hp at 7,900 rpm, 365 Nm at 4,900, red line 8,000; six-speed manual 4.23 2.53 1.67 1.23 1.00 0.83, final 3.62;
//        about 1,570 kg (DIN), 50:50; 225/45 R18 and 255/40 R18; top speed limited to 250 km/h. [~]: the centre of gravity's
//        height (0.48 m), the drag area (Cd 0.32 on about 2.1 m²), the turning masses; its variable differential (the
//        "M variable" diff, a pump-driven viscous coupling: it locks by the rear wheels' speed difference) as the physics'
//        viscous rear differential at 35 Nm per rad/s.
import type { Design } from '../core/design';
import type { RaceSpec } from './cars';
import { designSpec, topSpeed } from './design';
import { autoBoxOf } from './autobox';
import { pkgSuspension, type PkgData, type PkgSuspBuilt } from '../render/car/pkg';

/** the published figures a package car drives on in place of its design's estimate (each field over designSpec's) */
export const PKG_FIGURES: Record<string, Partial<RaceSpec> & { lsd?: 'visc' | 'torsen'; visc?: number }> = {
  e46: { mass: 1570 + 75, frontShare: 0.5, cgH: 0.48, hp: 343, hpRpm: 7900, torquePeak: 365, torqueRpm: 4900, idle: 850, redline: 8000,
    gears: [4.23, 2.53, 1.67, 1.23, 1.0, 0.83], final: 3.62, eff: 0.88, cdA: 0.67, shiftT: 0.27, launchRpm: 4500, limiter: 250,
    inertia: { engine: 0.14, wheel: 1.55 }, lsd: 'visc', visc: 35 },
  ae86: { mass: 940 + 75, frontShare: 0.53, cgH: 0.50, hp: 128, hpRpm: 6600, torquePeak: 149, torqueRpm: 5200, idle: 900, redline: 7600,
    gears: [3.587, 2.022, 1.384, 1.0, 0.861], final: 4.3, eff: 0.9, cdA: 0.66, shiftT: 0.3, launchRpm: 4500,
    inertia: { engine: 0.09, wheel: 1.1 } } };

const built = new WeakMap<PkgData, PkgSuspBuilt | null>();
/** the package's suspension as built for its picture (once a package) */
export function pkgSusp(P: PkgData): PkgSuspBuilt | null { if (!built.has(P)) built.set(P, pkgSuspension(P.pkg, P.files)); return built.get(P)!; }

/** a package car's spec: its design's, on the package's wheels and hardpoints, with its published figures */
export function pkgCarSpec(d: Design, P: PkgData): RaceSpec {
  const s = designSpec(d), S = pkgSusp(P), F = PKG_FIGURES[P.id];
  if (S) { const { f, r } = S.wheels;
    s.wheelbase = (r.x - f.x) / 1000; s.track = (f.y + r.y) / 1000; s.tyreR = (f.r + r.r) / 2000;
    // the physics' tables from the very corners the drawn rig moves (race/kin.ts takes `corners` over its own layout)
    s.kin = { spec: S.spec, wheels: S.wheels, ride: 0, setup: d.susp, base: d.body.base, corners: S.corners }; }
  if (F) { const { lsd, visc, ...fig } = F; Object.assign(s, structuredClone(fig));
    const X = s.tech ??= {}; if (lsd === 'visc') { delete X.rearLsd; X.rearVisc = visc ?? 35; }
    if (X.gearbox === 'auto') X.auto = autoBoxOf(s); }
  s.topKmh = Math.min(Math.round(topSpeed(s) * 3.6), s.limiter ?? Infinity);
  return s; }
