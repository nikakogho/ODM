"""Frozen virtual force sensitivity on the post-pulse snapshots. No dynamics."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import pulse_response as study


ROOT = study.ROOT
OUTPUT = 'project/pulse-geometry.json'
HEIGHTS = [0, 50, 100, 150, 200, 250, 300]
V = study.pc.runs.study.V


def arrays(frames):
    lines = [[f['lines'][k] for k in ('left', 'right')] for f in frames]
    def get(k):
        return np.array([[v[k] for v in pair] for pair in lines])
    p = get('eye_m')
    anchors = get('anchor_m')
    reference = frames[0]
    q0 = V.quat_conjugate(V.quat_normalize(reference['body_state_26'][3:7]))
    ray = anchors[0]-p[0]
    if np.any(ray[:,1] <= 0):
        raise ValueError('Different reference direction')
    local = [V.rotate(q0, tuple(r/r[1])) for r in ray]
    def rotate(f):
        q = V.quat_normalize(f['body_state_26'][3:7])
        return [V.rotate(q, v) for v in local]
    travel = np.array([rotate(f) for f in frames])
    np.testing.assert_allclose(travel[0,:,1], 1, atol=1e-12, rtol=0)
    com = np.array([f['com_m'] for f in frames])
    return p, anchors, travel, com, get('tension_n'), local


def evaluate(data, sign, height):
    p, anchors, travel, com, loads, _ = data
    moved = p + travel*(height/1000)
    rays = anchors-moved
    direction = rays/np.linalg.norm(rays,axis=2)[:,:,None]
    force = loads[:,:,None]*direction
    moment = np.cross(moved-com[:,None,:], force).sum(axis=1)
    projected = sign*moment[1:,2]
    return force[0], moment[0], projected


def row(raw, ref):
    frames = [raw['frames'][0]]+[f for f in raw['frames'] if 2.5 <= f['elapsed_s'] < ref['endS']]
    if len(frames) != ref['afterRelease']['n']+1 or frames[0]['elapsed_s'] != 0:
        raise ValueError('Different observations')
    data = arrays(frames)
    sign = ref['sign']
    f0, m0, logged = evaluate(data, sign, 0)
    np.testing.assert_allclose([logged.min(), logged.max()],
        [ref['afterRelease'][k] for k in ('minimumNm','maximumNm')], atol=1e-9, rtol=0)
    heights = []
    for height in HEIGHTS:
        f, m, z = evaluate(data, sign, height)
        np.testing.assert_allclose(f, f0, rtol=0, atol=1e-9)
        np.testing.assert_allclose(m, m0, rtol=0, atol=1e-9)
        heights.append(dict(riseMm=height, minNm=float(z.min()), maxNm=float(z.max()),
                            opposingCount=int(np.sum(z < 0))))
    return dict(mode=ref['mode'], kg=ref['kg'], sign=sign, dt=ref['dt'], n=len(logged),
                leftLocalPerRise=data[-1][0], rightLocalPerRise=data[-1][1], heights=heights)


def report(folder):
    ref = json.loads((ROOT/study.OUTPUT).read_bytes())
    for path, digest in ref['sources'].items():
        if sha256((ROOT/path).read_bytes()).hexdigest() != digest:
            raise ValueError('Changed source')
    rows = []
    for r in ref['rows']:
        file = f"{r['kg']}-{r['sign']}-{round(1e6*r['dt'])}.json"
        raw = json.loads((folder/r['mode']/file).read_bytes())['raw']
        if study.DIGEST(raw['frames']) != r['framesHash']:
            raise ValueError('Changed motion')
        rows.append(row(raw, r))
    sources = {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
               (study.OUTPUT, 'scripts/pulse_geometry.py','simulation/src/odm_sim/stage08a_multibody_3d.py')}
    return dict(sources=sources, rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
