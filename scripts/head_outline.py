"""Use either survey file to choose one outline exponent, then evaluate the other file."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import subprocess
from urllib.request import urlopen
import numpy as np
from scripts import head_shape as shape

ROOT, JS = shape.ROOT, Path(__file__).with_suffix('.js')
POWERS = [2+i/8 for i in range(11)]


def hashes():
    names = ('desk/head-outline.js','scripts/head_outline.js','scripts/head_outline.py','project/head-shape.json')
    return {**shape.hashes(), **{n: sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def groups(tasks, held):
    # Check assignment against both digest-pinned files rather than assuming their split index.
    study, start, parts = shape.rig.fit_study, 0, {}
    for label, (n, digest) in study.FILES.items():
        url = f"{study.MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with urlopen(url, timeout=30) as source:
            rows = study.read_file(source.read(), n, digest)
        size = sum(600 <= r['weightkg'] <= 1200 for r in rows)
        parts[label] = (tasks[start:start+size], held[start:start+size])
        start += size
    if start != len(tasks) or len(held) != start or len(parts) != 2:
        raise ValueError('Changed groups')
    return parts


def perimeters(tasks, power, n):
    angle = np.arange(n)*2*np.pi/n
    def edges(trig):
        v = np.where(abs(trig)<1e-12, 0, np.sign(trig)*abs(trig)**(2/power))
        return (v-np.roll(v,1))/2
    w, d = (np.array([r[k] for r in tasks])[:,None] for k in ('breadth','length'))
    return np.hypot(w*edges(np.sin(angle)), d*edges(np.cos(angle))).sum(axis=1)


def fit(tasks, held):
    # Calibrate only on the other file at the original grid. Ties favour the ellipse.
    loss = [float(np.mean(abs(perimeters(tasks, power, 28)-held))) for power in POWERS]
    return dict(power=POWERS[loss.index(min(loss))], trainMeanAbsoluteMm=[round(v,3) for v in loss])


def batch(tasks):
    proc = subprocess.run(['node', str(JS)], input=json.dumps(tasks, allow_nan=False), text=True,
                          capture_output=True, timeout=240, check=True)
    data = json.loads(proc.stdout)
    if len(data) != len(tasks):
        raise ValueError('Incomplete screen')
    return data


def summarize(rows, held):
    out = dict(n=len(rows))
    values = {}
    for key in ('ellipse','outline'):
        values[key] = np.array([r[key]['perimeter'] for r in rows])-held
        counts = {k: sum(r[key][k] for r in rows) for k in rows[0][key] if k!='perimeter'}
        out[key] = dict(**counts, **shape.errors(values[key].tolist()),
                        meanAbsolute=round(float(abs(values[key]).mean()),2))
    delta = abs(values['outline'])-abs(values['ellipse'])
    out.update(closer=int((delta < -1e-7).sum()), further=int((delta > 1e-7).sum()))
    for key in ('long','short','switch'):
        out[key] = dict(added=sum(r['outline'][key] and not r['ellipse'][key] for r in rows),
                        cleared=sum(r['ellipse'][key] and not r['outline'][key] for r in rows))
    return out


def report():
    before = hashes()
    tasks, held = shape.inputs()
    parts = groups(tasks, held)
    old = json.loads((ROOT/'project/head-shape.json').read_bytes())
    result = dict(sources=before, powers=POWERS, folds={})
    all_rows = []
    for label, (test, truth) in parts.items():
        other, = set(parts)-{label}
        choice = fit(*parts[other])
        fold = result['folds'][label] = dict(train=other, **choice)
        payload = [dict(task=t, power=choice['power']) for t in test]
        with ThreadPoolExecutor(max_workers=5) as pool:
            batches = pool.map(batch, [payload[i:i+200] for i in range(0, len(test), 200)])
            rows = [r for group in batches for r in group]
        for n in shape.GRIDS:
            for key, power in [('ellipse',2), ('outline',choice['power'])]:
                np.testing.assert_allclose(perimeters(test, power, int(n)), [r[n][key]['perimeter'] for r in rows],
                                           rtol=0, atol=1e-7)
            fold[n] = summarize([r[n] for r in rows], truth)
        all_rows.extend(rows)
    for n in shape.GRIDS:
        row = result[n] = summarize([r[n] for r in all_rows], held)
        ref = old[n]['linked']
        baseline = {**ref, **ref['circumferenceMm']}
        if any(row['ellipse'][k] != baseline[k] for k in ('long','short','longHead','switch','medianAbsolute','p90Absolute')):
            raise ValueError('Ellipse control changed')
    result['gridChanges'] = {k: sum(r['28']['outline'][k]!=r['56']['outline'][k] for r in all_rows)
                             for k in ('long','short','switch')}
    if before != hashes():
        raise ValueError('Changed sources')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new destination')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(result, indent=2, allow_nan=False), file=dest)
