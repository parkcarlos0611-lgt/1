// The names the player reads: every body the screens name is named here (the game's own names for its cars).
import type { BodyBase } from './design';

/** the game's own make (its badge's lettering is the Latin spelling) */
export const MAKE = '포스터', MAKE_LATIN = 'Phorster';
/** the 959's name in the game (user decision 2026-11-30) */
export const CAR_599 = 'RR959';
/** the N33's make and name in the game (docs/systems/117 §5; shown name BCNR33 (the real chassis code) by user decision 2026-11-30) */
export const MAKE_N33 = 'NISSINO', CAR_N33 = 'BCNR33';
/** the stock engines as the engine workshop's library lists them (core/engines.ts STOCK_ENGINES) */
export const ENGINE_599 = `${CAR_599} 수평대향 6 2.8 트윈 터보`, ENGINE_N33 = `${CAR_N33} 직렬 6 2.6 트윈 터보`;
/** the Blender-made E46 (docs/systems/139 §2-3b, §2-3e) as the screens name it (user decision 2026-11-30) */
export const CAR_E46 = 'E46';
/** the Blender-made AE86 (the three-door hatchback, fixed lamps; docs/reference/ae86v1/index.md) by its chassis code (user decision 2026-12-01) */
export const CAR_AE86 = 'AE86';
/** the large saloon's make, name and trims in the game (docs/systems/119 §7-1; its body, 차체 C, comes with K1): the trims
 *  name the two part lines ("차르 그릴", "올림픽 앞 범퍼") */
export const MAKE_KREMLIN = 'TAITO', CAR_KREMLIN = `${MAKE_KREMLIN} 크렘린`, TRIM_TSAR = '차르', TRIM_OLYMPIC = '올림픽';
/** each body as the screens name it: the old kit bases by a letter, the model-built body by its make and number */
export const BODY_NAME: Record<BodyBase, string> = { nsx: '옛 바탕 A', f355: '옛 바탕 B', eb110: '옛 바탕 C', p959: CAR_599, bnr33: CAR_N33, s180: CAR_KREMLIN };

