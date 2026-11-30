// The cars' own pictures (a package's atlas): fetched and decoded once a page, before a car is shown, so its first frame
// is drawn with its picture rather than its parts' plain colour (white) while the file loads. Kept for the page: the
// roster is small (a picture per package and look), and a mesh built again (a car switched, the race entered) lays the
// held picture on the GPU at once (render/live/gpu.ts skinTexture).
const pics = new Map<string, Promise<HTMLImageElement | null>>(), held = new Map<string, HTMLImageElement>();
/** the picture at this address, decoded (null: no images on this page, or it failed; asked again next time) */
export function skinPicture(url: string): Promise<HTMLImageElement | null> {
  let p = pics.get(url); if (p) return p;
  if (typeof Image === 'undefined') return Promise.resolve(null);
  p = (async () => { const img = new Image(); img.decoding = 'async'; img.src = url;
    try { await img.decode(); held.set(url, img); return img; } catch (e) { console.warn('car picture', url, e); pics.delete(url); return null; } })();
  pics.set(url, p); return p; }
/** the picture if it is decoded already, else null */
export const skinHeld = (url: string): HTMLImageElement | null => held.get(url) ?? null;
