"""Compare the three storage drawings with the earlier fixed-setting fit and balance screen."""
from hashlib import sha256
import json
import subprocess

from scripts import nine_turn_joint as joint, nine_offset_guard as guard

ROOT,read,require = joint.ROOT,joint.read,joint.require
OUTPUT = 'project/nine-fit-audit.json'


def sources():
    pin = {}
    for study in (joint,guard):
        prior = study.sources()
        require(prior==read(study.OUTPUT)['sources'],'Changed evidence '+study.OUTPUT)
        for k,v in prior.items():
            require(pin.setdefault(k,v)==v,'Conflicting source '+k)
    for k in (joint.OUTPUT,guard.OUTPUT,'scripts/nine_fit_audit.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    trial = joint.pair.cases
    ref = read(guard.OUTPUT)
    tall, = [r for r in ref['rows'] if r['shape']=='tall']
    events = tall['rows'][0]['events']
    require(events==tall['rows'][1]['events'] and len(events)==7,'Unmatched collisions')
    keys = [(h['clip'],h['frame']) for h in events]
    frames = [r for r in guard.prior.records() if (r['clip'],r['frame']) in keys]
    require([(r['clip'],r['frame']) for r in frames]==keys,'Different frame order')
    args = guard.inputs(frames)
    del args['tests']
    left,right = trial.scheduled()
    step, = [p for p in read('project/rig-poses.json')['poses'] if p['id']=='right-step']
    args['turns'] = [step,*[r['pose'] for r in left+right],*args['turns']]
    require(len(args['turns'])==57 and guard.WORKER.startswith(trial.curve)
            and args['layout']==trial.prior.rows.geometry('LBD',10),'Different pose or geometry selection')
    sample = trial.prior.sample()
    require(len(sample)==128,'Different population')
    dims = list(sample[0]['profile'])
    require(len(dims)==13,'Missing drawing dimensions')
    result = json.loads(subprocess.check_output(['node','-e',trial.WORKER],input=json.dumps(args,allow_nan=False),
                                                cwd=ROOT,text=True,timeout=180))
    matched = [dict(profile=p,planeMm=r['plane']) for p,r in zip(args['tasks'],result,strict=True)]
    static = joint.earlier.intervals(matched)
    rows = []
    for i,(p,r) in enumerate(zip(args['tasks'],result,strict=True)):
        same = sum(all(s['profile'][k]==p[k] for k in dims) for s in sample)
        count = dict(shape=p['id'],surveyMatches=same,planeMm=r['plane'],
                     minimumKg={k:static[k,'base'][i] for k in ('nominal','allowance','both')},checks=[])
        for mesh in ('28','56'):
            require(len(r[mesh])==58,'Incomplete replay')
            conflicts = []
            for index,variants in enumerate(r[mesh]):
                v = variants[trial.VARIANTS.index('right')]
                labels = sorted(joint.pair.select(v))
                if labels or v['hits']:
                    conflicts.append(dict(index=index,harness=labels,equipment=v['hits']))
            count['checks'].append(dict(mesh=int(mesh),poses=len(r[mesh]),conflicts=conflicts))
        rows.append(count)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,dimensions=dims,drawings=len(sample),originalPoses=51,extraFrames=keys,rows=rows,
                variant='right',stepMm=10,storageIncluded=False,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),allow_nan=False,indent=2)+'\n',encoding='utf8',newline='\n')
