// The car look's A/B trial (docs/systems/143 §8, the user's "option 1"): the same WebGL engine, a cleaner drift-game
// look on the E46 only, switchable so the two can be compared. 'frl' is the default since the user approved it (2026-11-30, docs/decisions.md); 'base' the old look, kept for
// comparison; 'frl': the body in two flat tones per lighting with a hard-edged reflection band on the shoulder
// and a soft darkening toward the sill, its panel lines one lighter crisp ink line and no seam pass on the trial car, multisampled edges, a higher floor for the dynamic resolution, no motion blur, lighter speed effects.
// Chosen by the setting (graphics.carStyle) or the address (?style=frl / ?style=base), read when a car is loaded.
export type CarStyle = 'base' | 'frl';
export const CAR_STYLES: readonly CarStyle[] = ['base', 'frl'];

/** the style from a setting, the address's ?style= first */
export function resolveCarStyle(setting: unknown, search = typeof location === 'undefined' ? '' : location.search): CarStyle {
  const q = new URLSearchParams(search).get('style'); if (q === 'frl' || q === 'base') return q;
  return setting === 'base' ? 'base' : 'frl'; }

/** the style in force: from the address at first (any page, the tools' too), then the game's setting (setCarStyle) */
export const carStyle: { mode: CarStyle } = { mode: resolveCarStyle(undefined) };

/** set the style in force; returns it */
export function setCarStyle(setting: unknown, search?: string): CarStyle { carStyle.mode = resolveCarStyle(setting, search); return carStyle.mode; }

/** the cars the trial is made for (their packages carry a picture for it): the E46 and the BCNR33 (v4, docs/systems/147) */
export const TRIAL_CARS: ReadonlySet<string> = new Set(['e46', 'n33', 'ae86']);

/** whether a package car takes the trial look now */
export const trialFor = (car: string | undefined): boolean => carStyle.mode === 'frl' && !!car && TRIAL_CARS.has(car);

/** the trial's picture-wide numbers: multisampling (samples, capped by the GPU), the dynamic resolution's floor, the
 *  speed effects' share, the drawn body and panel lines' share on the trial car (one crisp ink line, no groove tone; 0: none) */
export const FRL = { msaa: 4, dynMin: 0.8, speedFx: 0.5, panelLines: 0.85 } as const;   /* panelLines 0.55 -> 0.85: the lid seams now the only drawn lines, FRL's 1 px seam is dark (docs/systems/143 §8-4) */

/** the multisample count the picture uses: none in the base style; in the trial FRL.msaa capped by the GPU's maximum */
export function msaaSamples(maxSamples: number): number { return carStyle.mode === 'frl' ? Math.max(0, Math.min(FRL.msaa, Math.floor(maxSamples) || 0)) : 0; }

/** the dynamic resolution's lowest scale: the base style's own, or the trial's higher floor */
export function dynResMin(base: number): number { return carStyle.mode === 'frl' ? Math.max(base, FRL.dynMin) : base; }

/** the line sources' debug view (?linedbg=1, docs/systems/147 선 규칙): the hull red (its frame and rubber share orange,
 *  the cabin's yellow), the drawn lines blue (folds green), the outline pass's outline cyan and its inner breaks magenta,
 *  the package seam pass violet */
export const lineDebug = { on: typeof location !== 'undefined' && new URLSearchParams(location.search).get('linedbg') === '1' };
