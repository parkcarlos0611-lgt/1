// Mock-up only (docs/systems/145 §4): solid one-colour silhouettes on a 24-unit square, filled with currentColor,
// holes by the even-odd rule. No outline, no second colour. <i data-i="name"></i> becomes the icon.
const ring = (cx, cy, r) => `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;
const cog = (n, r0, r1, hole) => { let d = ''; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, p = (r, da) => `${(12 + Math.sin(a + da) * r).toFixed(2)} ${(12 - Math.cos(a + da) * r).toFixed(2)}`;
  d += `${i ? 'L' : 'M'}${p(r0, -0.3)}L${p(r1, -0.17)}L${p(r1, 0.17)}L${p(r0, 0.3)}`; } return d + 'Z' + ring(12, 12, hole); };
const ICONS = {
  play: 'M7 4L20 12L7 20Z',
  garage: 'M2 10L12 3L22 10V21H2Z' + 'M5 12H19V13.6H5Z M5 15.2H19V16.8H5Z M5 18.4H19V20H5Z',
  car: 'M1.5 15.5C1.5 13.5 2.6 12.4 4.8 12L8.2 11.3C10 8.4 12 7.2 15 7.2C18 7.2 19.8 8.6 21.2 11.2C22.6 11.8 23 12.8 23 14.4V16.5H20.6A2.6 2.6 0 0 0 15.4 16.5H8.6A2.6 2.6 0 0 0 3.4 16.5H1.5Z'
     + 'M10.4 11.2C11.6 9.5 13 8.8 14.8 8.8C16.6 8.8 17.8 9.6 18.8 11.2Z' + ring(6, 17, 2.1) + ring(18, 17, 2.1),
  settings: cog(8, 7.5, 10.5, 3.4),
  engine: 'M3 9H6V7H10V5H16V7H19L21 10H23V17H21L19 20H8L6 17H3Z M9 11H17V12.6H9Z M9 14H17V15.6H9Z',
  wrench: 'M15 2.2A5.6 5.6 0 0 0 9.6 9.6L2.8 16.4A2.1 2.1 0 0 0 2.8 19.4L4.6 21.2A2.1 2.1 0 0 0 7.6 21.2L14.4 14.4A5.6 5.6 0 0 0 21.8 9L18.4 12.4L15.2 11.6L14.4 8.4L17.8 5A5.6 5.6 0 0 0 15 2.2Z',
  spray: 'M7 9.5H16V22H7Z M9.5 5.5H13.5V8.5H9.5Z M17 3.5h2v2h-2Z M20 6h2v2h-2Z M17.5 8h2v2h-2Z M20.5 1.5h1.8v1.8h-1.8Z',
  wheel: ring(12, 12, 10.5) + ring(12, 12, 6.6) + ring(12, 12, 4.8) + ring(12, 12, 1.6),
  eye: 'M1 12C4.5 5.8 19.5 5.8 23 12C19.5 18.2 4.5 18.2 1 12Z' + ring(12, 12, 4.2) + ring(12, 12, 1.8),
  left: 'M15.5 3L6.5 12L15.5 21L18.5 18L12.5 12L18.5 6Z',
  right: 'M8.5 3L17.5 12L8.5 21L5.5 18L11.5 12L5.5 6Z',
  back: 'M10 4L2 12L10 20V15H22V9H10Z',
  pause: 'M6 4H10V20H6Z M14 4H18V20H14Z',
  coin: ring(12, 12, 10) + 'M7 7H9.4L12 11L14.6 7H17L13.4 12.2H16V14H13.2V15.4H16V17.2H13.2V19.5H10.8V17.2H8V15.4H10.8V14H8V12.2H10.6Z',
  power: 'M13 1L4 14H11L9.5 23L20 9H13Z',
  weight: 'M8 7A4 4 0 1 1 16 7H19L22 22H2L5 7Z' + ring(12, 7, 1.8),
  speed: 'M12 4A10 10 0 0 0 2 14C2 15.8 2.5 17.5 3.3 19H20.7C21.5 17.5 22 15.8 22 14A10 10 0 0 0 12 4Z M11 16L17.5 8.5L18.6 9.4L13.2 17.4A1.6 1.6 0 1 1 11 16Z',
  lap: 'M12 3A9 9 0 1 0 21 12H18A6 6 0 1 1 12 6V9.5L17 4.5L12 -0.5Z',
  trophy: 'M6 2H18V4H22C22 8.5 20 11 16.8 11.6A6 6 0 0 1 13.2 14.6V17H17V21H7V17H10.8V14.6A6 6 0 0 1 7.2 11.6C4 11 2 8.5 2 4H6Z M4.2 6C4.6 8 5.4 9.2 6.4 9.6C6.2 8.5 6 7.2 6 6Z M19.8 6H18C18 7.2 17.8 8.5 17.6 9.6C18.6 9.2 19.4 8 19.8 6Z',
  info: ring(12, 12, 10) + 'M11 10H13V18H11Z M11 6H13V8.2H11Z',
  monitor: 'M2 3H22V17H14V19.5H17V21.5H7V19.5H10V17H2Z M4.2 5.2H19.8V14.8H4.2Z',
  speaker: 'M3 9H7L13 4V20L7 15H3Z M15.5 8.2A5 5 0 0 1 15.5 15.8L14.2 14.4A3 3 0 0 0 14.2 9.6Z M18 5.2A9 9 0 0 1 18 18.8L16.6 17.4A7 7 0 0 0 16.6 6.6Z',
  hand: 'M8 11V4.5A1.6 1.6 0 0 1 11.2 4.5V10H11.8V2.6A1.6 1.6 0 0 1 15 2.6V10H15.6V4A1.6 1.6 0 0 1 18.8 4V10.6H19.2V7.4A1.6 1.6 0 0 1 22.4 7.4V15C22.4 19.6 19.4 22.6 15 22.6H13.2C10.8 22.6 9.2 21.6 7.8 19.8L3 13.4A1.7 1.7 0 0 1 5.6 11.2L8 13.8Z',
  camera: 'M2 7H7L9 4H15L17 7H22V20H2Z' + ring(12, 13, 4.6) + ring(12, 13, 2.6),
  disk: 'M3 3H18L21 6V21H3Z M6 3H16V8.5H6Z M13 4.2H15V7.4H13Z' + ring(12, 15, 3),
  cloud: 'M6.5 19A4.5 4.5 0 0 1 5.6 10.1A6.5 6.5 0 0 1 18 8.6A5.2 5.2 0 0 1 18 19Z',
  wind: 'M2 7H15A2.5 2.5 0 1 0 12.5 4.5H10.3A4.7 4.7 0 1 1 15 9.2H2Z M2 11H20A3 3 0 1 1 17 14H19.2A0.8 0.8 0 1 0 20 13.2H2Z M2 15H11A3 3 0 1 1 8 18H10.2A0.8 0.8 0 1 0 11 17.2H2Z',
  note: 'M9 3L21 1V16.5A3.2 3.2 0 1 1 18.8 13.5V5.6L11.2 6.9V18.5A3.2 3.2 0 1 1 9 15.5Z',
  pen: 'M16 2L22 8L9 21L2 22L3 15Z M4.6 16.4L4 20L7.6 19.4Z',
  sun: ring(12, 12, 5) + 'M11 0.5H13V4H11Z M11 20H13V23.5H11Z M0.5 11H4V13H0.5Z M20 11H23.5V13H20Z M3.2 4.6L4.6 3.2L7.1 5.7L5.7 7.1Z M16.9 18.3L18.3 16.9L20.8 19.4L19.4 20.8Z M3.2 19.4L5.7 16.9L7.1 18.3L4.6 20.8Z M16.9 5.7L19.4 3.2L20.8 4.6L18.3 7.1Z',
};
for (const el of document.querySelectorAll('i[data-i]')) { const d = ICONS[el.dataset.i]; if (!d) continue;
  el.outerHTML = `<svg class="ic ${el.className}" viewBox="0 0 24 24" fill-rule="evenodd" style="${el.getAttribute('style') ?? ''}"><path d="${d}"/></svg>`; }
