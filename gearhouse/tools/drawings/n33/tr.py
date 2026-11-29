# The pilot's pixel traces (render/car/n33/pkg/traces.json) as raw data, moved to this set's calibration: each point
# goes back to the drawing's pixel through the pilot's frame and out again through docs/drawings/n33/refs.json.
import json, sys, numpy as np
sys.path.insert(0, 'tools/drawings/n33'); import bp
_T = json.load(open('render/car/n33/pkg/traces.json'))
def trace(view, name):
    v = _T['views'][view]; out = []
    for a, b in _T[view][name]['pts']:
        px, py = v['o'][0] + a / v['ka'], v['o'][1] + b / v['kb']; out.append(bp.to_mm(view, px, py))
    return out
def names(view): return list(_T[view].keys())
def at(view, name, a, axis=0):
    """the trace's other coordinate where its `axis` coordinate is a (None outside it)"""
    p = sorted(trace(view, name), key=lambda q: q[axis]); xs = [q[axis] for q in p]
    if a < xs[0] - 1 or a > xs[-1] + 1: return None
    return float(np.interp(a, xs, [q[1 - axis] for q in p]))
def arch_pts(which):
    """the arch's traced lip, side view mm: polar readings about the pilot's guess centre"""
    A = _T['arch'][which]; v = _T['views']['side']; out = []
    for ang, r in A['lip_polar']:
        a, b = A['guess'][0] + r * np.cos(np.radians(ang)), A['guess'][1] + r * np.sin(np.radians(ang))
        out.append(bp.to_mm('side', v['o'][0] + a / v['ka'], v['o'][1] + b / v['kb']))
    return out
