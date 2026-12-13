"""Cost of inferring a missing dimension. No fit targets or saved individual data."""
import hashlib
import json
import numpy as np

from scripts import harness_chart as chart

TARGETS = ('waistcircumference', 'thighcircumference', 'waistbacklength', 'chestdepth')
NAMES = ('kg10', 'stature', *chart.FIELDS)


def fold(mass, height):
    # The same height and mass stay together, including across source files.
    key = f'odm-harness-v1/{mass}/{height}'.encode('ascii')
    return int.from_bytes(hashlib.sha256(key).digest()[:4], 'big') % 5


def features(target):
    return dict(mass=['kg10'], basic=['kg10', 'stature'],
                remaining=['kg10', 'stature', *(k for k in TARGETS if k != target)])


def errors(values, folds, target, columns):
    if target in columns:
        raise ValueError('Target is also an input')
    x = values[:, [NAMES.index(k) for k in columns]]
    y = values[:, NAMES.index(target)]
    out = np.full(len(x), np.nan)
    for i in range(5):
        test = folds == i
        mu, sd = x[~test].mean(axis=0), x[~test].std(axis=0)
        if np.any(sd == 0):
            raise ValueError('Constant input')
        design = np.column_stack((np.ones(len(x)), (x-mu)/sd))
        weights = np.linalg.lstsq(design[~test], y[~test], rcond=None)[0]
        out[test] = abs(design[test] @ weights-y[test])
    if not np.isfinite(out).all():
        raise ValueError('Missing predictions')
    return out


def stats(e):
    return dict(n=len(e), median=round(float(np.median(e)), 2),
                p90=round(float(np.sort(e)[(9*len(e)-1)//10]), 2))


def compare(inputs):
    rows = [(key, m, h, *dims) for key, records in inputs.items() for m, h, dims in records]
    source = np.array([r[0] for r in rows])
    values = np.array([r[1:] for r in rows], dtype=float)
    folds = np.array([fold(r[1], r[2]) for r in rows])
    result = {}
    for target in TARGETS:
        result[target] = {}
        for mode, columns in features(target).items():
            e = errors(values, folds, target, columns)
            result[target][mode] = dict(columns=columns, overall=stats(e),
                by_file={k: stats(e[source == k]) for k in inputs})
    return dict(scope='Out-of-fold absolute errors in mm. No equipment travel, fit or tolerance inferred.',
                survey_revision=chart.fit_study.REVISION, n=len(rows),
                fold_counts=np.bincount(folds).tolist(), results=result)


if __name__ == '__main__':
    data = compare({k: chart.survey(k) for k in chart.CHART})
    if data['n'] != 5428:
        raise ValueError('Sample changed')
    (chart.ROOT/'project/harness-omit.json').write_text(json.dumps(data, indent=2)+'\n',
                                                       encoding='utf-8', newline='\n')
