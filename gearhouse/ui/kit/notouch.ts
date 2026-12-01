// The page as a game, not a document (docs/systems/155): a long press on a pedal, the wheel, a tile or a picture must not
// start the browser's own behaviour on a phone or a tablet (text selection and its handles, the iOS callout and the
// magnifier, "save image", the tap's grey flash, double-tap and pinch zoom, the page's scroll and bounce). Real inputs
// keep working: text fields and file pickers are left selectable, scrolling lists keep their vertical pan.
//   lockTouch(doc): once per page; the style sheet and the document's listeners.
//   holdOnly(el): a held control (pointer events with capture): its touches cancelled at the start, so iOS gives it no
//     loupe, no callout and no scroll; its pointer events still come. Not for elements that need a click.

/** the page-wide rules (pure text: the tests read it) */
export const NO_TOUCH_CSS = `
html,body{overscroll-behavior:none;-webkit-text-size-adjust:100%}
html,body,body *{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}
*{touch-action:pan-x pan-y}
img,svg,canvas,a{-webkit-user-drag:none}
input,textarea,select,[contenteditable]:not([contenteditable="false"]){-webkit-user-select:text;user-select:text;-webkit-touch-callout:default;touch-action:manipulation}
input[type=range],input[type=button],input[type=checkbox],input[type=radio],input[type=file]{-webkit-user-select:none;user-select:none}
canvas,#pad,#pad *,#hcl,#insp{touch-action:none}`;

/** a target the person types into or picks text from: left to the browser */
export function editable(t: EventTarget | null): boolean { const e = t as Element | null; if (!e || typeof e.closest !== 'function') return false;
  const f = e.closest('input,textarea,select,[contenteditable]'); if (!f) return false;
  if (f instanceof HTMLInputElement) return !['range', 'button', 'checkbox', 'radio', 'submit', 'reset', 'color', 'image'].includes(f.type);
  return f.getAttribute('contenteditable') !== 'false'; }

const DONE = '__ghNoTouch';
/** the style sheet and the listeners, once per document */
export function lockTouch(doc: Document = document): void { const w = doc.defaultView as (Window & { [DONE]?: boolean }) | null; if (!w || w[DONE]) return; w[DONE] = true;
  const st = doc.createElement('style'); st.id = 'gh-notouch'; st.textContent = NO_TOUCH_CSS; doc.head.append(st);
  // the viewport: no zoom, the page under the notch and the home bar (the HUD keeps its own margins)
  let vp = doc.querySelector<HTMLMetaElement>('meta[name=viewport]'); if (!vp) { vp = doc.createElement('meta'); vp.name = 'viewport'; doc.head.prepend(vp); }
  vp.content = 'width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover';
  const stop = (e: Event) => { if (!editable(e.target)) e.preventDefault(); };
  doc.addEventListener('contextmenu', stop, true);   // the long press's menu (and the right button's)
  doc.addEventListener('selectstart', stop, true);
  doc.addEventListener('dragstart', e => { if (!editable(e.target)) e.preventDefault(); }, true);   // a picture or a link dragged off
  // iOS Safari's own pinch (it ignores user-scalable=no) and its two-finger zoom; pointer events still reach the viewers' pinch
  for (const ev of ['gesturestart', 'gesturechange', 'gestureend']) doc.addEventListener(ev, e => e.preventDefault(), { passive: false });
  doc.addEventListener('touchmove', e => { if (e.touches.length > 1) e.preventDefault(); }, { passive: false });
  // a double tap's zoom where touch-action is not honoured (older iOS): a second tap inside 300 ms off a control does nothing more
  let lastEnd = 0; doc.addEventListener('touchend', e => { const t = e.timeStamp; if (t - lastEnd < 300 && e.changedTouches.length === 1 && !editable(e.target) && !(e.target as Element | null)?.closest?.('button,[role=button],a,label,input,select')) e.preventDefault(); lastEnd = t; }, { passive: false });
  // a lingering selection (made before the rules came) cleared at the next touch
  doc.addEventListener('pointerdown', e => { if (!editable(e.target)) { const s = doc.getSelection(); if (s && s.rangeCount && !s.isCollapsed) s.removeAllRanges(); } }, true); }

/** a held control: its touches' defaults cancelled (no loupe, callout, scroll or click); pointer events still come */
export function holdOnly(el: Element): void { const no = (e: Event) => { if (e.cancelable) e.preventDefault(); };
  el.addEventListener('touchstart', no, { passive: false }); el.addEventListener('touchmove', no, { passive: false });
  el.addEventListener('contextmenu', no); for (const i of Array.from(el.querySelectorAll('img'))) i.draggable = false; }
