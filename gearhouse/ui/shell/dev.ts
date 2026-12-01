// The developers' mode (docs/systems/145 §5): `?dev=1` in the address, or the version stamp on the about screen tapped
// seven times (kept in this browser). It shows what players do not need: the settings' developers' tab (every detailed
// field, as a plain form), the drive's old drawer, the showcase's model figures and its suspension motion.
import type { KeyStore } from './settings';
import { FEATURES } from '../features';

export const DEV_KEY = 'gearhouse.dev.v1';
/** on by the address (?dev=1, ?dev=0 off for this visit) or by the kept switch */
export function isDev(st: KeyStore | null, search = typeof location === 'undefined' ? '' : location.search): boolean {
  const q = new URLSearchParams(search).get('dev'); if (q === '1') return true; if (q === '0') return false; try { return st?.getItem(DEV_KEY) === '1'; } catch { return false; } }
export function setDev(st: KeyStore | null, on: boolean): void { try { if (on) st?.setItem(DEV_KEY, '1'); else st?.removeItem(DEV_KEY); } catch { /* not kept */ } }
/** taps counted toward the switch: true on the seventh within a few seconds of each other */
export function tapCounter(n = 7, gapMs = 1500): (now?: number) => boolean { let count = 0, last = -Infinity;
  return (now = performance.now()) => { count = now - last < gapMs ? count + 1 : 1; last = now; if (count >= n) { count = 0; return true; } return false; }; }
/** the old cars on the lists (ui/features.ts legacyCars): by the switch, or in the developers' mode */
export const legacyOn = (st: KeyStore | null, search?: string): boolean => FEATURES.legacyCars || isDev(st, search);
/** the garage's making tools, the engine workshop and the builder with its paint (ui/features.ts workshop): by the switch, or in the developers' mode */
export const workshopOn = (st: KeyStore | null, search?: string): boolean => FEATURES.workshop || isDev(st, search);
/** the garage's tiles at the bottom left: the paint (its swatches over the row), the engine workshop and the builder (a saved design's) only with the making
 *  tools on (ui/features.ts workshop); the showcase always */
export const garageTools = (workshop: boolean, saved: boolean): ('paint' | 'engine' | 'builder' | 'showcase')[] => ['paint', ...(workshop ? ['engine' as const] : []), ...(workshop && saved ? ['builder' as const] : []), 'showcase'];
