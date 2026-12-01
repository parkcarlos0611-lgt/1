// The driving guideline's picture (docs/systems/133 §5): the drive page opened headless, the car put down before a
// braking zone a little over the plan's speed, the drive's picture taken once the guideline is drawn.
//   node tools/ref/buildsite.mjs ui/drive.ts ui/drive.page.html <dir> index.html
//   node tools/ref/guideshot.mjs <dir> <out.png> [zone=1] [before=110] [over=6] [mode=full] [track=road]
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [dir, out, ...rest] = process.argv.slice(2), q = Object.fromEntries(rest.map(a => a.split('=')));
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] }), page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', e => console.error('page error', String(e)));
await page.addInitScript(t => { try { localStorage.setItem('gearhouse.drive.track', t); } catch {} }, q.track ?? 'road');
await page.route(/^https?:/, r => r.abort());
await page.goto('file://' + resolve(dir, 'index.html'), { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => globalThis.__guide?.G, null, { timeout: 240000 });
const info = await page.evaluate(o => { const sel = document.getElementById('guide'); sel.value = o.mode ?? 'full'; sel.dispatchEvent(new Event('change')); const b = document.getElementById('blur'); if (b && b.checked) { b.checked = false; b.dispatchEvent(new Event('change')); }   /* a still: no motion blur */
  const g = globalThis.__guide, G = g.G, z = G.zones[+(o.zone ?? 1) % G.zones.length], s = z.i0 * G.L.ds - +(o.before ?? 110), v = G.P.v[z.i0] + +(o.over ?? 6);
  g.place(s, G.L.off[Math.floor(s / G.L.ds)] ?? 0, v); return { zones: G.zones.length, s, kmh: Math.round(v * 3.6), vMin: Math.round(z.vMin * 3.6) }; }, q);
console.log(info); await page.waitForTimeout(+(q.wait ?? 2500));
await page.screenshot({ path: out, timeout: 180000 }); await browser.close();
