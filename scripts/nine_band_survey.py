"""Transfer the three existing height presets, unchanged, to the earlier 128 drawings."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_band_adjust as adjust, nine_fit_audit as audit

ROOT,read,require = audit.ROOT,audit.read,audit.require
OUTPUT = 'project/nine-band-survey.json'
PRESETS = ('short','middle','tall')
WORKER = audit.guard.WORKER.split('function run(p){')[0]+(
    ROOT/'scripts/nine_band_survey.js').read_text(encoding='utf8')


def draw():
    trial = audit.joint.pair.cases
    keys = [tuple(key) for key in read(audit.OUTPUT)['extraFrames']]
    extra = [v for v in audit.guard.prior.records() if (v['clip'],v['frame']) in keys]
    require([(v['clip'],v['frame']) for v in extra]==keys,'Lost collision frames')
    data = audit.guard.inputs(extra)
    refs = data.pop('tasks')
    old = data.pop('tests')['pair']
    a,b = trial.scheduled()
    step, = [v for v in read('project/rig-poses.json')['poses'] if v['id']=='right-step']
    data['turns'] = [None,step,*[v['pose'] for v in a+b],*data['turns']]
    sample = trial.prior.sample()
    require(len(data['turns'])==58 and len(sample)==128,'Changed sample')
    presets = read(adjust.OUTPUT)['chosen']
    require(tuple(presets)==PRESETS,'Different presets')
    return data,refs,old,presets,[r['profile'] for r in sample]


def batches():
    data,refs,old,presets,profiles = draw()
    yield 'controls',dict(data,tasks=refs,tests={**presets,'original':old})
    for i in (0,64):
        yield str(i),dict(data,tasks=profiles[i:i+64],tests=presets)


def baseline(args):
    return dict(tasks=args['tasks'],turns=args['turns'][51:],layout=args['layout'])


def generate(folder,extra_only=False):
    if not extra_only:
        folder.mkdir()
    def one(batch):
        name,data = batch
        studies = [] if extra_only else [(name,data,WORKER)]
        if name!='controls':
            studies.append(('base-'+name,baseline(data),audit.joint.pair.cases.WORKER))
        for label,args,worker in studies:
            rows = json.loads(subprocess.check_output(['node','-e',worker],cwd=ROOT,
                              input=json.dumps(args,allow_nan=False),text=True,timeout=210))
            with (folder/(label+'.json')).open('x',encoding='utf8',newline='\n') as fp:
                json.dump(dict(worker=sha256(worker.encode()).hexdigest(),
                               inputs=audit.guard.prior.base.transfer.digest(args),rows=rows),fp,allow_nan=False)
            print(label,len(rows),flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(one,batches()))


def sources():
    pin = {}
    for study in (adjust,audit):
        src = study.sources()
        require(src==read(study.OUTPUT)['sources'],'Changed evidence '+study.OUTPUT)
        for k,v in src.items():
            require(pin.setdefault(k,v)==v,'Changed input')
    for k in (adjust.OUTPUT,audit.OUTPUT,'scripts/nine_band_survey.js','scripts/nine_band_survey.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def nearest(stature,reference):
    return min(PRESETS,key=lambda k:abs(stature-reference[k]))


def summary(rows):
    def counts(scope):
        return dict(drawings=len(scope),oracle=sum(bool(r['clear']) for r in scope),
                    nearest=sum(r['nearest'] in r['clear'] for r in scope),
                    **{k:sum(k in r['clear'] for r in scope) for k in PRESETS})
    return dict(all=counts(rows),prior=counts([r for r in rows if r['priorClear']]))


def baseline_hits(folder,name,args,original):
    trial = audit.joint.pair.cases
    sheet = json.loads((folder/('base-'+name+'.json')).read_bytes())
    require(sheet['worker']==sha256(trial.WORKER.encode()).hexdigest()
            and sheet['inputs']==audit.guard.prior.base.transfer.digest(baseline(args)),'Changed extra frames')
    bad = {}
    k = trial.VARIANTS.index('right')
    for j,(item,prev) in enumerate(zip(sheet['rows'],original,strict=True)):
        labels = set()
        require(item['plane']==prev['plane'],'Changed equipment')
        for mesh in ('28','56'):
            require(len(item[mesh])==8 and item[mesh][0]==prev[mesh][0],'Changed standing pose')
            for poses in item[mesh][1:]:
                labels.update(audit.joint.pair.select(poses[k]))
                labels.update(poses[k]['hits'])
        if labels:
            bad[int(name)+j] = sorted(labels)
    return bad


def report(folder,turns):
    pin = sources()
    sample,masks = audit.joint.pair.masks(turns)
    tables = audit.joint.earlier.intervals(sample)
    gear,harness = masks['all','right']
    cleared = {i for i,t in enumerate(tables['both','base']) if t==60 and i not in gear|harness}
    require([len(cleared&set(range(i,i+64))) for i in (0,64)]==[53,55],'Lost prior fit controls')
    original,_ = audit.joint.pair.load(turns)
    rows,controls,extra = [],[],{}
    for name,args in batches():
        if name!='controls':
            extra.update(baseline_hits(folder,name,args,original[int(name):int(name)+64]))
        batch = json.loads((folder/(name+'.json')).read_bytes())
        require(batch['worker']==sha256(WORKER.encode()).hexdigest()
                and batch['inputs']==audit.guard.prior.base.transfer.digest(args),'Changed overlay')
        for p,r in zip(args['tasks'],batch['rows'],strict=True):
            require(p['stature']==r['stature'] and r['poses']==58 and
                    set(r['events'])==set(args['tests']),'Missing comparison')
            if name=='controls':
                ref, = [s for s in read(audit.OUTPUT)['rows'] if s['shape']==p['id']]
                require(ref['planeMm']==r['plane'] and ref['surveyMatches']==0,'Changed drawing')
                expected = [[j,n,'L','harness','L thigh band'] for j in range(51,58)
                            for n in (28,56)] if p['id']=='tall' else []
                require(r['events']['original']==expected and not r['events'][p['id']],'Lost controls')
                controls.append(r)
            else:
                entry = sample[len(rows)]
                require(p==entry['profile'] and r['plane']==entry['planeMm'],'Different drawing')
                rows.append(r)
    require(len(rows)==128 and len(controls)==3,'Incomplete results')
    reference = dict(zip(PRESETS,[r['stature'] for r in controls],strict=True))
    # Fix the nearest rule from the three synthetic statures without consulting any hit record.
    for i,r in enumerate(rows):
        r.update(priorClear=i in cleared,nearest=nearest(r['stature'],reference))
    def select(r,mesh=None,stop=58):
        return [k for k in PRESETS if not any(idx<stop and (mesh is None or n in (0,mesh))
                                         for idx,n,*_ in r['events'][k])]
    for r in rows:
        r['clear'] = select(r)
    histogram = Counter((r['priorClear'],r['nearest'],tuple(r['clear'])) for r in rows)
    public = [dict(priorClear=prior,nearest=choice,clear=list(clear),count=count)
              for (prior,choice,clear),count in sorted(histogram.items())]
    misses = {}
    for k in PRESETS:
        reasons = Counter()
        frameIds = Counter()
        for r in rows:
            reasons.update({kind+' / '+str(name) for _,_,_,kind,name in r['events'][k]})
            frameIds.update({idx for idx,*_ in r['events'][k]})
        misses[k] = dict(reasons=dict(sorted(reasons.items())),poses=dict(sorted(frameIds.items())))
    prior = summary([dict(r,clear=select(r,stop=51)) for r in rows])
    meshes = {str(n):summary([dict(r,clear=select(r,n)) for r in rows]) for n in (28,56)}
    kept = [r for i,r in enumerate(rows) if i not in extra]
    added = dict(affected=len(extra),lostFromPrior=len(cleared&set(extra)),
                 labels=dict(sorted(Counter(k for v in extra.values() for k in v).items())),
                 afterBaseline=summary(kept)['prior'])
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,referenceStatures=reference,poses=58,controls=controls,rows=public,
                summary=summary(rows),byMesh=meshes,first51=prior,misses=misses,extraHarness=added,
                scope='Storage crossings only. Both meshes and all selected poses for a fixed height. '
                      'Prior is the same subset of 108 right-curve passing drawings from the 51-pose comparison. '
                      'Extra harness and gear checks are separate. No balance recalculation for the new mass distribution.',
                loadedMotion=None,physicalFit=None,adjustmentVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--turns',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists() or not args.turns:
            parser.error('Use a fresh output path and the prior turn folder')
        result = report(args.folder,args.turns)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,indent=2,allow_nan=False)
            fp.write('\n')
