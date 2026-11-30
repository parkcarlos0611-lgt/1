// The contact sheet of tools/ref/charshot.ts: builds the page (one HTML file, everything inline), opens it headless,
// saves the sheet canvas as JPEG.   node tools/ref/charshot.mjs <out.jpg> [work dir]
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
const req = createRequire(process.cwd() + '/package.json'), { chromium } = req('playwright');
const [out, work = '/tmp/charshot'] = process.argv.slice(2); mkdirSync(work, { recursive: true }); const html = resolve(join(work, 'charshot.html'));
execFileSync('node', ['tools/ref/buildpage.mjs', 'tools/ref/charshot.ts', 'tools/ref/charshot.page.html', html], { stdio: 'inherit' });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 800, height: 1200 } });
page.on('pageerror', e => console.error('page error', String(e))); page.on('console', m => { if (!/GL Driver|GPU stall/.test(m.text())) console.log('console', m.text()); });
await page.goto('file://' + html); await page.waitForFunction(() => globalThis.__char?.done || globalThis.__char?.error, null, { timeout: 600000, polling: 1000 });
const url = await page.evaluate(() => document.getElementById('sheet').toDataURL('image/jpeg', 0.9));
writeFileSync(out, Buffer.from(url.split(',')[1], 'base64')); console.log('wrote', out); await browser.close();
