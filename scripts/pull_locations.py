"""Fixed virtual force point comparisons. No prediction of startup or support clearance."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import pull_occupancy as prior

ROOT,READ = prior.ROOT,prior.READ
JS = 'scripts/pull_locations.js'
OUTPUT = 'project/pull-locations.json'
RISES = [0,150,300,450,600,750]
WIDTHS = [-100,0,100,200,300]
GRID = list(product(RISES,WIDTHS))


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed point screen')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [prior.OUTPUT,JS,'scripts/pull_locations.py','project/rear-start.json']}


def positions(c,kg):
    ref = READ('project/rear-start.json')
    control, = [r for r in ref['rows'] if r['kg']==int(kg) and r['riseMm']==300 and r['rearMm']==0]
    original, = [r for r in ref['rows'] if r['kg']==int(kg) and r['riseMm']==r['rearMm']==0]
    centre = np.mean(original['eyeM'],axis=0)
    com = 1000*(np.array(original['comM'])-centre)
    high = np.array(c['high'])
    ends = np.array(c['anchors'])
    np.testing.assert_allclose(ends,1000*(np.array(control['ends'])-centre),atol=1e-7,rtol=0)
    direction = (ends-high)/(ends-high)[:,1:2]
    options = []
    for rise,width in GRID:
        points = high+(rise-300)*direction+np.array([[-width,0,0],[width,0,0]])
        ray = ends-points
        if min(ray[:,1])<=0 or not points[0,0]<0<points[1,0]:
            raise ValueError('Invalid layout')
        force = .5*control['weightN']*ray/ray[:,1:2]
        moment = np.cross((points-com)*.001,force).sum(0)
        target = control['static']
        np.testing.assert_allclose(force.sum(0),[0,control['weightN'],target['normalN']],atol=1e-7,rtol=0)
        np.testing.assert_allclose(moment,[target['pitchNm'],0,0],atol=1e-7,rtol=0)
        options.append(dict(rise=rise,out=width,points=points.tolist(),
                            spanMm=round(float(np.linalg.norm(points[1]-points[0])),2)))
    return options


def summarize(data,k,kg,options,n):
    rows = []
    for i,p in enumerate(options):
        values = [v[k*len(options)+i] for v in data.values()]
        def count(key):
            return np.sum([v[key] for v in values],axis=0).tolist()
        rows.append(dict(rise=p['rise'],out=p['out'],spanMm=p['spanMm'],hits=count('hits'),
                         within10=count('within10'),within30=count('within30'),
                         minimumMm=round(min(v['minimum'] for v in values),4),
                         byModel=count('modes'),allModels=count('all'),clips=count('clips'),
                         byProfile=[v['hits'] for v in values]))
    r = rows[GRID.index((300,0))]
    old = READ(prior.OUTPUT)['cases'][kg]
    if n==32 and (r['byProfile']!=old['byProfile'] or r['byModel']!=old['byModel'] or
                  r['minimumMm']!=old['worstMm'] or r['within10']!=old['probes'][2]['total'] or
                  r['within30']!=old['probes'][4]['total']):
        raise ValueError('Control did not reproduce')
    return rows


def report(original,raised,resolution):
    identity = sources()
    rows,times,standing = prior.sample(original,raised)
    clips = sorted({t[0] for t in times})
    if len(clips)!=2:
        raise ValueError('Unexpected recording count')
    for r,t in zip(rows,times,strict=True):
        r['clip'] = clips.index(t[0])
    options = {kg:positions(c,kg) for kg,c in standing.items()}
    payload = dict(resolution=resolution,rows=rows,positions=[p['points'] for v in options.values() for p in v])
    data = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                      input=json.dumps(payload,allow_nan=False)))
    cases = {kg:summarize(data,k,kg,v,resolution) for k,(kg,v) in enumerate(options.items())}
    if sources()!=identity or len(data)!=13 or len(times)!=7768:
        raise ValueError('Changed inputs')
    return dict(sources=identity,resolution=resolution,clips=clips,scenes=len(times)*len(data),cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    parser.add_argument('--resolution',type=int,default=32,choices=[32,64])
    args = parser.parse_args()
    result = report(args.original,args.raised,args.resolution)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
