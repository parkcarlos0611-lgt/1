// The logo slots (docs/systems/127 §7): the places on every car where a maker's logo goes, reserved in the data model
// and empty until the player gives the art: the nose's emblem, the tail's, each wheel's centre cap, the steering wheel's
// boss. A design holds only which picture each slot shows (Design.body.logos: an art's id, as the player's own uploaded
// picture or a library entry is named); where a slot is on the car is the body's own (render/car/bodies.ts logoSlots),
// so it follows the frame's stretching. Nothing is drawn for an empty slot.

/** the slots every car has */
export type LogoSlotId = 'front' | 'rear' | 'wheel' | 'steering';
export const LOGO_SLOT_IDS: readonly LogoSlotId[] = ['front', 'rear', 'wheel', 'steering'];
/** the slots' names on the screen */
export const LOGO_SLOT_NAME: Record<LogoSlotId, string> = { front: '앞 엠블럼', rear: '뒤 엠블럼', wheel: '휠 센터 캡', steering: '핸들 가운데' };
/** what a design says: each slot's art (absent: empty) */
export type LogoArt = Partial<Record<LogoSlotId, string>>;
/** a slot on a car (mm, the mesh's axes): its middle, the way it faces, its largest width and height; a slot on every
 *  wheel is listed once a wheel (`n` 0..3: FL FR RL RR) */
export interface LogoSlot { id: LogoSlotId; at: [number, number, number]; n: [number, number, number]; w: number; h: number; wheel?: number }
/** a design's logos as kept: only the known slots, each a short id of letters, digits, dashes, dots, slashes or colons */
export function fitLogos(v: unknown): LogoArt | undefined { if (!v || typeof v !== 'object') return undefined; const o = v as Record<string, unknown>, out: LogoArt = {};
  for (const k of LOGO_SLOT_IDS) { const s = o[k]; if (typeof s === 'string' && /^[\w.:/-]{1,120}$/.test(s)) out[k] = s; }
  return Object.keys(out).length ? out : undefined; }
