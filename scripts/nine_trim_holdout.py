"""Transfer two frozen regions to the next 128 drawings without fitting either."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from scripts import nine_row_choice as pick, nine_region_interior as direct

study = direct.study
ROOT,read,require = study.ROOT,study.read,study.require
OUTPUT = 'project/nine-trim-holdout.json'
TRIM = 'project/nine-region-trim.json'
FROZEN = '500ecb236f134ca6b3fb5ead9de9c3ef1358b4d6d65aa4a5a1bde9bf8a5d075c'


def indices():
    order = sorted(range(5428),key=lambda i:sha256(f'{pick.pilot.SEED}{i}'.encode()).digest())
    chosen = order[128:256]
    require(order[:128]==pick.ranks(5428) and not set(chosen)&set(order[:128]) and
            sha256(','.join(map(str,chosen)).encode()).hexdigest()==FROZEN,'Changed selection')
    return chosen


def sample():
    selected = indices()
    rig = pick.pilot.survey.rig
    measure = rig.measure
    def tagged(raw):
        key, = [k for k in raw if k.lower()=='subjectid']
        return dict(measure(raw),participant=raw[key])
    with patch.object(rig,'measure',tagged):
        population = pick.pilot.survey.survey()
    require(len(population)==5428 and all(600<=r['mass']<=1200 for r in population),'Changed survey')
    union = [population[i] for i in pick.ranks(5428)+selected]
    require(len({r['participant'] for r in union})==256 and
            len({tuple(r[k] for k in rig.MM) for r in union})==256,'Not disjoint')
    return [{k:r[k] for k in rig.MM} for r in union[128:]]


def batches():
    profiles = sample()
    _,args = next(study.batches())
    require(len(profiles)==128 and len(args['turns'])==10,'Lost sample or poses')
    for i in range(0,128,16):
        yield i,dict(args,tasks=profiles[i:i+16])


def generate(folder):
    folder.mkdir()
    with (folder/'selection.txt').open('x',encoding='utf8',newline='\n') as f:
        f.write(FROZEN+'\n')
    def one(item):
        i,args = item
        rows = json.loads(subprocess.check_output(['node','-e',study.WORKER],cwd=ROOT,text=True,
                          input=json.dumps(args,allow_nan=False),timeout=240))
        with (folder/f'{i}.json').open('x',encoding='utf8',newline='\n') as f:
            json.dump(dict(digest=study.replay.DIGEST(args),worker=study.HASH,rows=rows),f,allow_nan=False)
        print(i,len(rows),flush=True)
    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(one,batches()))


def sources():
    paths = (study.OUTPUT,direct.OUTPUT,study.REGION,TRIM,pick.OUTPUT,'scripts/nine_trim_holdout.py',
             'scripts/nine_row_choice.py','scripts/rig_profiles.py','scripts/fit_study.py',
             'scripts/nine_region_interior.py','scripts/nine_region_transfer.py',
             'scripts/nine_region_transfer.js','scripts/nine_direct_field.js','scripts/nine_lower_map.js')
    pins = {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}
    require(direct.sources()==read(direct.OUTPUT)['sources'],'Changed surface or containment method')
    for name in (TRIM,pick.OUTPUT):
        require(all(pins[k]==v for k,v in read(name)['sources'].items() if k in pins),'Mixed evidence')
    return pins


def classify(folder,batch,pairs,grid):
    start,args = batch
    saved = json.loads((folder/f'{start}.json').read_bytes())
    require(saved['worker']==study.HASH and saved['digest']==study.replay.DIGEST(args),
            'Changed surface inputs')
    results,jobs,targets = [],[],[]
    scopes = [a|b for a,b in pairs]
    for i,(raw,p) in enumerate(zip(saved['rows'],args['tasks'],strict=True)):
        require(raw.get('shape')==p.get('id'),'Changed profile')
        row = []
        for j,both in enumerate(study.decode(raw)):
            labels = [study.classify(pair,*both) for pair in pairs]
            row.append(labels)
            # Share a query only for identical cells on this same drawing,
            # mesh and pose. A blocked original may have a clear subset.
            for n,mesh in zip((28,56),both,strict=True):
                candidates = [mesh['guard']&scope if 'guardOnly' in flags else 0
                              for scope,flags in zip(scopes,labels,strict=True)]
                if any(candidates):
                    jobs.append([i,j,n,direct.indices(candidates[0]|candidates[1])])
                    targets.append(candidates)
        require(len(row)==10,'Lost pose')
        results.append(row)
    query = dict(profiles=args['tasks'],turns=args['turns'],jobs=jobs,grid=grid)
    answers = json.loads(subprocess.check_output(['node','-e',direct.WORKER],cwd=ROOT,text=True,
                         input=json.dumps(query,allow_nan=False),timeout=180))
    counts = Counter(meshFrames=len(jobs),cellTests=0,inside=0,outside=0,unresolved=0)
    witnesses = {}
    for (i,j,n,ids),targetsHere,(yes,maybe,totals) in zip(jobs,targets,answers,strict=True):
        require(set(yes+maybe)<=set(ids) and sum(totals.values())>=len(ids),'Lost cell checks')
        counts.update(totals)
        counts['cellTests'] += len(ids)
        for design,(flags,mask) in enumerate(zip(results[i][j],targetsHere,strict=True)):
            selected = {k for k in yes if mask>>k&1}
            if selected:
                flags.add('inside')
                prior = witnesses.setdefault((i,j,design),set())
                if prior&selected:
                    flags.add('confirmedInterior')
                prior.update(selected)
            if any(mask>>k&1 for k in maybe):
                flags.add('unresolved')
    for row in results:
        row.append([set.union(*group) for group in zip(*row,strict=True)])
    return results,counts


def summarize(pose,original,trimmed):
    def tally(flags):
        total = Counter()
        for marks in flags:
            total.update(direct.status(marks))
        for kind in ('body','ends','gear','harness','confirmed','left','right','28','56'):
            total[kind] = sum(kind in marks for marks in flags)
        return dict(drawings=len(flags),**total)
    cells = Counter(bothBlocked=0,recovered=0,newlyLost=0,bothClear=0)
    for a,b in zip(original,trimmed,strict=True):
        key = (('bothBlocked','recovered'),('newlyLost','bothClear'))
        cells[key[direct.status(a)['clear']][direct.status(b)['clear']]] += 1
    return dict(pose=pose,original=tally(original),trimmed=tally(trimmed),paired=dict(cells))


def compare(folder,old,new):
    require((folder/'selection.txt').read_text().strip()==FROZEN,'Different holdout selection')
    grid = {k:old[k] for k in ('dims','originMm','stepMm')}
    require(all(v==new[k] for k,v in grid.items()) and old['offsets']==new['offsets'],'Different fields')
    pairs = [study.mirrored(r['cells'],r['dims']) for r in (old,new)]
    require(all(a!=b and not b&~a for a,b in zip(*pairs,strict=True)),'Not a strict subset')
    def one(batch):
        return classify(folder,batch,pairs,grid)
    results,queries = [],Counter()
    with ThreadPoolExecutor(max_workers=4) as workers:
        for items,totals in workers.map(one,batches()):
            results.extend(items)
            queries.update(totals)
    require(len(results)==128 and all(len(r)==11 for r in results),'Missing results')
    outputs = []
    for name,row in zip([*range(10),'all'],zip(*results,strict=True),strict=True):
        a,b = zip(*row,strict=True)
        summary = summarize(name,a,b)
        require(summary['paired']['newlyLost']==0,'Unexpected new exclusion on subset')
        outputs.append(summary)
    return outputs,queries


def report(folder):
    pin = sources()
    control = read(study.OUTPUT)
    old,new = read(study.REGION),read(TRIM)
    require(control['poses']==[dict(clip=k,frame=i) for k,i in study.POSES] and
            control['workerHash']==study.HASH and control['cellsPerSide']==len(old['cells']) and
            study.POSES[:3]==[('synthetic',0),('01_04',3817),('01_04',3818)],'Lost ten-pose controls')
    rows,queries = compare(folder,old,new)
    require(pin==sources(),'Changed evidence')
    return dict(sources=pin,eligible=5428,seed=pick.pilot.SEED,firstRank=129,lastRank=256,
                selectionDigest=FROZEN,developmentOverlap=0,drawings=128,
                poses=control['poses'],workerHash=study.HASH,directHash=sha256(direct.WORKER.encode()).hexdigest(),
                originalCells=len(old['cells']),trimmedCells=len(new['cells']),rows=rows,queries=queries,
                scope='Next 128 ANSUR II records in the original seeded order. Storage only. '
                      'Identical movements and drawing assumptions. Ten selected poses from the earlier '
                      'screen. A drawing is clear only if no selected pose flags surface, containment '
                      'or unresolved occupancy on either mesh. Each unique cell query serves both shapes.',
                baseline=None,standingBalance=None,loadedMotion=None,physicalFit=None,actualPacking=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists():
            parser.error('Use a fresh output path')
        result = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,indent=2,allow_nan=False)
            fp.write('\n')
