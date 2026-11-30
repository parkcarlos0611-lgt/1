import { describe, it, expect } from 'vitest';
import { autoTier, resolveTier, shadowSize } from '../render/live/quality';
import { DynRes } from '../ui/dynres';
import { frustumPlanes, sphereIn } from '../render/live/cull';

describe('quality tier (docs/systems/151)', () => {
  it('a phone is low, a computer high; the address wins', () => {
    expect(autoTier({ coarse: true, minSide: 390 })).toBe('low');
    expect(autoTier({ coarse: false, minSide: 1080 })).toBe('high');
    expect(resolveTier('auto', '?q=high', { coarse: true, minSide: 390 })).toBe('high');
    expect(resolveTier('low', '', { coarse: false, minSide: 1080 })).toBe('low');
    expect(resolveTier('auto', '', { coarse: false, minSide: 1080 })).toBe('high');
  });
  it('the shadow map: unchanged on high, 1024 on low', () => {
    expect(shadowSize('high', 16384, false)).toBe(4096); expect(shadowSize('high', 16384, true)).toBe(2048); expect(shadowSize('high', 4096, false)).toBe(2048);
    expect(shadowSize('low', 16384, false)).toBe(1024);
  });
});

describe('dynamic resolution', () => {
  const run = (d: DynRes, ms: (t: number) => number, secs: number) => { let t = 0; while (t < secs) { const m = ms(t); d.step(m); t += m / 1000; } };
  it('drops when slow, rises when fast again', () => {
    // the frame time follows the pixels: each drop helps, so it is kept, down until the frames are short enough
    const d = new DynRes(); run(d, () => 40 * d.scale * d.scale, 30); expect(d.scale).toBeGreaterThanOrEqual(0.6); expect(d.scale).toBeLessThan(0.9); expect(d.held).toBe(false);
    run(d, () => 10, 60); expect(d.scale).toBe(1);
  });
  it('a drop that does not help is taken back and held (a phone held to 30 fps)', () => {
    const d = new DynRes(); run(d, () => 33.3, 20); expect(d.scale).toBe(1); expect(d.held).toBe(true);
  });
  it('a stall is not counted', () => { const d = new DynRes(); for (let i = 0; i < 50; i++) d.step(1000); expect(d.scale).toBe(1); });
});

describe('frustum culling', () => {
  // an orthographic box: x, y in [-10, 10], z in [-10, 10] (column-major scale 1/10)
  const M = new Float32Array([0.1, 0, 0, 0, 0, 0.1, 0, 0, 0, 0, 0.1, 0, 0, 0, 0, 1]), P = frustumPlanes(M);
  it('keeps what reaches in, drops what lies wholly out', () => {
    expect(sphereIn(P, 0, 0, 0, 1)).toBe(true); expect(sphereIn(P, 10.5, 0, 0, 1)).toBe(true);
    expect(sphereIn(P, 12, 0, 0, 1)).toBe(false); expect(sphereIn(P, 0, -30, 0, 5)).toBe(false); expect(sphereIn(P, 0, -30, 0, 25)).toBe(true);
  });
  it('a perspective view: behind the eye is out', () => {
    // eye at the origin looking down +x: clip x <- world y, clip y <- world z, w = world x (near 0.1, far 100)
    const n = 0.1, f = 100, A = (f + n) / (f - n), B = -2 * f * n / (f - n), V = new Float32Array(16);
    V[1 * 4 + 0] = 1; V[2 * 4 + 1] = 1; V[0 * 4 + 2] = A; V[12 + 2] = B; V[0 * 4 + 3] = 1; const Q = frustumPlanes(V);
    expect(sphereIn(Q, 20, 0, 0, 1)).toBe(true); expect(sphereIn(Q, -20, 0, 0, 1)).toBe(false); expect(sphereIn(Q, 20, 30, 0, 1)).toBe(false); expect(sphereIn(Q, 20, 30, 0, 12)).toBe(true);
  });
});
