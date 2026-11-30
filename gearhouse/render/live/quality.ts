// The live picture's quality tier (docs/systems/151): 'high' is the look as made (a computer, a tablet with a mouse);
// 'low' is a phone's (a coarse pointer): a smaller shadow map, the shutter's motion blur off, the picture's resolution
// following the frame time (ui/dynres.ts). The edge smoothing (FXAA) stays on both. Chosen once at start ('auto'), or
// by the setting, or by the address (?q=low / ?q=high).
export type QualityTier = 'high' | 'low';
export type QualitySetting = 'auto' | QualityTier;
export const QUALITY_SETTINGS: readonly QualitySetting[] = ['auto', 'high', 'low'];

/** the tier in force (read by the renderer when it is made, and by the drive each frame) */
export const quality: { tier: QualityTier } = { tier: 'high' };

/** the tier 'auto' picks for a device: a coarse pointer (a phone, a tablet by touch) or a small screen is 'low' */
export function autoTier(env: { coarse: boolean; minSide: number }): QualityTier { return env.coarse || env.minSide < 500 ? 'low' : 'high'; }

/** the device as autoTier reads it (a browser; elsewhere a computer) */
export function deviceEnv(): { coarse: boolean; minSide: number } {
  const coarse = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
  const minSide = typeof screen !== 'undefined' && screen.width ? Math.min(screen.width, screen.height) : 1080; return { coarse, minSide }; }

/** the tier from a setting, the address's ?q= first */
export function resolveTier(setting: QualitySetting, search = typeof location === 'undefined' ? '' : location.search, env = deviceEnv()): QualityTier {
  const q = new URLSearchParams(search).get('q'); if (q === 'low' || q === 'high') return q;
  return setting === 'auto' ? autoTier(env) : setting; }

/** set the tier in force; returns it */
export function setQuality(setting: QualitySetting, search?: string): QualityTier { quality.tier = resolveTier(setting, search); return quality.tier; }

/** the shadow map's size for a tier: the high tier as before (4096 where the GPU allows and the pointer is fine, else
 *  2048), the low 1024 (a phone's screen is ~0.3 MP; the 2048 map was 4.2 MP of depth a frame) */
export function shadowSize(tier: QualityTier, maxTex: number, coarse: boolean): number { return tier === 'low' ? 1024 : maxTex >= 8192 && !coarse ? 4096 : 2048; }
