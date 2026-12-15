"""Virtual hinge-relative two-foot clearances before the first floor reaction."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from math import cos, hypot, pi, sin
from pathlib import Path
import subprocess

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-spatial-sole.json'
MESH = 'scripts/sole_mesh.js'
PATH = 'project/posture-path.json'
STATE = 'project/nine-hold-state.json'
MOTION = 'project/nine-region-motion.json'


def read(key):
    return json.loads((ROOT/key).read_bytes())


@lru_cache(maxsize=1)
def meshes():
    return json.loads(subprocess.check_output(['node', MESH], cwd=ROOT, timeout=30))


def model(shape, kg):
    result, = [v['model'] for v in read(PATH)['cases']
               if v['kg'] == kg and v['profile'] == shape]
    return result


def rx(a):
    return np.array([[1., 0., 0.], [0., cos(a), -sin(a)], [0., sin(a), cos(a)]])


def geometry(shape, kg):
    """Two feet, six rings each, rows [centre, sine axis, cosine axis] in local m."""
    base = model(shape, kg)
    mesh = meshes()[shape]
    pts = np.asarray(mesh['dense']).reshape(2, 6, 64, 3)/1000
    centre = (pts[:, :, 0]+pts[:, :, 32])/2
    u = (pts[:, :, 16]-pts[:, :, 48])/2
    v = (pts[:, :, 0]-pts[:, :, 32])/2
    for name, n in [('viewer', 32), ('dense', 64)]:
        angles = 2*pi*np.arange(n)/n
        calc = (centre[:, :, None]+u[:, :, None]*np.sin(angles)[:, None]
                +v[:, :, None]*np.cos(angles)[:, None])
        np.testing.assert_allclose(calc, np.asarray(mesh[name]).reshape(2, 6, n, 3)/1000,
                                   atol=1e-12, rtol=0)
    for side in range(2):
        np.testing.assert_allclose(pts[side, 0, [32, 0], 1:], base['sole'], atol=1e-12, rtol=0)
    return np.ascontiguousarray(np.concatenate([a @ rx(base['flat']) for a in (centre, u, v)], axis=2))


@njit
def clearance(y, origin, rings):
    """Signed left and right gaps to world y=0. Lower quaternion is w,x,y,z."""
    if rings.shape != (2, 6, 9) or len(y) < 7 or len(origin) != 3:
        raise ValueError('Missing geometry or coordinates')
    w, a, b, c = y[3], y[4], y[5], y[6]
    norm = w*w+a*a+b*b+c*c
    if not norm > 0. or not np.isfinite(norm):
        raise ValueError('Invalid orientation')
    # Second row of the world-from-lower rotation, expressed locally.
    x = 2*(a*b+w*c)/norm
    up = 1-2*(a*a+c*c)/norm
    z = 2*(b*c-w*a)/norm
    left = right = np.inf
    for side in range(2):
        low = np.inf
        for k in range(6):
            r = rings[side, k]
            mid = x*r[0]+up*r[1]+z*r[2]
            s = x*r[3]+up*r[4]+z*r[5]
            t = x*r[6]+up*r[7]+z*r[8]
            low = min(low, mid-hypot(s, t))
        gap = origin[1]+y[1]+low
        if side == 0:
            left = gap
        else:
            right = gap
    return left, right


def sources():
    keys = (MESH, PATH, STATE, MOTION, 'project/rig-profiles.json', 'project/rig-poses.json',
            'desk/rig-model.js', 'scripts/nine_spatial_sole.py')
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in keys}


def report():
    pins = sources()
    states, motion = read(STATE), read(MOTION)
    if states['sources'][MOTION] != pins[MOTION]:
        raise ValueError('Stale motion')
    rows = []
    for state in states['rows']:
        shape, kg, dt = (state[k] for k in ('shape', 'kg', 'dt'))
        trial, = [r['trial'] for r in motion['rows'] if (r['shape'], r['kg'], r['dt']) == (shape, kg, dt)]
        if trial['rawHash'] != state['rawHash'] or trial['landing']['floorHash'] != state['floorHash']:
            raise ValueError('Changed trajectory')
        ref = model(shape, kg)
        rings = geometry(shape, kg)
        centre = np.array(trial['body']['lowerCentre'])
        sample_rows = []
        for key, sample in state['samples'].items():
            height, depth, pitch, _ = sample['q']
            hinge = np.array([0., height, depth])+rx(pitch)@centre
            y = np.r_[hinge, cos(pitch/2), sin(pitch/2), 0., 0.]
            gaps = np.array(clearance(y, np.zeros(3), rings))
            a = pitch-ref['flat']
            projected = [hinge[1]+v*cos(a)-z*sin(a) for v, z in ref['sole']]
            np.testing.assert_allclose(gaps, min(projected), rtol=0, atol=1e-12)
            if key == 'contact':
                first = trial['summary']['landing']['first']
                if sample['tick'] != first['tick'] or sample['floorN'] != first['loadN']:
                    raise ValueError('Changed floor sample')
                np.testing.assert_allclose(gaps*1000, first['gapMm'], rtol=0, atol=1e-8)
            sample_rows.append(dict(stage=key, tick=sample['tick'], planarMm=min(projected)*1000,
                                    leftMm=gaps[0]*1000, rightMm=gaps[1]*1000))
        spacing = rings[1, 0, 0]-rings[0, 0, 0]
        width = 2*np.linalg.norm(rings[0, 0, 3:6])
        # A regular polygon misses ellipse support by at most its maximum
        # semiaxis times 1-cos(pi/n) in any projected direction.
        radius = max(np.linalg.norm(row[3:].reshape(2, 3), ord=2)
                     for foot in rings for row in foot)
        errors = {str(n): radius*1000*(1-cos(pi/n)) for n in (32, 64)}
        rows.append(dict(shape=shape, kg=kg, dt=dt, spacingMm=spacing*1000,
                         soleWidthMm=width*1000, meshBoundMm=errors,
                         splitAtOneDegreeMm=spacing*1000*sin(pi/180), samples=sample_rows))
    if len(rows) != 4 or pins != sources():
        raise ValueError('Incomplete or changed records')
    return dict(sources=pins, rows=rows, contactLaw=None, physicalFit=None,
                scope='Rigid standing drawing fixed to lower segment. Signed gaps to y=0. '
                      'No impulses, pressure distribution, foot articulation or landing prediction.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(result, fp, allow_nan=False, indent=2)
        fp.write('\n')
