// The interface's silhouette icons (docs/systems/145 §4-3, the "kanban" design language): one manner for every icon,
// a solid one-colour shape on a 24-unit square filled with currentColor, holes cut by the even-odd rule; no outline,
// no second colour, no gradient. One meaning, one picture. The shell and the new parts use these; the old cartoon
// icons (ui/kit/icons.ts) stay only for the screens not yet moved (the builder, the engine workshop, the driving HUD).

const ring = (cx: number, cy: number, r: number) => `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;
/** a cog: n teeth between two radii, a hole in the middle */
const cog = (n: number, r0: number, r1: number, hole: number) => { let d = '';
  for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, p = (r: number, da: number) => `${(12 + Math.sin(a + da) * r).toFixed(2)} ${(12 - Math.cos(a + da) * r).toFixed(2)}`;
    d += `${i ? 'L' : 'M'}${p(r0, -0.3)}L${p(r1, -0.17)}L${p(r1, 0.17)}L${p(r0, 0.3)}`; }
  return d + 'Z' + ring(12, 12, hole); };
/** a car's low body seen from the side, its wheels (the bonnet and boot icons lift a lid off it) */
const lowBody = 'M2 13.5L9.5 12.5H22V18H19.6A2.6 2.6 0 0 0 14.4 18H9.6A2.6 2.6 0 0 0 4.4 18H2Z' + ring(7, 18.4, 2.1) + ring(17, 18.4, 2.1);
const tray = 'M3 14H6V18.5H18V14H21V21.5H3Z';
const carFace = 'M3 16V12.5L5.5 11L7.5 6H16.5L18.5 11L21 12.5V16H19V19H16.5V16H7.5V19H5V16Z M8.8 7.6H15.2L16.6 11H7.4Z';

export const SIL = {
  // ---- moving about ----
  play: 'M7 4L20 12L7 20Z',
  back: 'M10 4L2 12L10 20V15H22V9H10Z',
  left: 'M15.5 3L6.5 12L15.5 21L18.5 18L12.5 12L18.5 6Z',
  right: 'M8.5 3L17.5 12L8.5 21L5.5 18L11.5 12L5.5 6Z',
  close: 'M5.6 3.5L12 9.9L18.4 3.5L20.5 5.6L14.1 12L20.5 18.4L18.4 20.5L12 14.1L5.6 20.5L3.5 18.4L9.9 12L3.5 5.6Z',
  ok: ring(12, 12, 9.2) + ring(12, 12, 5.6),
  pause: 'M6 4H10V20H6Z M14 4H18V20H14Z',
  retry: 'M12 4.2A7.8 7.8 0 1 0 19.8 12H16.8A4.8 4.8 0 1 1 12 7.2V10L16.5 5.7L12 1.4Z',
  home: 'M12 2.5L22.5 11H19.5V21.5H14.5V15H9.5V21.5H4.5V11H1.5Z',
  plus: 'M10.5 3H13.5V10.5H21V13.5H13.5V21H10.5V13.5H3V10.5H10.5Z',
  expand: 'M3 3H10V6H6V10H3Z M14 3H21V10H18V6H14Z M3 14H6V18H10V21H3Z M18 14H21V21H14V18H18Z',
  /** the rear-view mirror (the race's look back): its glass in a frame on a stem from the roof, a glint across it */
  mirror: 'M8 1.5H16V3.5H13.2V6H10.8V3.5H8Z M4 6H20A2.5 2.5 0 0 1 22.5 8.5V15A2.5 2.5 0 0 1 20 17.5H4A2.5 2.5 0 0 1 1.5 15V8.5A2.5 2.5 0 0 1 4 6Z M4.2 8.4H19.8V15.1H4.2Z M7.4 14.1L11 9.4H13L9.4 14.1Z',
  // ---- places ----
  garage: 'M2 10L12 3L22 10V21H2Z M5 12H19V13.6H5Z M5 15.2H19V16.8H5Z M5 18.4H19V20H5Z',
  car: 'M1.5 15.5C1.5 13.5 2.6 12.4 4.8 12L8.2 11.3C10 8.4 12 7.2 15 7.2C18 7.2 19.8 8.6 21.2 11.2C22.6 11.8 23 12.8 23 14.4V16.5H20.6A2.6 2.6 0 0 0 15.4 16.5H8.6A2.6 2.6 0 0 0 3.4 16.5H1.5Z'
    + 'M10.4 11.2C11.6 9.5 13 8.8 14.8 8.8C16.6 8.8 17.8 9.6 18.8 11.2Z' + ring(6, 17, 2.1) + ring(18, 17, 2.1),
  eye: 'M1 12C4.5 5.8 19.5 5.8 23 12C19.5 18.2 4.5 18.2 1 12Z' + ring(12, 12, 4.2) + ring(12, 12, 1.8),
  track: 'M7 5H17A7 7 0 0 1 17 19H7A7 7 0 0 1 7 5Z M7 8.2H17A3.8 3.8 0 0 1 17 15.8H7A3.8 3.8 0 0 1 7 8.2Z M11 15.8H13V19H11Z',
  trophy: 'M6 2H18V4H22C22 8.5 20 11 16.8 11.6A6 6 0 0 1 13.2 14.6V17H17V21H7V17H10.8V14.6A6 6 0 0 1 7.2 11.6C4 11 2 8.5 2 4H6Z M4.2 6C4.6 8 5.4 9.2 6.4 9.6C6.2 8.5 6 7.2 6 6Z M19.8 6H18C18 7.2 17.8 8.5 17.6 9.6C18.6 9.2 19.4 8 19.8 6Z',
  flag: 'M4 2H6V22H4Z M7 3H20V13H7Z M9.6 3H12.2V5.5H9.6Z M14.8 3H17.4V5.5H14.8Z M7 5.5H9.6V8H7Z M12.2 5.5H14.8V8H12.2Z M17.4 5.5H20V8H17.4Z M9.6 8H12.2V10.5H9.6Z M14.8 8H17.4V10.5H14.8Z M7 10.5H9.6V13H7Z M12.2 10.5H14.8V13H12.2Z M17.4 10.5H20V13H17.4Z',
  // ---- the car's parts ----
  engine: 'M3 9H6V7H10V5H16V7H19L21 10H23V17H21L19 20H8L6 17H3Z M9 11H17V12.6H9Z M9 14H17V15.6H9Z',
  turbo: 'M10 5A8 8 0 1 0 18 13V9.5H22V5Z' + ring(10, 13, 3),
  gearbox: 'M4 3H7V10.5H10.5V3H13.5V10.5H17V3H20V13.5H13.5V21H10.5V13.5H7V21H4Z',
  wheel: ring(12, 12, 10.5) + ring(12, 12, 6.6) + ring(12, 12, 4.8) + ring(12, 12, 1.6),
  suspension: 'M5 2H19V4.5H5Z M5 19.5H19V22H5Z M6 5.6L18 7.8V9.8L6 7.6Z M6 10L18 12.2V14.2L6 12Z M6 14.4L18 16.6V18.6L6 16.4Z',
  steering: ring(12, 12, 10) + ring(12, 12, 7.4) + 'M4.7 11H9.6A2.6 2.6 0 0 1 14.4 11H19.3V13.4H14.6L13.4 19.3H10.6L9.4 13.4H4.7Z',
  seat: 'M6 2.5H11V13H18.5A2 2 0 0 1 20.5 15V19H8.5L5 14.5Z M7.5 4.5H9.5V7H7.5Z M7 20.5H19V22.5H7Z',
  spray: 'M7 9.5H16V22H7Z M9.5 5.5H13.5V8.5H9.5Z M17 3.5h2v2h-2Z M20 6h2v2h-2Z M17.5 8h2v2h-2Z M20.5 1.5h1.8v1.8h-1.8Z',
  wrench: 'M15 2.2A5.6 5.6 0 0 0 9.6 9.6L2.8 16.4A2.1 2.1 0 0 0 2.8 19.4L4.6 21.2A2.1 2.1 0 0 0 7.6 21.2L14.4 14.4A5.6 5.6 0 0 0 21.8 9L18.4 12.4L15.2 11.6L14.4 8.4L17.8 5A5.6 5.6 0 0 0 15 2.2Z',
  door: 'M3 10L8 3H21V21H3Z M6.6 10L9.4 5.6H18.6V10Z M15 12.5H18.6V13.9H15Z',
  bonnet: lowBody + 'M3 10.5L9.5 4L11 5.5L5.2 11.2Z',
  boot: lowBody + 'M21 10.5L14.5 4L13 5.5L18.8 11.2Z',
  lamp: 'M3 6C8 6 10 8.5 10 12C10 15.5 8 18 3 18Z M12 6H21V8H12Z M12 11H21V13H12Z M12 16H21V18H12Z',
  bare: ring(6, 16, 3.2) + ring(6, 16, 1.3) + ring(18, 16, 3.2) + ring(18, 16, 1.3) + 'M9.4 15H14.6V17H9.4Z M3 9H21V11.5H3Z',
  swap: 'M4 7H16V4L21 8.5L16 13V10H4Z M20 17H8V20L3 15.5L8 11V14H20Z',
  // ---- figures ----
  power: 'M13 1L4 14H11L9.5 23L20 9H13Z',
  weight: 'M8 7A4 4 0 1 1 16 7H19L22 22H2L5 7Z' + ring(12, 7, 1.8),
  speed: 'M12 4A10 10 0 0 0 2 14C2 15.8 2.5 17.5 3.3 19H20.7C21.5 17.5 22 15.8 22 14A10 10 0 0 0 12 4Z M11 16L17.5 8.5L18.6 9.4L13.2 17.4A1.6 1.6 0 1 1 11 16Z',
  time: ring(12, 13.5, 8.5) + ring(12, 13.5, 6.4) + 'M11.1 9H12.9V14.4H11.1Z M10 2H14V4H10Z M11.2 4H12.8V4.95H11.2Z',
  sum: 'M5 3H19V7H16.5V5.5H9.4L14.2 12L9.4 18.5H16.5V17H19V21H5V19.6L10.6 12L5 4.4Z',
  coin: ring(12, 12, 10) + 'M7 7H9.4L12 11L14.6 7H17L13.4 12.2H16V14H13.2V15.4H16V17.2H13.2V19.5H10.8V17.2H8V15.4H10.8V14H8V12.2H10.6Z',
  // ---- the settings ----
  settings: cog(8, 7.5, 10.5, 3.4),
  info: ring(12, 12, 10) + 'M11 10H13V18H11Z M11 6H13V8.2H11Z',
  monitor: 'M2 3H22V17H14V19.5H17V21.5H7V19.5H10V17H2Z M4.2 5.2H19.8V14.8H4.2Z',
  speaker: 'M3 9H7L13 4V20L7 15H3Z M15.5 8.2A5 5 0 0 1 15.5 15.8L14.2 14.4A3 3 0 0 0 14.2 9.6Z M18 5.2A9 9 0 0 1 18 18.8L16.6 17.4A7 7 0 0 0 16.6 6.6Z',
  note: 'M9 3L21 1V16.5A3.2 3.2 0 1 1 18.8 13.5V5.6L11.2 6.9V18.5A3.2 3.2 0 1 1 9 15.5Z',
  hand: 'M8 11V4.5A1.6 1.6 0 0 1 11.2 4.5V10H11.8V2.6A1.6 1.6 0 0 1 15 2.6V10H15.6V4A1.6 1.6 0 0 1 18.8 4V10.6H19.2V7.4A1.6 1.6 0 0 1 22.4 7.4V15C22.4 19.6 19.4 22.6 15 22.6H13.2C10.8 22.6 9.2 21.6 7.8 19.8L3 13.4A1.7 1.7 0 0 1 5.6 11.2L8 13.8Z',
  camera: 'M2 7H7L9 4H15L17 7H22V20H2Z' + ring(12, 13, 4.6) + ring(12, 13, 2.6),
  disk: 'M3 3H18L21 6V21H3Z M6 3H16V8.5H6Z M13 4.2H15V7.4H13Z' + ring(12, 15, 3),
  export: tray + 'M12 2L18 8.5H14V15H10V8.5H6Z',
  import: tray + 'M10 2H14V8.5H18L12 15L6 8.5H10Z',
  trash: 'M4 4.5H9V3H15V4.5H20V7H4Z M5.5 8.5H18.5L17.2 22H6.8Z M9 11H10.6V19H9Z M13.4 11H15V19H13.4Z',
  cloud: 'M6.5 19A4.5 4.5 0 0 1 5.6 10.1A6.5 6.5 0 0 1 18 8.6A5.2 5.2 0 0 1 18 19Z',
  wind: 'M2 7H15A2.5 2.5 0 1 0 12.5 4.5H10.3A4.7 4.7 0 1 1 15 9.2H2Z M2 11H20A3 3 0 1 1 17 14H19.2A0.8 0.8 0 1 0 20 13.2H2Z M2 15H11A3 3 0 1 1 8 18H10.2A0.8 0.8 0 1 0 11 17.2H2Z',
  pen: 'M16 2L22 8L9 21L2 22L3 15Z M4.6 16.4L4 20L7.6 19.4Z',
  sun: ring(12, 12, 5) + 'M11 0.5H13V4H11Z M11 20H13V23.5H11Z M0.5 11H4V13H0.5Z M20 11H23.5V13H20Z M3.2 4.6L4.6 3.2L7.1 5.7L5.7 7.1Z M16.9 18.3L18.3 16.9L20.8 19.4L19.4 20.8Z M3.2 19.4L5.7 16.9L7.1 18.3L4.6 20.8Z M16.9 5.7L19.4 3.2L20.8 4.6L18.3 7.1Z',
  dusk: 'M2 17H22V19H2Z M6 15.5A6 6 0 0 1 18 15.5Z M11 4H13V7.5H11Z M3.8 8.2L5.2 6.8L7.7 9.3L6.3 10.7Z M16.3 9.3L18.8 6.8L20.2 8.2L17.7 10.7Z',
  moon: 'M14 2.5A9.5 9.5 0 1 0 21.5 16A7.5 7.5 0 0 1 14 2.5Z',
  vibrate: 'M8 3H16V21H8Z M9.8 5H14.2V17H9.8Z M3 8H5V16H3Z M19 8H21V16H19Z',
  lock: 'M7 10V7A5 5 0 0 1 17 7V10H19V22H5V10Z M9.4 10H14.6V7A2.6 2.6 0 0 0 9.4 7Z M11 14H13V18H11Z',
  sparkle: 'M12 1C13 8 16 11 23 12C16 13 13 16 12 23C11 16 8 13 1 12C8 11 11 8 12 1Z',
  shield: 'M12 1.5L21 5V11C21 16.5 17 20.5 12 22.5C7 20.5 3 16.5 3 11V5Z M12 5V19.4C15.4 17.6 17.8 14.8 17.8 11V7.2Z',
  contrast: ring(12, 12, 10) + ring(12, 12, 8) + 'M12 4A8 8 0 0 0 12 20Z',
  fov: 'M2 12L21 3.5V7L7.5 12L21 17V20.5Z',
  pad: 'M2 6H22V18H2Z' + ring(6.5, 12, 3) + 'M14.5 9H16.5V16H14.5Z M18 8H20V16H18Z',
  keys: 'M1.5 6H22.5V18H1.5Z M4 8.5H6.5V11H4Z M8 8.5H10.5V11H8Z M12 8.5H14.5V11H12Z M16 8.5H18.5V11H16Z M6 13H18V15.5H6Z',
  // ---- the set views ----
  front: carFace + 'M4.6 13H7.6V14.6H4.6Z M16.4 13H19.4V14.6H16.4Z',
  rear: carFace + 'M4.6 12.8H8.4V14.8H4.6Z M15.6 12.8H19.4V14.8H15.6Z M10.2 13.4H13.8V15H10.2Z',
  top: 'M8 2.5H16A2 2 0 0 1 18 4.5V19.5A2 2 0 0 1 16 21.5H8A2 2 0 0 1 6 19.5V4.5A2 2 0 0 1 8 2.5Z M8 7.5H16L15 10H9Z M9 16H15L16 18H8Z',
} as const;
export type SilName = keyof typeof SIL;
export const SIL_NAMES = Object.keys(SIL) as SilName[];

/** an icon's SVG (a class for its size; the name, when given, as its accessible label, else hidden from readers) */
export function sil(name: SilName, o: { cls?: string; label?: string } = {}): string {
  const a = o.label ? ` role="img" aria-label="${o.label.replace(/"/g, '&quot;')}"` : ' aria-hidden="true"';
  return `<svg class="kb-ic${o.cls ? ` ${o.cls}` : ''}" viewBox="0 0 24 24" fill="currentColor" fill-rule="evenodd"${a}><path d="${SIL[name]}"/></svg>`; }
/** the icon as an element */
export function silEl(name: SilName, o: { cls?: string; label?: string } = {}): SVGSVGElement {
  const t = document.createElement('template'); t.innerHTML = sil(name, o); return t.content.firstElementChild as SVGSVGElement; }
