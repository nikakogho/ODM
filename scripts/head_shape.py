"""Paired head dimensions and independent torso changes. Keep circumference out of all geometry."""
import argparse
import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import median
import subprocess
from urllib.request import urlopen
from scripts import head_height as height

ROOT, rig = height.ROOT, height.rig
JS = Path(__file__).with_suffix('.js')
GRIDS = ('28', '56')


def hashes():
    names = ('desk/head-shape.js', 'scripts/head_shape.js', 'scripts/head_shape.py', 'project/head-height.json')
    return {**height.hashes(), **{n: sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def inputs():
    study = rig.fit_study
    profiles, tasks, held = [], [], []
    for label, (n, digest) in study.FILES.items():
        url = f"{study.MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with urlopen(url, timeout=30) as source:
            raw = source.read()
        study.read_file(raw, n, digest)
        for r in csv.DictReader(io.StringIO(raw.decode('latin-1'))):
            if not 600 <= int(r['weightkg']) <= 1200:
                continue
            p = rig.measure(r)
            profiles.append(p)
            w = int(r['waistheightomphalion'])
            held.append(int(r['headcircumference']))
            tasks.append(dict(profile={k: p[k] for k in rig.MM}, vertical=int(r['cervicaleheight'])-w,
                              crown=p['stature']-w, breadth=int(r['headbreadth']), length=int(r['headlength'])))
    if min(held) <= 0 or rig.report(profiles) != json.loads((ROOT/'project/rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    return tasks, held


def batch(tasks):
    proc = subprocess.run(['node', str(JS)], input=json.dumps(tasks, allow_nan=False), text=True,
                          capture_output=True, timeout=240, check=True)
    data = json.loads(proc.stdout)
    if len(data) != len(tasks):
        raise ValueError('Incomplete study')
    return data


def screen(tasks):
    with ThreadPoolExecutor(max_workers=5) as pool:
        chunks = [tasks[i:i+150] for i in range(0, len(tasks), 150)]
        return [r for batch_rows in pool.map(batch, chunks) for r in batch_rows]


def errors(values):
    absolute = sorted(map(abs, values))
    return dict(medianSigned=round(median(values), 2), medianAbsolute=round(median(absolute), 2),
                p90Absolute=round(absolute[(9*len(values)-1)//10], 2))


def summary(rows, tasks, held):
    out = {}
    for key in rows[0]:
        cases = [r[key] for r in rows]
        values = [r['perimeter']-c for r, c in zip(cases, held, strict=True)]
        reference = [r['vertical']['perimeter']-c for r, c in zip(rows, held, strict=True)]
        crown = [r['crown']-p['crown'] for r, p in zip(cases, tasks, strict=True)]
        if key != 'vertical' and max(map(abs, crown)) > 1e-7:
            raise ValueError('Crown mismatch')
        counts = {k: sum(r[k] for r in cases) for k in cases[0] if k not in ('perimeter','crown')}
        paired = {}
        for k in ('long','any','overlap','crosses','switch','order'):
            paired[k] = dict(added=sum(r[key][k] and not r['vertical'][k] for r in rows),
                             cleared=sum(r['vertical'][k] and not r[key][k] for r in rows))
        better = sum(abs(v)<abs(w)-1e-7 for v, w in zip(values, reference, strict=True))
        worse = sum(abs(v)>abs(w)+1e-7 for v, w in zip(values, reference, strict=True))
        out[key] = dict(**counts, againstVertical=paired, circumferenceMm=errors(values), crownMm=errors(crown),
                        closer=better, further=worse)
    return out


def report():
    before = hashes()
    tasks, held = inputs()
    rows = screen(tasks)
    old = json.loads((ROOT/'project/head-height.json').read_bytes())
    result = dict(sources=before, n=len(rows))
    for n in GRIDS:
        table = result[n] = summary([r[n] for r in rows], tasks, held)
        a, b = table['vertical'], old[n]['vertical']
        if (len(rows), a['crosses'], a['long'], a['short'], a['neckOrder'], a['crownMm']['medianAbsolute']) != (
                old['n'], b['trunk'], b['long'], b['short'], b['inverted'], old['medianAbsoluteCrownErrorMm']['vertical']):
            raise ValueError('Vertical control changed')
    result['gridChanges'] = {key: {flag: sum(r['28'][key][flag] != r['56'][key][flag] for r in rows)
        for flag in ('crosses','overlap','long','any','switch')} for key in rows[0]['28']}
    if hashes() != before:
        raise ValueError('Changed inputs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(result, indent=2, allow_nan=False), file=dest)
