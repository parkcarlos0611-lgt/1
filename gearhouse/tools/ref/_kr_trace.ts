// scratch: photo pixel -> car point (ray through the fitted camera onto the shell)
import { buildS180Shell, s180Skin } from '../../render/car/s180';
type V = [number, number, number];
const CAMS: Record<string, { w: number; h: number; p: number[] }> = { silver: { w: 1024, h: 768, p: [-14771.3, 9585.5, 1518.8, -0.5176, 0.0206, 0.0207, 8.4897] }, white: { w: 1000, h: 750, p: [11919.8, 9113.8, 775.3, -2.3576, 0.0028, 0.0021, 7.9044] }, pearl: { w: 1024, h: 768, p: [-2109.2, -3019.0, 933.7, 0.6709, 0.0822, 0.0146, 7.1491] } };
const [cam, form, ...rest] = process.argv.slice(2); const C = JSON.parse(process.env.CAM ?? 'null') ?? CAMS[cam!]!;
const dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], crs = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], un = (a: V): V => { const l = Math.hypot(...a); return [a[0] / l, a[1] / l, a[2] / l]; };
const [ex, ey, ez, yaw, pitch, roll, lf] = C.p as number[], f = Math.exp(lf!), fwd: V = [Math.cos(pitch!) * Math.cos(yaw!), Math.cos(pitch!) * Math.sin(yaw!), -Math.sin(pitch!)], r0 = un(crs(fwd, [0, 0, 1])), u0 = crs(r0, fwd), cr = Math.cos(roll!), sr = Math.sin(roll!);
const right: V = [r0[0] * cr + u0[0] * sr, r0[1] * cr + u0[1] * sr, r0[2] * cr + u0[2] * sr], up: V = [u0[0] * cr - r0[0] * sr, u0[1] * cr - r0[1] * sr, u0[2] * cr - r0[2] * sr];
const S = buildS180Shell({ glass: 'stock', ...(form !== 'blank' ? { bumper: form as 'tsar', grille: form as 'tsar' } : {}) }), skin = s180Skin(S);
for (let i = 0; i + 1 < rest.length; i += 2) { const px = +rest[i]!, py = +rest[i + 1]!, a = (px - C.w / 2) / f, b = (C.h / 2 - py) / f, d = un([fwd[0] + right[0] * a + up[0] * b, fwd[1] + right[1] * a + up[1] * b, fwd[2] + right[2] * a + up[2] * b]);
  const h = skin.hit([ex!, ey!, ez!], d, 60000); console.log(px, py, '->', h ? h.p.map(v => Math.round(v)).join(' ') : 'miss'); }
