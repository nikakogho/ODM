"""Paired virtual leg comparisons with fixed body geometry and multiple direction estimates."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
from scripts import hip_origin as hip

ROOT, JS = hip.ROOT, Path(__file__).with_suffix('.js')
GRIDS = ('28','56')
LEVELS = dict(original='current',lower='quarterMatched',lowest='halfMatched')


def hashes():
    names = ('scripts/hip_replay.js','scripts/hip_replay.py','desk/leg-audit.js',
             'project/hip-origin.json','project/leg-drop.json')
    return {**hip.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def frames():
    data = hip.inputs()
    schedule, old = hip.replay.sample()
    results = []
    for clip,(test,counts) in data.items():
        other, = set(data)-{clip}
        if counts!=schedule[clip]:
            raise ValueError('Changed clock')
        v = hip.rig.features(test)[0]
        runs = {}
        fits = {s:hip.centres(data[other][0],s) for s in hip.SIDES}
        for k in hip.METHODS:
            a = v.copy()
            for j,s in enumerate(hip.SIDES):
                base = hip.origin(test,s,k,fits[s])
                a[:,4+4*j] = hip.rig.unit(test[s+'KNE']-base)
            runs[k] = [hip.replay.pose(f) for f in a]
        results.extend((clip, {k:r[i] for k,r in runs.items()}) for i in range(len(v)))
    if [(c,v['waist']) for c,v in results]!=[(c,q) for c,_,q in old]:
        raise ValueError('Original poses changed')
    return results


def batch(items):
    job = subprocess.run(['node',str(JS)],input=json.dumps([v for _,v in items],allow_nan=False),
                         text=True,capture_output=True,check=True,timeout=240)
    rows = json.loads(job.stdout)
    if len(rows)!=13*len(items):
        raise ValueError('Incomplete rows')
    return [(items[i//13][0],row) for i,row in enumerate(rows)]


def paired(a,b):
    return dict(added=sum(y and not x for x,y in zip(a,b,strict=True)),
                cleared=sum(x and not y for x,y in zip(a,b,strict=True)))


def summary(rows):
    out = dict(n=len(rows))
    for k in hip.METHODS:
        group = out[k] = {}
        for level in LEVELS:
            values = [r[k][level] for r in rows]
            totals = {key:sum(v[key] for v in values) for key in values[0]}
            before = [r[k]['lower']['any'] for r in rows]
            baseline = [r['waist'][level]['any'] for r in rows]
            after = [v['any'] for v in values]
            group[level] = dict(**totals,vsLower=paired(before,after),vsWaist=paired(baseline,after))
    out['agreement'] = {}
    for level in LEVELS:
        def flags(key):
            cases = [[r[k][level][key] for k in hip.METHODS] for r in rows]
            return dict(every=sum(map(all,cases)),some=sum(map(any,cases)))
        out['agreement'][level] = {k:flags(k) for k in ('any','alone','bands','pelvis','thighs')}
    return out


def verify(table,ref):
    for level,key in LEVELS.items():
        current = table['waist'][level]
        for new,old in [('body','bandBody'),('bands','opposite'),('pelvis','pelvis')]:
            if current[new]!=ref[key][old]['total']:
                raise ValueError('Changed control '+new)


def report():
    before = hashes()
    samples = frames()
    old = json.loads((ROOT/'project/leg-drop.json').read_bytes())
    with ThreadPoolExecutor(max_workers=6) as pool:
        groups = pool.map(batch,[samples[i:i+12] for i in range(0,len(samples),12)])
        rows = [r for group in groups for r in group]
    out = dict(sources=before,n=len(rows))
    for n in GRIDS:
        clips = {c:summary([r[n] for label,r in rows if label==c]) for c in old['byClip']}
        out[n] = dict(pooled=summary([r[n] for _,r in rows]),byClip=clips)
    verify(out['28']['pooled'],old['sampled'])
    for c,ref in old['byClip'].items():
        verify(out['28']['byClip'][c],ref)
    out['grid'] = {k:{h:paired([r['28'][k][h]['any'] for _,r in rows],[r['56'][k][h]['any'] for _,r in rows])
                       for h in LEVELS} for k in hip.METHODS}
    if hashes()!=before:
        raise ValueError('Changed sources')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
