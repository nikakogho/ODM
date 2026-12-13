"""Check whether shoulder positions follow a waist or an upper torso frame."""
import json
import numpy as np

from scripts import body_lateral as motion

LABELS = ('LBWT', 'RBWT', 'C7', 'CLAV', 'T10', 'STRN', 'LSHO', 'RSHO', 'LELB', 'RELB')


def norm(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    length = norm(v)
    if np.any(length < 1e-8):
        raise ValueError('Degenerate orientation')
    return v/length[:, None]


def coordinates(raw):
    # No shoulder or elbow markers enter either frame. Keep identical complete rows.
    ok = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in LABELS])
    p = {k: raw[k][ok] for k in LABELS}
    base = (p['LBWT']+p['RBWT'])/2
    top = p['C7']
    up = unit(top-base)
    chest_up = unit(top-p['T10'])
    waist = p['RBWT']-p['LBWT']
    chest = np.cross(p['CLAV']-top, chest_up)
    def basis(side, vertical):
        forward = unit(np.cross(vertical, side))
        return np.stack([np.cross(forward, vertical), forward, vertical], axis=2)
    frames = dict(waist=basis(waist, up), twist=basis(chest, up), upper=basis(chest, chest_up))
    # Sensitivity added after the first three comparisons. Vary the front marker.
    alternate = np.cross(p['STRN']-top, chest_up)
    frames['sternum'] = basis(alternate, chest_up)
    targets = np.stack([p[k]-top for k in ('LSHO','RSHO')], axis=1)
    # Retrospective strata only. This mask never enters the models.
    above = np.stack([np.sum((p[s+'ELB']-top)*up, axis=1)>0 for s in 'LR'], axis=1)
    return {k: targets @ axes for k,axes in frames.items()}, above.sum(axis=1)


def compare(train, test):
    held, raised = test
    scores = {}
    for name, data in held.items():
        # Lengths are invariant under the per-frame orthonormal transformation.
        offsets = train[0][name].mean(axis=0)
        distance = norm(data-offsets)
        groups = {}
        for key, mask in [('all', raised>=0), ('neither', raised==0),
                          ('one', raised==1), ('both', raised==2)]:
            e = distance[mask]
            groups[key] = {'n':len(e), 'rms':round(float(np.sqrt(np.mean(e**2))), 4) if len(e) else None,
                           'p90':round(float(np.percentile(e,90)), 4) if len(e) else None}
        scores[name] = groups
    return scores


def generate():
    records = {k: motion.load(k, LABELS) for k in motion.PLAN['files']}
    frames = {k: coordinates(v) for k,v in records.items()}
    out = {}
    for k, test in frames.items():
        other, = [p for p in frames if p != k]
        out[k] = dict(train=other, skipped=len(records[k]['C7'])-len(test[1]),
                      results=compare(frames[other], test))
    return dict(scope='Shoulder marker reconstruction only. Errors in mm. One participant.',
                source=motion.PLAN['source'], files=motion.PLAN['files'], cases=out)


if __name__ == '__main__':
    (motion.ROOT/'project/harness-shoulders.json').write_text(
        json.dumps(generate(), indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')
