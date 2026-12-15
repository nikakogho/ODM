"""Hold the shared waist row fixed. Score the resulting frozen drawing against the original replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import panel_ends as ends

study, ROOT, read, require = ends.study, ends.ROOT, ends.read, ends.require
OUTPUT = 'project/panel-waist.json'
# Open surface triangle order in desk/rig-model.js. Walk its boundary once.
FACES = np.array([f for a in range(40) if a % 5 != 4
                  for f in [(a,a+1,a+5), (a+5,a+1,a+6)]])
RIM = np.r_[0:4, 4:44:5, 44:40:-1, 40:0:-5]
I, J = np.triu_indices(len(RIM), 2)
I, J = I[J-I < len(RIM)-1], J[J-I < len(RIM)-1]


def sources():
    require(ends.sources() == read(ends.OUTPUT)['sources'], 'Check prior geometry')
    paths = [ends.OUTPUT, 'scripts/panel_waist.py', 'desk/rig-model.js', study.OUTPUT,
             study.single.OUTPUT, study.single.entry.motion.OUTPUT, study.JS]
    return {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def normals(panel):
    a,b,c = panel[FACES].transpose(1,0,2)
    n = np.cross(b-a,c-a)
    area = np.linalg.norm(n,axis=1)
    require(min(area) > 1e-8, 'Degenerate triangle')
    return n/area[:,None]


def fold_check(panel, original):
    # Project onto the plane perpendicular to the mean reference normal.
    direction = normals(original).mean(axis=0)
    direction /= np.linalg.norm(direction)
    cosine = float(min(normals(panel) @ direction))
    require(cosine > 1e-8, 'Reversed or edge-on projected triangle')
    a = panel[RIM]
    b = np.roll(a,-1,axis=0)
    # Look for a separating axis in the projection plane. Include the
    # along-edge axis to distinguish disjoint collinear boundary segments.
    def apart(i,j):
        def separated(axis):
            x,y,u,v = [np.sum(axis*q,axis=1) for q in (a[i],b[i],a[j],b[j])]
            return ((np.maximum(x,y)+1e-8 < np.minimum(u,v)) |
                    (np.maximum(u,v)+1e-8 < np.minimum(x,y)))
        side = np.cross(direction,b[i]-a[i])
        return separated(side) | separated(np.cross(side,direction))
    require(np.all(apart(I,J) | apart(J,I)), 'Unresolved projected boundary')
    return cosine


def join(panel, original):
    # Carry each waist correction up one column. No motion enters this step.
    fixed = panel.reshape(9,5,3) - panel[:5] + original[:5]
    require(np.array_equal(fixed[0], original[:5]), 'Waist changed')
    np.testing.assert_allclose(np.diff(fixed,axis=0), np.diff(panel.reshape(9,5,3),axis=0),
                               rtol=0, atol=1e-9)
    return fixed.reshape(45,3)


def rebuild(example, kind, lengths, reference, prior):
    original = np.array(example['original'])
    placed = np.array([ends.place(p,q) for p,q in zip(np.array(example[kind]), original, strict=True)])
    residual = np.linalg.norm(placed[:,ends.ENDS]-original[:,ends.ENDS], axis=2)
    require(abs(residual.max()-prior['endMax']) < 1e-8, 'Placement control changed')
    fixed = np.array([join(p,q) for p,q in zip(placed,original,strict=True)])
    cosine = min(fold_check(p,q) for p,q in zip(fixed,original,strict=True))
    upper = np.linalg.norm(fixed[:,40:]-original[:,40:],axis=2)
    before, after = lengths(placed), lengths(fixed)
    info = dict(upperMaxMm=float(upper.max()), minCosine=cosine,
                maxTargetChange=float(100*np.max(abs(after/before-1))))
    return before/reference, after/reference, info


def peak_edges(target, standing, moving, edges):
    # A column shift leaves the 160 longitudinal edges unchanged. Score
    # the other 400 separately to detect changes hidden by a shared maximum.
    columns = np.tile(edges[:,0] % 5 == edges[:,1] % 5,4)
    absolute = 100*np.max(np.abs(np.array([moving['low'],moving['high']])/target-1),axis=0)
    def witness(values):
        panel, index = divmod(int(np.argmax(values)),len(edges))
        return [panel,*edges[index].tolist()]
    return dict(uprightEdge=witness(abs(standing/target-1)), movingEdge=witness(absolute),
                movingAcross=float(max(absolute[~columns])), movingAlong=float(max(absolute[columns])))


def replay():
    runs = read(study.single.entry.motion.OUTPUT)['runs']
    payload = json.dumps(dict(runs=[study.single.entry.orientations(r)[0] for r in runs]), allow_nan=False)
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches = pool.map(lambda i: study.js(payload, str(i), '5'), range(5))
        return {r['id']: r for batch in batches for r in batch}


def report():
    pin = sources()
    data = ends.grids()
    edges = np.array(data['edges'])

    def lengths(p):
        return np.linalg.norm(p[:,edges[:,0]]-p[:,edges[:,1]],axis=2).ravel()

    examples = {d['id']: d for d in data['drawings']}
    reference = lengths(np.array(examples['middle']['original']))
    require(reference.shape == (560,) and min(reference)>0, 'Changed grid')
    old = {r['id']:r for r in read(ends.OUTPUT)['drawings']}
    choice = read(study.OUTPUT)
    controls = {kind:{r['id']:r['runs'] for r in read(source)['drawings']}
                for kind,source in zip(ends.KINDS, (study.single.OUTPUT,study.OUTPUT), strict=True)}
    raw = replay()
    require(len(raw)==13 and raw.keys()==examples.keys()==old.keys(), 'Missing drawings')
    results = []
    for key,d in examples.items():
        row = dict(id=key)
        standing = np.array(raw[key]['standing'])
        np.testing.assert_allclose(standing,lengths(np.array(d['original']))/reference,atol=1e-10,rtol=0)
        for kind in ends.KINDS:
            before, after, info = rebuild(d,kind,lengths,reference,old[key][kind])
            runs = []
            for moving, control in zip(raw[key]['moving'], controls[kind][key], strict=True):
                baseline = study.score(before,standing,moving)
                expected = control['uprightChoice']
                target = expected.get('scores',expected)
                require(all(abs(baseline[s]-target[s])<1e-8 for s in baseline), 'Replay control changed')
                scores = study.score(after,standing,moving)
                runs.append(dict(before=baseline, after=scores,
                                 beforeEdges=peak_edges(before,standing,moving,edges),
                                 afterEdges=peak_edges(after,standing,moving,edges)))
            row[kind] = dict(**info,runs=runs)
        results.append(row)

    cases = []
    for i,c in enumerate(choice['cases']):
        case = {k:c[k] for k in ('layout','dt','lowerKg')}
        for phase in ('before','after'):
            pairs = [(r['uniform']['runs'][i][phase],r['separate']['runs'][i][phase]) for r in results]
            trial = [dict(scores=b,change={s:b[s]-a[s] for s in a}) for a,b in pairs]
            case[phase] = study.summarize(trial)
            for s in study.single.SCENES:
                case[phase][s]['uniformWorst'] = max(a[s] for a,b in pairs)
        cases.append(case)
    require(pin == sources(),'Inputs changed')
    return dict(sources=pin, panels=data['names'], drawings=results, cases=cases, wearerKg=choice['wearerKg'],
                gearKg=choice['gearKg'], fitVerified=None, materialStrain=None, chestOverlapVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    text = json.dumps(report(), separators=(',', ':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
