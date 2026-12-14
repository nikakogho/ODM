"""Compare alternate head origins on the same pinned records. Save paired counts only."""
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
from scripts import choice_survey as survey

JS = Path(__file__).with_suffix('.js')
ROOT = survey.survey.ROOT
rig = survey.survey.coverage.rig


def hashes():
    names = ('scripts/head_height.py', 'scripts/head_height.js', 'project/choice-survey.json')
    return {**survey.hashes(), **{n: sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def inputs():
    study = rig.fit_study
    profiles, tasks = [], []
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
            vertical, crown = int(r['cervicaleheight'])-w, p['stature']-w
            if not 0 < vertical < crown:
                raise ValueError('Unexpected landmark order')
            tasks.append(dict(profile={k: p[k] for k in rig.MM}, vertical=vertical, crown=crown))
    if rig.report(profiles) != json.loads((ROOT/'project/rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    return tasks


def batch(tasks):
    proc = subprocess.run(['node', str(JS)], input=json.dumps(tasks, allow_nan=False), text=True,
                          capture_output=True, timeout=240, check=True)
    rows = json.loads(proc.stdout)
    if len(rows) != len(tasks):
        raise ValueError('Incomplete screen')
    return rows


def summary(rows):
    out = {}
    for key in ('original','vertical','crown'):
        items = [r[key] for r in rows]
        result = out[key] = {k: sum(r[k] for r in items) for k in items[0]}
        for flag in ('trunk','long','short','inverted','switch'):
            result[flag+'WithTrunk'] = sum(r[flag] and r['trunk'] for r in items)
            result[flag+'Added'] = sum(r[key][flag] and not r['original'][flag] for r in rows)
            result[flag+'Cleared'] = sum(not r[key][flag] and r['original'][flag] for r in rows)
            result[flag+'InOriginalSwitch'] = sum(r[key][flag] and r['original']['switch'] for r in rows)
    return out


def report():
    before, tasks = hashes(), inputs()
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = pool.map(batch, [tasks[i:i+180] for i in range(0, len(tasks), 180)])
        rows = [r for group in parts for r in group]
    old = json.loads((ROOT/'project/choice-survey.json').read_bytes())
    result = dict(sources=before, n=len(rows))
    for n in survey.motion.GRIDS:
        current = result[n] = summary([r[n] for r in rows])
        a, b = current['original'], old[n]['byStep']
        if (result['n'], a['short'], a['long'], a['switch']) != (old['n'], b[0], b[-1], b[-1]-b[0]):
            raise ValueError('Changed standing results')
    result['medianAbsoluteCrownErrorMm'] = {key: round(median(abs(t[key]+91*t['profile']['stature']/640-t['crown'])
        for t in (dict(r, original=r['profile']['torso']) for r in tasks)), 2) for key in ('original','vertical')}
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
