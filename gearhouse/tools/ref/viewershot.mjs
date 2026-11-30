// The vehicle viewer's picture of a Blender package car (docs/systems/139 §2-3a): the game page served locally (fetch needs
// http), ?pkg=n33, phone width, 3/4 view, doors open. Build first with buildsite.mjs --copy=render/car/n33/pkg2:pkg/n33.
//   node tools/ref/viewershot.mjs <site dir> <out.png|-> [shots.json]        PKG_ID=e46: another package (default n33); NO_DOOR=1: doors shut in the first picture; WIDE=1: a desktop window; LAND=1: a phone held sideways
// shots.json: more pictures after the first, each { out, view, dx?, dy?, wheel?, panel?, pose? } (a preset, then a drag in px and wheel notches in; panel toggles one; bare: the body off (차체 끄기); pose holds the wheels: { travel: [m x4], steerL, steerR, spin })
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
const req = createRequire(process.cwd() + '/package.json'), { chromium } = req('playwright');
const [dir, out, shotsFile] = process.argv.slice(2), ID = process.env.PKG_ID ?? 'n33', T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.css': 'text/css' };
const srv = createServer((q, r) => { const p = join(dir, decodeURIComponent(q.url.split('?')[0])); if (!existsSync(p)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[extname(p)] ?? 'application/octet-stream'); r.end(readFileSync(p)); }).listen(8731);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ ...(process.env.WIDE ? { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 } : process.env.LAND ? { viewport: { width: 844, height: 390 }, deviceScaleFactor: 2 } : { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 }) });
page.on('pageerror', e => console.error('page error', String(e))); page.on('console', m => { if (m.type() !== 'log' && !/GL Driver/.test(m.text())) console.log('console', m.text()); });
await page.goto('http://127.0.0.1:8731/game.html?pkg=' + ID, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => globalThis.__shell?.router, null, { timeout: 240000 });
await page.waitForTimeout(20000); await page.evaluate(() => { const r = globalThis.__shell.router, f = r.onChange; r.onChange = x => { console.warn('screen ' + x.id); f?.(x); }; r.go('viewer'); });
// the router names the screen before it has entered: wait for the showcase's own controls (ui/shell/viewer.ts) to be built
await page.waitForFunction(() => globalThis.__shell.router.current?.id === 'viewer' && document.querySelector('[data-screen="viewer"] .gh-vleft [data-v="front"]'), null, { timeout: 60000 });
await page.evaluate(id => { const v = globalThis.__shell.viewer; v.select('pkg-' + id); }, ID);
await page.waitForFunction(() => ['ready', 'missing', 'none'].includes(globalThis.__shell.viewer.state), null, { timeout: 400000, polling: 2000 }).catch(async () => console.log('state', await page.evaluate(() => globalThis.__shell.viewer.state)));
await page.evaluate(shut => { const v = globalThis.__shell.viewer; v.spin = false; v.view('three'); if (!shut) v.panel('door'); }, !!process.env.NO_DOOR);
await page.waitForTimeout(8000); const f0 = await page.evaluate(() => globalThis.__shell.viewer.frames);
console.log(await page.evaluate(() => ({ state: globalThis.__shell.viewer.state, door: document.querySelector('[data-panel="door"]')?.getAttribute('aria-pressed'), spin: globalThis.__shell.viewer.spin })), 'frames', f0);
if (out !== '-') await page.screenshot({ path: out, timeout: 180000 });
if (shotsFile) for (const s of JSON.parse(readFileSync(shotsFile, 'utf8'))) {
  await page.evaluate(([view, panel, pose, bare]) => { const v = globalThis.__shell.viewer; v.view(view); if (panel) v.panel(panel); if (pose) v.pose(pose); if (bare !== null) v.bare = bare; }, [s.view ?? 'three', s.panel ?? null, s.pose ?? null, s.bare ?? null]);
  const c = await page.evaluate(() => { const r = document.querySelector('.gh-vpic').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });   /* the picture's middle */
  if (s.dx || s.dy) { await page.mouse.move(c.x, c.y); await page.mouse.down(); await page.mouse.move(c.x + (s.dx ?? 0), c.y + (s.dy ?? 0), { steps: 8 }); await page.mouse.up(); }
  await page.mouse.move(c.x, c.y); for (let i = 0; i < Math.abs(s.wheel ?? 0); i++) await page.mouse.wheel(0, s.wheel > 0 ? -100 : 100);
  await page.waitForTimeout(s.wait ?? 9000); await page.screenshot({ path: s.out, timeout: 180000 }); console.log('shot', s.out); }
await browser.close(); srv.close();
