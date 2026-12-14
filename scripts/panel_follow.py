"""Test partial and complete translation of the larger pair with the back panel fit."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
from scripts import follow_trials as run

ROOT = run.ROOT
KEYS = ('turn','half','follow')
GAPS = (0,11,16,28)
rise = run.prior.rise


def hashes():
    return {**run.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/panel_follow.py','project/pack-tilt.json')}}


def stats(values):
    a = np.asarray(values)
    if not np.isfinite(a).all():
        raise ValueError('Invalid displacement')
    return dict(zip(('min','median','p95','max'),np.percentile(a,[0,50,95,100]).round(5).tolist(),strict=True))


def motion(rows):
    d = np.asarray([v['delta'] for v in rows],dtype=float)
    if d.shape!=(len(rows),3) or not np.isfinite(d).all():
        raise ValueError('Invalid translation')
    residuals = np.asarray([[v[k]['rms'] for k in KEYS] for v in rows],dtype=float)
    # Fixed rotation and linear translation imply the squared midpoint identity.
    squared = residuals**2
    if not np.allclose(squared[:,1],(squared[:,0]+squared[:,2])/2-np.sum(d*d,axis=1)/4,atol=1e-6,rtol=0):
        raise ValueError('Mismatched frames')
    return dict(n=len(rows),right=stats(d[:,0]),up=stats(d[:,1]),forward=stats(d[:,2]),
                norm=stats(np.linalg.norm(d,axis=1)),outside5=int(np.sum(np.max(np.abs(d),axis=1)>5)),
                residualMm={key:stats(residuals[:,j]) for j,key in enumerate(KEYS)},
                better=int(np.sum(residuals[:,2]<residuals[:,0]-1e-7)),
                worse=int(np.sum(residuals[:,2]>residuals[:,0]+1e-7)))


def summarize_groups(groups):
    result = {}
    for key in KEYS:
        rows = [[v for item in draw for v in item[key]['hits']] for draw in zip(*groups,strict=True)]
        nonempty = [v for v in rows if v]
        if any(not np.isfinite([a,b]).all() or a>=b or b<=0 or a>=rise.LIMIT
               for row in nonempty for _,a,b in row):
            raise ValueError('Invalid interval')
        peak = max((h for row in nonempty for _,_,h in row),default=0)
        result[key] = dict(cases={str(g):rise.measure(nonempty,g) for g in GAPS},
             laterOnset=sum(any(l>=0 for _,l,_ in row) for row in nonempty),
             lastMm=round(peak,6) if peak<=rise.LIMIT else None)
    return result


def summarize(data):
    (before,tags,recorded),(after,grids) = data
    if before!=run.hashes() or before!=after or set(grids)!={'28','56'} or set(recorded)!=set(grids):
        raise ValueError('Sources changed')
    study = json.loads((ROOT/'project/pack-tilt.json').read_bytes())
    if study['sources']!=run.pack_tilt.hashes() or study['comparison']['bound']['firstMm']!=28:
        raise ValueError('Different comparison')
    prior = run.pack_tilt.read_control()
    result = dict(sources=hashes(),recorded={},survey={})
    if len(tags)!=667*13 or sum(i%12==0 for c,i in tags)!=8606:
        raise ValueError('Changed schedule')
    for n,group in recorded.items():
        scheduled = [r for (_,i),r in zip(tags,group,strict=True) if i%12==0]
        challenge = [r for (_,i),r in zip(tags,group,strict=True) if i%12]
        entry = result['recorded'][n] = dict(schedule=motion(scheduled),added=motion(challenge),
             sample=summarize_groups([scheduled]),extra=summarize_groups([challenge]))
        if entry['sample']['turn']['cases']['0']['any'] or entry['extra']['turn']['cases']['0']!=prior[
                'recorded'][n]['pivot']['cases']['0']:
            raise ValueError('Replay mismatch')
    poses = json.loads((ROOT/'project/pack-challenge.json').read_bytes())['poses']
    expected = set(poses)|set(rise.run.SURVEY)
    if any(set(g)!=expected or any(len(v)!=5428 for v in g.values()) for g in grids.values()):
        raise ValueError('Missing survey poses')
    for label,keys in run.pack_tilt.trials.pack_rear.adjust.variants(grids['28']).items():
        group = [grid[k] for grid in grids.values() for k in keys]
        cases = summarize_groups(group)
        if cases['turn']['cases']['0']!=prior['survey'][label]['byMotion']['pivot']['cases']['0']:
            raise ValueError('Survey mismatch')
        result['survey'][label] = cases
    return result


def report():
    before = hashes()
    result = summarize((run.compute(),run.survey()))
    if before!=hashes():
        raise ValueError('Changed inputs')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
