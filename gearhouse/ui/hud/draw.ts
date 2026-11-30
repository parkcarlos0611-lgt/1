// The driving HUD's drawings (docs/systems/145 §4-5 (5), U4), made by rule as SVG text: no pictures are loaded. The
// kanban manner: each control one flat silhouette in currentColor (the page sets washi, the paper colour), holes cut
// even-odd, no outlines, no gradients, no second tone; the wheel's top mark the one vermilion. The page lays a soft dark
// shadow under them (ui/drive.page.html) so they read on a bright road. The tachometer is a segmented arc: thirty
// cells, the last five (past the red line) vermilion. The parts that move carry a class (`pl` a pedal's plate, `knob`
// the lever's knob, `hb` the handbrake's bar, `sg` the arc's cells) that ui/hud/hud.ts moves or lights.
import { KB } from '../kit/kanban';
import { SIL } from '../kit/sil';
import type { HudWheel } from './logic';

const svg = (vb: string, body: string, cls = 'hsvg') => `<svg class="${cls}" viewBox="${vb}" fill="currentColor" fill-rule="evenodd" aria-hidden="true">${body}</svg>`;
/** a rounded rectangle's path (for even-odd holes inside a plate) */
const rr = (x: number, y: number, w: number, h: number, r: number) => `M${x + r} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h - r}Q${x + w} ${y + h} ${x + w - r} ${y + h}H${x + r}Q${x} ${y + h} ${x} ${y + h - r}V${y + r}Q${x} ${y} ${x + r} ${y}Z`;

// ---- the pedals: a plate with slots across it (the brake wide, the throttle tall and narrow) ----
/** a pedal (its plate `pl` sinks as it is pressed: pedalPose) */
export function pedalSVG(kind: 'gas' | 'brake'): string {
  const gas = kind === 'gas', W = gas ? 60 : 82, H = 112, n = gas ? 6 : 4, top = gas ? 12 : 22, gap = (H - top * 2) / n;
  let holes = ''; for (let i = 0; i < n; i++) holes += rr(10, top + i * gap + gap * 0.3, W - 20, gap * 0.36, 2);
  return svg(`0 0 ${W} ${H}`, `<path class="pl" d="${rr(0, 0, W, H, 4)}${holes}"/>`); }
/** a pedal posed for its amount (logic.ts pedalPress): the plate sunk and foreshortened as it tips away */
export function pedalPose(s: SVGSVGElement, p: { y: number; k: number; bar: number }): void {
  const pl = s.querySelector<SVGGraphicsElement>('.pl'); if (!pl) return;
  pl.setAttribute('transform', `translate(0 ${(p.y * 8).toFixed(1)}) scale(1 ${p.k.toFixed(3)})`); }

// ---- the wheel: a ring, the spokes, the hub; the top mark vermilion ----
/** the steering wheel (the drift car's three spokes in a T, the stock one's bar and two lower spokes) */
export function wheelSVG(style: HudWheel): string {
  const ring = `M50 4A46 46 0 1 1 49.99 4Z M50 15A35 35 0 1 0 50.01 15Z`, hub = `M50 38A12 12 0 1 1 49.99 38Z`;
  const spokes = style === 'drift' ? `<path d="M15 47H85V57H15Z"/><path d="M45 55H55V86H45Z"/>` : `<path d="M15 45H85V55H15Z"/><path d="M42 56L50 52L35 84L26 79Z"/><path d="M58 56L50 52L65 84L74 79Z"/>`;
  return svg('0 0 100 100', `<path d="${ring}"/>${spokes}<path d="${hub}"/><path d="M45 4H55V15H45Z" fill="${KB.shu}"/>`); }

// ---- the gear lever: a knob on its stick (the knob `knob` follows the finger) ----
export function leverSVG(): string {
  return svg('0 0 48 106', `<path d="M20 40H28V104H20Z"/><g class="knob"><path d="${rr(6, 4, 36, 40, 12)}"/></g>`); }
/** a paddle behind the wheel (left: down, right: up) */
export function paddleSVG(side: 'L' | 'R'): string { const m = side === 'L';
  return svg('0 0 60 84', `<path d="${m ? 'M8 6H44L56 22V78H8Z' : 'M52 6H16L4 22V78H52Z'}"/>`); }
/** the handbrake: a bar raised from its foot, the release button at its end (the bar `hb` drops when pulled) */
export function handbrakeSVG(): string {
  return svg('0 0 50 106', `<g class="hb"><path d="${rr(14, 2, 22, 78, 11)}${rr(19, 8, 12, 12, 6)}"/></g><path d="${rr(4, 86, 42, 18, 4)}"/>`); }
/** the start button: the power silhouette on a round plate cut out of it */
export function startSVG(): string {
  return svg('0 0 24 24', `<path d="M12 0.5A11.5 11.5 0 1 1 11.99 0.5Z"/><path d="${SIL.power}" transform="translate(4.2 4.2) scale(0.65)" fill="${KB.sumi}"/>`); }

// ---- the tachometer: a segmented arc ----
/** the arc's cells, the cells past the red line, and its sweep (degrees clockwise from twelve) */
export const TACH = { cells: 30, red: 5, a0: -125, a1: 125 } as const;
/** the segmented tachometer: TACH.cells cells round an open arc (its gap at the bottom), the last TACH.red vermilion; each
 *  cell `sg` with its index (data-i), lit by the HUD */
export function tachSVG(): string { const { cells, red, a0, a1 } = TACH, cx = 60, cy = 60, r0 = 44, r1 = 58, step = (a1 - a0) / cells, gap = step * 0.24;
  let out = ''; const pt = (a: number, r: number) => { const t = (a - 90) * Math.PI / 180; return `${(cx + r * Math.cos(t)).toFixed(2)} ${(cy + r * Math.sin(t)).toFixed(2)}`; };
  for (let i = 0; i < cells; i++) { const b0 = a0 + i * step + gap / 2, b1 = b0 + step - gap, hot = i >= cells - red;
    out += `<path class="sg${hot ? ' hot' : ''}" data-i="${i}" d="M${pt(b0, r0)}L${pt(b0, r1)}L${pt(b1, r1)}L${pt(b1, r0)}Z"${hot ? ` fill="${KB.shu}"` : ''}/>`; }
  return svg('0 0 120 112', out); }
/** how many cells are lit for the revs: the red line at the start of the vermilion cells, past it the red ones */
export function tachCells(rpm: number, redline: number): number { const { cells, red } = TACH, top = redline * cells / (cells - red);
  return Math.max(0, Math.min(cells, Math.round((Number.isFinite(rpm) ? rpm : 0) / top * cells))); }
