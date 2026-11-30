// The drive's cost per frame, counted headlessly (docs/systems/151): draw calls, framebuffer binds (passes), triangles,
// uniform and upload calls, the picture's pixels, JS time inside the frame callbacks and bytes allocated a frame.
// Software GL makes GPU timings meaningless, so this reads counts. A phone held upright (390x844, DPR 3), the drift look,
// the test driver at the wheel on Millbrook's straight; one line per camera.
//   node tools/ref/buildsite.mjs ui/drive.ts ui/drive.page.html <dir> index.html --copy=render/car/e46/pkg2:pkg/e46
//   node tools/ref/perfcount.mjs <dir> [car=e46] [shots=near,cabin] [w=390] [h=844] [dpr=3] [frames=40] [q=] [port=8733]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
const { chromium } = createRequire(process.cwd() + '/package.json')('playwright');
const [dir, ...rest] = process.argv.slice(2), q = Object.fromEntries(rest.map(a => a.split('='))), ID = q.car ?? 'e46', PORT = +(q.port ?? 8733), N = +(q.frames ?? 40);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.css': 'text/css', '.webp': 'image/webp', '.hdr': 'application/octet-stream' };
const srv = createServer((r0, r) => { const p = join(dir, decodeURIComponent(r0.url.split('?')[0])); if (!existsSync(p)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[extname(p)] ?? 'application/octet-stream'); r.end(readFileSync(p)); }).listen(PORT);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: +(q.w ?? 390), height: +(q.h ?? 844) }, hasTouch: true, isMobile: true, deviceScaleFactor: +(q.dpr ?? 3) });
page.on('pageerror', e => console.error('page error', String(e))); page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('console', m.text().slice(0, 200)); });
await page.addInitScript(() => { try { localStorage.setItem('gearhouse.drive.track', 'millbrook'); localStorage.setItem('gearhouse.drive.camera', 'near'); } catch {}
  const C = { draw: 0, tri: 0, fb: 0, uni: 0, up: 0, upB: 0, px: 0 }; globalThis.__cnt = C; const P = WebGL2RenderingContext.prototype;
  const wrap = (n, f) => { const o = P[n]; P[n] = function (...a) { f.call(this, a); return o.apply(this, a); }; };
  wrap('drawArrays', a => { C.draw++; C.tri += a[2] / 3; }); wrap('drawElements', a => { C.draw++; C.tri += a[1] / 3; });
  wrap('drawArraysInstanced', a => { C.draw++; C.tri += (a[0] === 5 ? a[2] - 2 : a[2] / 3) * a[3]; }); wrap('drawElementsInstanced', a => { C.draw++; C.tri += a[1] / 3 * a[4]; });
  wrap('bindFramebuffer', () => { C.fb++; }); wrap('viewport', a => { C.px += a[2] * a[3]; });
  for (const n of Object.getOwnPropertyNames(P)) if (/^uniform/.test(n) && n !== 'uniformBlockBinding') wrap(n, () => { C.uni++; });
  for (const n of ['bufferData', 'bufferSubData', 'texImage2D', 'texSubImage2D', 'texImage3D']) wrap(n, a => { C.up++; const d = a.find(x => ArrayBuffer.isView(x)); if (d) C.upB += d.byteLength; });
  const raf = requestAnimationFrame.bind(globalThis); let js = 0; globalThis.__js = () => js; globalThis.requestAnimationFrame = cb => raf(t => { const t0 = performance.now(); try { cb(t); } finally { js += performance.now() - t0; } }); });
await page.goto(`http://127.0.0.1:${PORT}/index.html?pkg=${ID}${q.q ? '&' + q.q : ''}`, { waitUntil: 'domcontentloaded', timeout: 300000 });
await page.waitForFunction(() => globalThis.__drive?.T && globalThis.__guide, null, { timeout: 240000 });
await page.evaluate(() => globalThis.__drive.ready);
await page.waitForFunction(() => (globalThis.__drive.car?.spec.id ?? '').startsWith('design:'), null, { timeout: 60000 }).catch(async () => console.log('car', await page.evaluate(() => globalThis.__drive.car?.spec.id)));
const s0 = await page.evaluate(() => { const l = document.getElementById('look'); l.value = 'drift'; l.dispatchEvent(new Event('change'));
  const T = globalThis.__drive.T; for (let s = 0; s < T.length; s += 10) { let ok = true; for (let d = -150; d <= 300; d += 10) if (Math.abs(T.at(s + d).k) > 1 / 3000) { ok = false; break; } if (ok) return s; } return 100; });
const cdp = await page.context().newCDPSession(page); await cdp.send('HeapProfiler.enable');
for (const view of (q.shots ?? 'near,cabin').split(',')) {
  await page.evaluate(o => { const p = document.getElementById('pilot'); p.checked = true; p.dispatchEvent(new Event('change'));
    globalThis.__guide.place(o.s, 0, 120 / 3.6); const sel = document.getElementById('camview'), use = v => { sel.value = v; sel.dispatchEvent(new Event('change')); }; use('hood'); use(o.view); }, { s: s0, view });
  await page.evaluate(() => new Promise(r => { let n = 0; const f = () => (++n < 5 ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }));
  await cdp.send('HeapProfiler.startSampling', { samplingInterval: 1024, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true });
  const r = await page.evaluate(n => new Promise(res => { const C = globalThis.__cnt, c0 = { ...C }, j0 = globalThis.__js(); let k = 0; const f = () => { if (++k < n) return requestAnimationFrame(f);
      const d = {}; for (const key in C) d[key] = (C[key] - c0[key]) / (n - 1); d.jsMs = (globalThis.__js() - j0) / (n - 1); const gl = globalThis.__drive.L?.gl; d.canvas = gl ? `${gl.drawingBufferWidth}x${gl.drawingBufferHeight}` : '-'; res(d); }; requestAnimationFrame(f); }), N);
  const prof = await cdp.send('HeapProfiler.stopSampling'); let bytes = 0; const walk = nd => { for (const s of nd.selfSize !== undefined ? [nd] : []) bytes += s.selfSize; (nd.children ?? []).forEach(walk); }; walk(prof.profile.head);
  console.log(view, JSON.stringify({ ...Object.fromEntries(Object.entries(r).map(([k, v]) => [k, typeof v === 'number' ? Math.round(v * 10) / 10 : v])), allocKB: Math.round(bytes / 1024 / (N - 1)) }));
}
await browser.close(); srv.close();
