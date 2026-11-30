// A Blender package car driven (docs/systems/139 §2-3e): the drive page served locally (the package is fetched, so http),
// ?pkg=<id>, a phone on its side, the drift look, the test driver at the wheel on Millbrook's straight; the near chase at
// a speed and the driver's seat. Build first with the packages beside the page:
//   node tools/ref/buildsite.mjs ui/drive.ts ui/drive.page.html <dir> index.html --copy=render/car/n33/pkg2:pkg/n33 --copy=render/car/e46/pkg2:pkg/e46
//   node tools/ref/pkgdriveshot.mjs <dir> <outPrefix> [car=e46] [kmh=120] [shots=near,cabin] [port=8732] [hide=htach,hgear,hspd] [wheels=90,360]   Q=style=frl: more of the address
//   wheels: more cockpit pictures with the steering wheel held at these angles (deg, left +)
//   hide: screen elements (by id) hidden for the pictures, e.g. the rev gauge drawn over the cockpit's cluster
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
const { chromium } = createRequire(process.cwd() + '/package.json')('playwright');
const [dir, out, ...rest] = process.argv.slice(2), q = Object.fromEntries(rest.map(a => a.split('='))), ID = q.car ?? 'e46', V = +(q.kmh ?? 120), PORT = +(q.port ?? 8732);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.css': 'text/css', '.webp': 'image/webp', '.hdr': 'application/octet-stream' };
const srv = createServer((r0, r) => { const p = join(dir, decodeURIComponent(r0.url.split('?')[0])); if (!existsSync(p)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[extname(p)] ?? 'application/octet-stream'); r.end(readFileSync(p)); }).listen(PORT);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: q.portrait ? { width: 390, height: 844 } : { width: 844, height: 390 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 });   // portrait=1: a phone held upright (the cockpit's wheel in full)
page.on('pageerror', e => console.error('page error', String(e)));
await page.addInitScript(() => { try { localStorage.setItem('gearhouse.drive.track', 'millbrook'); localStorage.setItem('gearhouse.drive.camera', 'near'); } catch {} });
await page.goto(`http://127.0.0.1:${PORT}/index.html?pkg=${ID}${process.env.Q ? '&' + process.env.Q : ''}`, { waitUntil: 'domcontentloaded', timeout: 300000 });
await page.waitForFunction(() => globalThis.__drive?.T && globalThis.__guide, null, { timeout: 240000 });
await page.evaluate(() => globalThis.__drive.ready);
// the package's own car in place (its mesh has the rig's wheels named by corner)
await page.waitForFunction(() => (globalThis.__drive.car?.spec.id ?? '').startsWith('design:') && globalThis.__drive.car.spec.kin?.corners, null, { timeout: 240000 });
const s0 = await page.evaluate(() => { const l = document.getElementById('look'); l.value = 'drift'; l.dispatchEvent(new Event('change'));
  const T = globalThis.__drive.T; for (let s = 0; s < T.length; s += 10) { let ok = true; for (let d = -150; d <= 300; d += 10) if (Math.abs(T.at(s + d).k) > 1 / 3000) { ok = false; break; } if (ok) return s; } return 100; });
if (q.hide) await page.addStyleTag({ content: q.hide.split(',').map(id => `#${id}`).join(',') + '{visibility:hidden!important}' });
const shot = async (name, view) => {
  await page.evaluate(o => { const p = document.getElementById('pilot'); p.checked = true; p.dispatchEvent(new Event('change'));
    globalThis.__guide.place(o.s, 0, o.kmh / 3.6); const sel = document.getElementById('camview'), use = v => { sel.value = v; sel.dispatchEvent(new Event('change')); }; use('hood'); use(o.view); }, { s: s0, kmh: V, view });
  // frames a second over a few seconds (software GL here: a floor, not the phone's figure)
  const fps = await page.evaluate(() => new Promise(r => { let n = 0; const t0 = performance.now(), f = () => { n++; if (performance.now() - t0 < 4000) requestAnimationFrame(f); else r(n / ((performance.now() - t0) / 1000)); }; requestAnimationFrame(f); }));
  const st = await page.evaluate(() => ({ kmh: Math.round(globalThis.__drive.car.speed * 3.6), cam: document.getElementById('camview').value, car: globalThis.__drive.car.spec.name, wb: globalThis.__drive.car.spec.wheelbase }));
  console.log(name, st, 'fps', fps.toFixed(1)); await page.screenshot({ path: `${out}_${name}.png`, timeout: 180000 }); };
for (const s of (q.shots ?? 'near,cabin').split(',')) await shot(s, s);
for (const w of (q.wheels ? q.wheels.split(',') : [])) { await page.evaluate(a => { globalThis.__drive.wheelHold = a; }, +w); await shot('wheel' + w, 'cabin'); }
await browser.close(); srv.close();
