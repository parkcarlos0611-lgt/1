// The wheel's size as the builder sets it (docs/systems/127 §3): the rim's diameter (Design.kit.rim, 16-18 inches) and
// the tyres' widths (Design.kit.tyres, mm) rebuild the drawn wheel and tyre, not only the physics. The tyre's outer radius
// is the one the physics and the arch check already take (race/designparts.ts tyreR: the rim's radius plus the sidewall,
// its aspect falling as the rim grows), laid on the model's own stock wheel as a difference, so the car as built draws
// exactly as before; the rim's radius grows by half an inch's 12.7 mm an inch. The hub stays where it is.
import { tyreR } from '../../race/designparts';

export type RimInch = 16 | 17 | 18;
/** one axle's wheel as drawn: the tyre's outer radius, the rim's radius at its bead, the tyre's width (mm) */
export interface WheelDims { tyreR: number; rimR: number; width: number }
/** a model's stock wheel (its own tyre radius and rim radius as modelled, and the size they stand for) */
export interface StockWheel { tyreR: number; rimR: number; width: number; rim: RimInch }
/** the drawn wheel for a size, from the model's stock one */
export function wheelDims(stock: StockWheel, width: number, rim: RimInch = stock.rim): WheelDims {
  const dr = (tyreR(width, rim) - tyreR(stock.width, stock.rim)) * 1000;
  return { tyreR: Math.round((stock.tyreR + dr) * 10) / 10, rimR: Math.round((stock.rimR + (rim - stock.rim) * 12.7) * 10) / 10, width }; }
/** a hub (anything with tyreR, rimR and width) given a size; the sidewall is what is left between them */
export const sized = <H extends { tyreR: number; rimR: number; width: number }>(h: H, d?: Partial<WheelDims>): H => d ? { ...h, ...d } : h;
/** the sidewall's height (mm) and the tyre's aspect (sidewall over width) of a drawn wheel */
export const sidewall = (w: WheelDims) => ({ h: w.tyreR - w.rimR, aspect: (w.tyreR - w.rimR) / w.width });
