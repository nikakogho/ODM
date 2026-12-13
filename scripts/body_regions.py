"""Compare two-coordinate representations of changes in four marker distances."""
import json
import numpy as np

from scripts import body_lateral as motion

LABELS = tuple(s+k for k in ('SHO', 'BWT', 'THI') for s in 'LR')
# Order is left upper, right upper, left lower, right lower.
PAIRS = {'level': [[0, 1], [2, 3]], 'side': [[0, 2], [1, 3]], 'diagonal': [[0, 3], [1, 2]]}


def distances(markers):
    complete = np.logical_and.reduce([np.isfinite(markers[k]).all(axis=1) for k in LABELS])
    return np.column_stack([np.linalg.norm((markers[k] - markers[k[0]+'BWT'])[complete], axis=1)
                            for k in LABELS if not k.endswith('BWT')])


def errors(fit, test, groups):
    y = test - fit.mean(axis=0)
    residual = y.copy()
    for group in groups:
        part = fit[:, group]
        _, _, v = np.linalg.svd(part-part.mean(axis=0), full_matrices=False)
        residual[:, group] -= np.outer(y[:, group] @ v[0], v[0])
    norm = lambda a: round(float(np.sqrt(np.mean(a*a))), 5)
    return dict(rms=norm(residual), axes=[norm(col) for col in residual.T],
                worst_frame=round(float(np.max(abs(residual))), 5))


def report(recordings):
    spans = {k: distances(v) for k, v in recordings.items()}
    results = {}
    for k, test in spans.items():
        other, = [p for p in spans if p != k]
        fit = spans[other]
        groups = dict(fixed=[], common=[[0, 1, 2, 3]], **PAIRS)
        scale = fit.mean(axis=0)
        results[k] = dict(kept=len(test), omitted=len(recordings[k]['LTHI'])-len(test), training=other,
                          mm={name: errors(fit, test, g) for name, g in groups.items()},
                          percent={name: errors(100*fit/scale, 100*test/scale, g)
                                   for name, g in groups.items()})
    return dict(scope='Two playground climbs from one CMU subject. Projection error, not garment dimensions.',
                source=motion.PLAN['source'], hashes=motion.PLAN['files'], pairs=PAIRS, results=results)


if __name__ == '__main__':
    data = report({k: motion.load(k, LABELS) for k in motion.PLAN['files']})
    (motion.ROOT/'project/body-regions.json').write_text(json.dumps(data, indent=2, allow_nan=False)+'\n',
                                                        encoding='utf-8', newline='\n')
