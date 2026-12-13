"""One subject, two CMU climbs. Project markers without fitting human joints."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / 'work/body-lateral-v1/protocol.json').read_bytes())
LABELS = ('LBWT', 'RBWT', 'RFWT', 'LKNE', 'RKNE', 'LTHI', 'RTHI')


def load(name, labels_needed=LABELS):
    import ezc3d
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / (name + '.c3d')
        source = ROOT / 'tmp/pose-study' / path.name
        if source.exists():
            path.write_bytes(source.read_bytes())
        else:
            subprocess.run(['curl', '-fsS', '--max-time', '90', '-o', str(path),
                            'https://mocap.cs.cmu.edu/subjects/01/' + path.name], check=True)
        if sha256(path.read_bytes()).hexdigest() != PLAN['files'][name]:
            raise ValueError('Recording changed')
        raw = ezc3d.c3d(str(path))
    params = raw['parameters']['POINT']
    labels = params['LABELS']['value']
    if (params['UNITS']['value'] != ['mm'] or raw['header']['points']['frame_rate'] != 120
            or any(labels.count(k) != 1 for k in labels_needed)):
        raise ValueError('Unexpected recording metadata')
    return {k: raw['data']['points'][:3, labels.index(k), :].T for k in labels_needed}


def unit(v):
    norm = np.linalg.norm(v, axis=1, keepdims=True)
    if np.any(norm < 1e-6):
        raise ValueError('Undefined projection')
    return v / norm


def dot(a, b):
    return np.sum(a*b, axis=1)


def project(markers, perpendicular):
    valid = np.logical_and.reduce([np.isfinite(markers[k]).all(axis=1) for k in LABELS])
    d = {k: markers[k][valid] for k in LABELS}
    origin = (d['LBWT']+d['RBWT']) / 2
    axis = d['RBWT'] - d['LBWT']
    if perpendicular:
        forward = unit(d['RFWT']-d['RBWT'])
        axis -= forward*dot(axis, forward)[:, None]
    axis = unit(axis)

    def pair(label):
        return np.column_stack([-dot(d['L'+label]-origin, axis), dot(d['R'+label]-origin, axis)])

    return pair('KNE'), pair('THI')


def describe(values):
    q = np.percentile(values, [10, 50, 90], axis=0)
    return {'p10': q[0].tolist(), 'median': q[1].tolist(), 'p90': q[2].tolist(),
            'span': (q[2]-q[0]).tolist()}


def compare(train, test):
    x, y = train
    u, v = test
    results = {}
    for method in ('fixed', 'symmetric', 'independent', 'opposite'):
        predicted = []
        for i in (0, 1):
            def feature(z):
                if method == 'fixed':
                    return np.ones((len(z), 1))
                value = z.mean(axis=1) if method == 'symmetric' else z[:, i if method == 'independent' else 1-i]
                return np.column_stack([np.ones(len(z)), value])
            coeff = np.linalg.lstsq(feature(x), y[:, i], rcond=None)[0]
            predicted.append(feature(u) @ coeff)
        error = np.column_stack(predicted) - v
        results[method] = dict(rms=float(np.sqrt(np.mean(error**2))),
                               sides=np.sqrt(np.mean(error**2, axis=0)).tolist(),
                               p95_abs=float(np.percentile(abs(error), 95)))
    return results


def report(recordings):
    data = {}
    for name, perpendicular in (('back', False), ('adjusted', True)):
        pair = {k: project(d, perpendicular) for k, d in recordings.items()}
        cases = {}
        for k, (x, y) in pair.items():
            other, = [p for p in pair if p != k]
            total = len(recordings[k]['LBWT'])
            cases[k] = dict(total=total, kept=len(y), omitted=total-len(y),
                            knee=describe(x), thigh=describe(y), train=other,
                            scores=compare(pair[other], (x, y)))
        data[name] = cases

    def clean(v):
        if isinstance(v, float):
            return round(v, 5)
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, list):
            return [clean(x) for x in v]
        return v
    return clean(dict(source=PLAN['source'], hashes=PLAN['files'], units='marker projection in mm', cases=data))


if __name__ == '__main__':
    result = report({k: load(k) for k in PLAN['files']})
    (ROOT / 'project/body-lateral.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n',
                                                   encoding='utf-8', newline='\n')
