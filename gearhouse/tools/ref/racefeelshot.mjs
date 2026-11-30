// The race feel's pictures (docs/systems/142 bundle A): the drive page opened headless at a phone's size (on its side,
// touch), the drift look on Millbrook's straight, three shots: the near chase standing, the near chase at 170 km/h (speed
// lines, the shutter-based motion blur), a trackside camera's shot. Saved as separate PNGs for a contact sheet.
//   node tools/ref/buildsite.mjs ui/drive.ts ui/drive.page.html <dir> index.html
//   node tools/ref/racefeelshot.mjs <dir> <outPrefix> [kmh=170] [track=millbrook] [car=f355] [shots=near0,near170,cine,cabin170]
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [dir, out, ...rest] = process.argv.slice(2), q = Object.fromEntries(rest.map(a => a.split('=')));
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('page error', String(e)));
await page.addInitScript(t => { try { localStorage.setItem('gearhouse.drive.track', t); localStorage.setItem('gearhouse.drive.camera', 'near'); } catch {} }, q.track ?? 'millbrook');
await page.route(/^https?:/, r => r.abort());
await page.goto('file://' + resolve(dir, 'index.html'), { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => globalThis.__drive?.T && globalThis.__guide, null, { timeout: 240000 });
await page.evaluate(() => globalThis.__drive.ready);
// the drift look; a straight of 400 m and more: where the car is put down
const s0 = await page.evaluate(c => { const l = document.getElementById('look'); l.value = 'drift'; l.dispatchEvent(new Event('change')); const p = document.getElementById('car'); if ([...p.options].some(o => o.value === c)) { p.value = c; p.dispatchEvent(new Event('change')); }
  const T = globalThis.__drive.T; for (let s = 0; s < T.length; s += 10) { let ok = true; for (let d = -150; d <= 300; d += 10) if (Math.abs(T.at(s + d).k) > 1 / 3000) { ok = false; break; } if (ok) return s; } return 100; }, q.car ?? 'f355');
const shot = async (name, view, kmh, frames) => {
  await page.evaluate(o => { const D = globalThis.__drive, p = document.getElementById('pilot'); p.checked = o.kmh > 0; p.dispatchEvent(new Event('change'));
    globalThis.__guide.place(o.s, 0, o.kmh / 3.6); const sel = document.getElementById('camview'), use = v => { sel.value = v; sel.dispatchEvent(new Event('change')); }; use('hood'); use(o.view); }, { s: s0, kmh, view });
  for (let k = 0; k < frames; k++) await page.evaluate(() => new Promise(r => requestAnimationFrame(() => r(0))));
  const st = await page.evaluate(() => ({ kmh: Math.round(globalThis.__drive.car.speed * 3.6), cam: document.getElementById('camview').value, cine: globalThis.__drive.trackCam }));
  console.log(name, st); await page.screenshot({ path: `${out}_${name}.png`, timeout: 180000 }); };
const want = (q.shots ?? 'near0,near170,cine').split(','), V = +(q.kmh ?? 170);
if (want.includes('near0')) await shot('near0', 'near', 0, 3);
if (want.includes('near170')) await shot('near170', 'near', V, 4);
if (want.includes('cine')) await shot('cine', 'cine', V, 4);
if (want.includes('cabin170')) await shot('cabin170', 'cabin', V, 4);   // the driver's seat: no speed lines (docs/systems/142 section 7)
await browser.close();
