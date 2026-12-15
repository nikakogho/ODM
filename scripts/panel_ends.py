"""Fit both rows of each rigid virtual panel, retaining independent distance bounds."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import panel_proportions as study

ROOT, read, require = study.ROOT, study.read, study.require
JS = 'scripts/panel_ends.js'
OUTPUT = 'project/panel-ends.json'
ENDS = np.r_[0:5, 40:45]
EPS = 1e-7
KINDS = ('uniform', 'separate')


def sources():
    require(study.sources() == read(study.OUTPUT)['sources'], 'Check original scale inputs')
    files = [study.OUTPUT, study.single.OUTPUT, JS, 'scripts/panel_ends.py', 'desk/waist-rims.js',
             'desk/belt-curve.js', 'scripts/path_axis.js', 'scripts/fixed_targets.js', 'project/rig-profiles.json']
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in files}


def grids():
    choices = {}
    for a, b in zip(read(study.single.OUTPUT)['drawings'], read(study.OUTPUT)['drawings'], strict=True):
        require(a['id'] == b['id'], 'Changed profiles')
        scales = [r['uprightChoice']['scale'] for r in a['runs']]
        pairs = [r['uprightChoice']['pair'] for r in b['runs']]
        require(all(s == scales[0] for s in scales) and all(p == pairs[0] for p in pairs),
                'Upright choice depends on motion')
        choices[a['id']] = dict(uniform=[scales[0]]*2, separate=pairs[0])
    return json.loads(subprocess.check_output(['node', JS], input=json.dumps(choices),
                      text=True, cwd=ROOT, timeout=120))


def place(panel, original):
    # One proper rotation and translation per panel. Interior points are held out.
    a, b = panel[ENDS], original[ENDS]
    x, y = a.mean(axis=0), b.mean(axis=0)
    u, _, vt = np.linalg.svd((a-x).T @ (b-y))
    rotation = u @ np.diag([1., 1., np.sign(np.linalg.det(u@vt))]) @ vt
    require(abs(np.linalg.det(rotation)-1) < 1e-10, 'Reflection or scale in placement')
    return (panel-x) @ rotation + y


def distances(points):
    return np.linalg.norm(points[:, None]-points[None, :], axis=2)


def compare(panel, original):
    positioned = place(panel, original)
    np.testing.assert_allclose(distances(positioned), distances(panel), rtol=0, atol=1e-9)
    residual = np.linalg.norm(positioned-original, axis=1)
    # If a pair distance changes by d, at least one of those points must miss
    # its target by d/2 or more under every rigid placement.
    delta = distances(original[ENDS])-distances(panel[ENDS])
    diff = abs(delta)
    # The eight neighbouring pairs are also actual edges of the drawing.
    # Positive means the required spacing exceeds that edge's target length.
    waist, upper = np.diag(delta[:5,:5], 1), np.diag(delta[5:,5:], 1)
    i, j = np.unravel_index(diff.argmax(), diff.shape)
    bound = float(diff[i,j]/2)
    peak = float(residual[ENDS].max())
    require(peak+EPS >= bound and (peak < EPS or bound > EPS), 'Unresolved rigidity check')
    return dict(endRms=float(np.sqrt(np.mean(residual[ENDS]**2))), endMax=peak,
                waistSpacing=[float(waist.min()),float(waist.max())],
                upperSpacing=[float(upper.min()),float(upper.max())],
                waistMax=float(residual[:5].max()), upperMax=float(residual[40:].max()),
                interiorMax=float(residual[5:40].max()), interiorRms=float(np.sqrt(np.mean(residual[5:40]**2))),
                waistBound=float(diff[:5,:5].max()/2), upperBound=float(diff[5:,5:].max()/2),
                crossBound=float(diff[:5,5:].max()/2), bound=bound, witness=[int(ENDS[i]),int(ENDS[j])])


def evaluate(example, kind, edges, reference):
    panels, original = (np.asarray(example[k]) for k in (kind, 'original'))
    require(panels.shape == original.shape == (4,45,3), 'Unexpected panel count')

    def lengths(p):
        return np.linalg.norm(p[:,edges[:,0]]-p[:,edges[:,1]], axis=2)
    error = 100*np.max(np.abs(lengths(original)/lengths(panels)-1))
    require(abs(error-reference) < EPS, 'Upright control changed')
    results = [compare(p, q) for p, q in zip(panels, original, strict=True)]
    return dict(panels=results, endRms=float(np.sqrt(np.mean([v['endRms']**2 for v in results]))),
                **{k: max(r[k] for r in results) for k in
                   ('bound', 'waistBound', 'upperBound', 'crossBound', 'endMax', 'interiorMax')})


def report():
    pin = sources()
    data = grids()
    edges = np.array(data['edges'])
    require(edges.shape == (140, 2), 'Changed topology')
    controls = {d['id']: d['runs'][0]['uprightChoice']['upright']
                for d in read(study.single.OUTPUT)['drawings']}
    changed = {d['id']: d['runs'][0]['uprightChoice']['scores']['upright']
               for d in read(study.OUTPUT)['drawings']}
    rows = []
    for d in data['drawings']:
        k = d['id']
        rows.append(dict(id=k, label=d['label'], uniform=evaluate(d, 'uniform', edges, controls[k]),
                         separate=evaluate(d, 'separate', edges, changed[k])))
    require(len(rows) == len(controls) == 13, 'Missing profiles')
    stats = {}
    for key in ('endRms', 'endMax', 'interiorMax', 'bound', 'waistBound', 'upperBound', 'crossBound'):
        diff = [r['separate'][key]-r['uniform'][key] for r in rows]
        stats[key] = dict(improved=sum(x < -EPS for x in diff), worse=sum(x > EPS for x in diff),
                          tied=sum(abs(x) <= EPS for x in diff),
                          **{kind: max(r[kind][key] for r in rows) for kind in KINDS})
    exact = {kind: sum(r[kind]['endMax'] < EPS for r in rows) for kind in KINDS}
    require(all(sha256((ROOT/p).read_bytes()).hexdigest() == h for p,h in pin.items()), 'Inputs changed')
    return dict(sources=pin, panels=data['names'], units='drawing mm', exact=exact, stats=stats,
                drawings=rows, sharedChestRim=False, fitVerified=None, materialStrain=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    text = json.dumps(report(), separators=(',', ':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text + '\n')
