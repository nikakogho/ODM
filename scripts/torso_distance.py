"""Check how stable distances between independently recorded points are within each clip."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scripts import torso_holdout as check

rig = check.rig
PAIRS = [('STRN', 'T10'), ('STRN', 'CLAV'), ('STRN', 'C7'), ('CLAV', 'C7'),
         ('C7', 'T10'), ('C7', 'RBAC'), ('RBAC', 'T10'), ('LSHO', 'RSHO')]


def spread(v):
    if not len(v) or not np.isfinite(v).all():
        raise ValueError('Missing distances')
    return dict(zip(('min', 'p05', 'median', 'p95', 'max'), np.percentile(v, [0, 5, 50, 95, 100]).round(5).tolist(), strict=True))


def fit(bases, target, method, use_median=False):
    # Component medians give a second estimate less affected by extreme coordinates.
    local = np.einsum('nji,nj->ni', bases[method], target)
    return (np.median if use_median else np.mean)(local, axis=0)


def report():
    data = check.inputs()
    clips = {}
    for name, (bases, targets) in data.items():
        raw = rig.source.load(name, [*rig.LABELS, *check.TARGETS])
        mask, counts = check.torso.sampler.scheduled(raw)
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        points = {k: value[valid][mask] for k, value in raw.items()}
        pairs = {'-'.join((a, b)): spread(np.linalg.norm(points[a]-points[b], axis=1)) for a, b in PAIRS}
        if not all(np.isfinite(x).all() and len(x) == counts['kept'] for x in targets.values()):
            raise ValueError('Unpaired target')
        other, = set(data)-{name}
        train, markers = data[other]
        sensitivity = {}
        for key, v in targets.items():
            table = sensitivity[key] = {}
            for method in ('chest', 'shoulders'):
                estimates = {}
                for variant in ('mean', 'median'):
                    vector = fit(train, markers[key], method, variant == 'median')
                    error = np.linalg.norm(bases[method] @ vector-v, axis=1)
                    estimates[variant] = check.torso.sampler.stats(error)
                table[method] = estimates
        clips[name] = dict(n=counts['kept'], pairs=pairs, prediction=sensitivity)
    source = check.torso.ROOT/'project/torso-holdout.json'
    control = json.loads(source.read_bytes())
    for name, row in clips.items():
        for key, methods in row['prediction'].items():
            for method, estimates in methods.items():
                reference = control['clips'][name]['targets'][key][method]
                if any(value != reference[k] for k, value in estimates['mean'].items()):
                    raise ValueError('Held-out prediction did not reproduce')
    return dict(scope=__doc__, units='mm', clips=clips,
                sources={p.name: sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(check.__file__),source)})


if __name__ == '__main__':
    path = Path(sys.argv[1])
    text = json.dumps(report(), indent=2, allow_nan=False)
    with path.open('x', encoding='utf-8', newline='\n') as dest:
        print(text, file=dest)
