"""Compare a frozen standing choice with both fixed methods on paired survey drawings."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import panel_range as prior, path_run as survey

ROOT, read, require = prior.ROOT, prior.read, prior.require
study, ends, waist = prior.study, prior.ends, prior.waist
OUTPUT = 'project/panel-pilot.json'
JS = 'scripts/panel_pilot.js'
EPS = 1e-6
SEED = 'ODM-414:'
SIZE = 64


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed entry comparison')
    files = [JS,'scripts/panel_pilot.py',prior.OUTPUT,'scripts/path_run.py','scripts/rig_profiles.py',
             'scripts/fit_study.py','scripts/path_menu.js','scripts/path_axis.js','project/rig-profiles.json']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def indices(n):
    require(n>=SIZE,'Incomplete sample')
    return sorted(range(n),key=lambda i:sha256(f'{SEED}{i}'.encode()).digest())[:SIZE]


def choose(uniform,separate):
    return 'separate' if uniform-separate>EPS else 'uniform'


def measure(tasks,frames):
    payload = json.dumps(dict(tasks=tasks,runs=frames),allow_nan=False)
    return json.loads(subprocess.check_output(['node',JS],input=payload,cwd=ROOT,text=True,timeout=600))


def scale(base,width,length):
    origin = base[:,2:3]
    unit = base[:,42:43]-origin
    unit /= np.linalg.norm(unit,axis=2,keepdims=True)
    delta = base-origin
    return origin+width*delta+(length-width)*np.sum(delta*unit,axis=2,keepdims=True)*unit


def prepare(base,ref,edges,along,row):
    # No replay observations are inputs to either resize or the final choice.
    standing, original = np.array(row['standing']), np.array(row['original'])
    def ratios(points):
        return np.linalg.norm(points[:,edges[:,0]]-points[:,edges[:,1]],axis=2).ravel()/ref
    np.testing.assert_allclose(ratios(original),standing,atol=1e-10,rtol=0)
    single = (min(standing)+max(standing))/2
    pairs = dict(uniform=(single,single),separate=study.choose(along,standing))
    targets, upright = {}, {}
    for kind,(width,length) in pairs.items():
        resized = scale(base,width,length)
        np.testing.assert_allclose(ratios(resized),np.sqrt((1-along)*width**2+along*length**2),
                                   atol=1e-10,rtol=0)
        fixed = np.array([waist.join(ends.place(p,q),q) for p,q in zip(resized,original,strict=True)])
        for p,q in zip(fixed,original,strict=True):
            waist.fold_check(p,q)
        targets[kind] = ratios(fixed)
        upright[kind] = float(100*max(abs(standing/targets[kind]-1)))
    return targets,upright,choose(**upright)


def batch(tasks,frames,along):
    data = measure(tasks,frames)
    require(len(data['rows'])==len(tasks),'Changed batch size')
    base,ref,edges = [np.array(data[k]) for k in ('base','ref','edges')]
    rows = []
    for row in data['rows']:
        if 'failed' in row:
            rows.append(row)
            continue
        try:
            targets,upright,pick = prepare(base,ref,edges,along,row)
        except ValueError as exc:
            if str(exc) not in ('Reversed or edge-on projected triangle','Unresolved projected boundary',
                                'Degenerate triangle','Unresolved scale fit','Unbalanced extrema'):
                raise
            rows.append(dict(failed=str(exc)))
            continue
        scores = {k:[study.score(t,row['standing'],m)['moving'] for m in row['moving']]
                  for k,t in targets.items()}
        rows.append(dict(upright=upright,pick=pick,**scores))
    return rows


def summarize(rows):
    ok = [r for r in rows if 'failed' not in r]
    require(len(ok)>0,'No paired comparisons')
    a,b = [np.array([r[k] for r in ok]) for k in ends.KINDS]
    picked = np.array([r['pick']=='separate' for r in ok])
    values = dict(uniform=a,separate=b,upright=np.where(picked[:,None],b,a))
    best = np.minimum(a,b)
    def stats(x,y):
        loss = x-y
        return dict(meanPeak=float(x.mean()),worstPeak=float(x.max()),meanLoss=float(loss.mean()),
                    worstLoss=float(loss.max()),misses=int((loss>EPS).sum()),
                    ever=int(np.any(loss>EPS,axis=1).sum()))
    def versus(fixed):
        delta = values['upright']-fixed
        worst = delta.max(axis=1)
        return dict(meanChange=float(delta.mean()),bestChange=float(delta.min()),
                    worstChange=float(delta.max()),worseOnAny=int((worst>EPS).sum()),
                    betterOnAll=int((worst< -EPS).sum()),medianWorstChange=float(np.median(worst)))
    changed = (np.any(a-b>EPS,axis=1)&np.any(b-a>EPS,axis=1))
    return dict(total=len(rows),paired=len(ok),failures=dict(Counter(r['failed'] for r in rows if 'failed' in r)),
                pickedSeparate=int(picked.sum()),changedWinner=int(changed.sum()),
                versus={k:versus(values[k]) for k in ends.KINDS},
                comparisons={k:stats(v,best) for k,v in values.items()},
                cases=[{k:stats(v[:,i:i+1],best[:,i:i+1]) for k,v in values.items()} for i in range(a.shape[1])])


def report():
    pin = sources()
    runs = [r for r in read(prior.OUTPUT)['runs'] if r['dt']==.00025]
    frames = [prior.project(r)[0] for r in runs]
    along = np.array(study.js('{"choices":[]}')['along'])
    controls = read('project/rig-profiles.json')['profiles']
    checked = batch(controls,frames,along)
    require(len(checked)==13 and len(runs)==4,'Changed controls')
    for i,r in enumerate(checked):
        for j,run in enumerate(runs):
            old = run['drawings'][i]
            require(old['id']==controls[i]['id'] and 'failed' not in r,'Drawing control failed')
            for k in ends.KINDS:
                require(abs(r[k][j]-old[k]['moving'])<1e-7 and
                        abs(r['upright'][k]-old[k]['upright'])<1e-7,'Changed control scores')
    population = survey.survey()
    selected = [{k:population[i][k] for k in survey.rig.MM} for i in indices(len(population))]
    with ThreadPoolExecutor(max_workers=5) as pool:
        chunks = pool.map(lambda i:batch(selected[i:i+4],frames,along),range(0,SIZE,4))
        rows = [row for group in chunks for row in group]
    require(len(rows)==SIZE and pin==sources(),'Incomplete pilot or changed inputs')
    return dict(sources=pin,seed=SEED,eligible=len(population),controls=len(checked),tieEps=EPS,
                motions=[dict(kg=r['kg'],profile=r['profile']) for r in runs],gearKg=30,
                pilot=summarize(rows),fitVerified=None,materialStrain=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
