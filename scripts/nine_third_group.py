"""Apply the existing 60-pose checks to a third predetermined survey block."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from scripts import nine_holdout_joint as joint, nine_holdout_stance as stance

hold,study = joint.hold,joint.hold.study
ROOT,read,require = hold.ROOT,hold.read,hold.require
OUTPUT = 'project/nine-third-group.json'
FROZEN = 'e7775e63be3cf0c2a1287e512ba45958774b94c6191581d36ef1a1278fc15d0e'


def indices():
    order = sorted(range(5428),key=lambda i:sha256(f'{hold.pick.pilot.SEED}{i}'.encode()).digest())
    chosen = order[256:384]
    require(order[:128]==hold.pick.ranks(5428) and order[128:256]==hold.indices()
            and len(set(order[:384]))==384 and sha256(','.join(map(str,chosen)).encode()).hexdigest()==FROZEN,
            'Changed third selection')
    return chosen


def sample():
    selected = indices()
    rig = hold.pick.pilot.survey.rig
    measure = rig.measure
    def tagged(raw):
        key, = [k for k in raw if k.lower()=='subjectid']
        require(bool(raw[key].strip()),'Missing participant')
        return dict(measure(raw),participant=raw[key].strip())
    with patch.object(rig,'measure',tagged):
        population = hold.pick.pilot.survey.survey()
    require(len(population)==5428 and all(600<=v['mass']<=1200 for v in population),'Changed eligibility')
    rows = [population[i] for i in hold.pick.ranks(5428)+hold.indices()+selected]
    require(len({r['participant'] for r in rows})==384 and
            len({tuple(r[k] for k in rig.MM) for r in rows})==384,'Participant or drawing reused')
    return [dict(kg=r['mass']/10,profile={k:r[k] for k in rig.MM}) for r in rows[256:]]


def worker():
    # Keep the #656 baseline evaluator. Run the storage cell tests on its
    # very same post-deformation surfaces at both resolutions, once per pose.
    base = joint.WORKER
    field = study.WORKER
    helpers = field[field.index('function overlap('):field.index('function cubes(')]
    helpers += field[field.index('const dims='):field.index('const sorted=')]
    helpers += "const carried=require('./desk/carried'),divided=require('./desk/divided-boxes');\n"
    helpers += "const selected=new Set(tests.ids);\n"
    setup = field[field.index('  const step=tests.stepMm'):field.index('  for(const n of [28,56])')]
    mark = field[field.index('      const existing=divided.'):field.index('      out.byMesh[n].push')]
    mark = mark.replace('...fixed,','...fixed.panels,')
    for old,new in [
        ('{tasks,turns,layout}', '{tasks,turns,layout,tests}'),
        ('function run(p){', helpers+'function run(p){\n const mm=p.stature/640;\n'+setup),
        ('   return state;', """
   {
     if(m.len(m.sub(g.spine.o,pivot))>1e-8)throw Error('Moved hinge');
     const body=new Set(),ends=new Set(),harness=new Set(),gear=new Set(),uncertain=new Set();
""" + mark + """
     state.storage=[body,ends,harness,gear,uncertain].map(s=>[...s].filter(i=>selected.has(i)));
   }
   return state;""")]:
        require(base.count(old)==1,'Changed worker')
        base = base.replace(old,new)
    return base


WORKER = worker()
HASH = sha256(WORKER.encode()).hexdigest()


def batches(records):
    _,first = next(study.batches())
    a,b = joint.trial.scheduled()
    step, = [v for v in read('project/rig-poses.json')['poses'] if v['id']=='right-step']
    poses = first['turns'][1:]+[step]+[v['pose'] for v in a+b]
    region = read(study.REGION)
    left,right = study.mirrored(region['cells'],region['dims'])
    tests = dict(first['tests'],ids=hold.direct.indices(left|right))
    require(len(poses)==59 and first['turns'][0] is None and len(records)==128,'Missing poses')
    for i in range(0,128,4):
        yield i,dict(tasks=[r['profile'] for r in records[i:i+4]],layout=first['layout'],turns=poses,tests=tests)


def generate(folder,resume=False):
    folder.mkdir(exist_ok=resume)
    if resume:
        require((folder/'selection.txt').read_text().strip()==FROZEN,'Different selection')
    else:
        with (folder/'selection.txt').open('x',encoding='utf8',newline='\n') as out:
            out.write(FROZEN+'\n')
    current = sample()
    print('Distinct participants and profiles verified',flush=True)
    def one(job):
        start,args = job
        if resume and (folder/f'{start}.json').exists():
            raw = json.loads((folder/f'{start}.json').read_bytes())
            require(raw['worker']==HASH and raw['digest']==joint.earlier.digest(args)
                    and len(raw['baseline'])==4,'Changed cached batch')
            return
        baseline = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                              input=json.dumps(args,allow_nan=False),timeout=350))
        with (folder/f'{start}.json').open('x',encoding='utf8',newline='\n') as fp:
            json.dump(dict(worker=HASH,digest=joint.earlier.digest(args),baseline=baseline),fp,allow_nan=False)
        print(start,len(baseline),flush=True)
    with ThreadPoolExecutor(max_workers=7) as workers:
        list(workers.map(one,batches(current)))


def decode(entry,scope):
    arrays = entry['storage']
    require(len(arrays)==len(study.KINDS),'Missing category')
    masks = {}
    for k,ids in zip(study.KINDS,arrays,strict=True):
        require(all(type(i) is int and 0<=i<scope.bit_length() and scope>>i&1 for i in ids)
                and len(ids)==len(set(ids)),'Unknown or duplicate cell')
        masks[k] = sum(1<<i for i in ids)
    return masks


def classify(folder,batch,pairs,grid,records):
    start,args = batch
    saved = json.loads((folder/f'{start}.json').read_bytes())
    require(saved['worker']==HASH and saved['digest']==joint.earlier.digest(args),'Wrong baseline batch')
    results,jobs,targets = [],[],[]
    scopes = [a|b for a,b in pairs]
    gear,harness = set(),set()
    direct = hold.direct
    for i,(r,p) in enumerate(zip(saved['baseline'],args['tasks'],strict=True)):
        index = start+i
        require(records[index]['profile']==p and records[index]['planeMm']==r['plane'] and
                r['minCos']>0 and r['maxEdge']>=0 and r['maxAreaChange']>=0,'Changed geometry')
        row = []
        for j,entries in enumerate(zip(r['28'],r['56'],strict=True)):
            for entry in entries:
                gear.update((index,j,label) for label in entry['hits'])
                harness.update((index,j,label) for label in joint.earlier.pair.select(entry))
            both = [decode(entry,scopes[0]) for entry in entries]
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
        require(len(row)==60,'Lost pose')
        results.append(row)
    query = dict(profiles=args['tasks'],turns=[None,*args['turns']],jobs=jobs,grid=grid)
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
    return results,counts,gear,harness


def sources():
    from scripts import nine_holdout_complete as store
    for source in (joint,hold,stance,store):
        require(read(source.OUTPUT)['sources']==source.sources(),'Changed controls '+source.OUTPUT)
    paths = (joint.OUTPUT,hold.OUTPUT,stance.OUTPUT,store.OUTPUT,study.REGION,hold.TRIM,
             'scripts/nine_third_group.py','scripts/nine_holdout_joint.py','scripts/nine_holdout_joint.js',
             'scripts/nine_turn_pair.py','scripts/nine_region_transfer.py','scripts/nine_lower_map.js',
             'scripts/nine_region_interior.py','scripts/nine_direct_field.js','scripts/nine_trim_holdout.py',
             'scripts/nine_holdout_stance.py','scripts/nine_trim_stance.py','scripts/rig_profiles.py',
             'scripts/fit_study.py','project/rig-poses.json','project/rig-coverage.json',
             'project/rig-profiles.json','scripts/path_run.py','scripts/panel_pilot.py')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def standing(records):
    base = stance.base
    ref = read(base.OUTPUT)
    checked,frames = base.stance.controls()
    require(ref['sources']==base.sources() and ref['storedKg']==[v['storedKg'] for v in checked]
            and ref['gearKg']==frames[0][0].gear and ref['addedKg']==base.stance.ADDED
            and ref['oldDepthMm']==base.depth(read(study.REGION))
            and ref['newDepthMm']==base.depth(read(hold.TRIM)),'Changed standing controls')
    planes = json.loads(subprocess.check_output(['node','-e',stance.PLANES],cwd=ROOT,text=True,
                        input=json.dumps([v['profile'] for v in records],allow_nan=False),timeout=60))
    for r,plane in zip(records,planes,strict=True):
        require(plane>0 and plane%5==0,'Changed drawing plane')
        r['planeMm'] = plane
    moved = [[base.reframe(f,s,ref['oldDepthMm'],ref['newDepthMm']) for f in fs]
             for s,fs in zip(ref['storedKg'],frames,strict=True)]
    return dict(original=base.evaluate(records,frames),trimmed=base.evaluate(records,moved))


def regions():
    old,new = read(study.REGION),read(hold.TRIM)
    grid = {k:old[k] for k in ('dims','originMm','stepMm')}
    require(all(v==new[k] for k,v in grid.items()) and old['offsets']==new['offsets'],'Different fields')
    pairs = [study.mirrored(r['cells'],r['dims']) for r in (old,new)]
    require(all(a!=b and not b&~a for a,b in zip(*pairs,strict=True)),'Not a strict subset')
    return pairs,grid


def verify_worker():
    """Compare the combined worker to both originals on a synthetic control."""
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = study.base.args_for('middle',[step])
    p, = args['tasks']
    # Add a fractional offset outside the integer survey measurements.
    args['tasks'] = [dict(p,stature=p['stature']+.375)]
    args['tests']['ids'] = list(range(48*24*24))
    def run(worker,query):
        record, = json.loads(subprocess.check_output(['node','-e',worker],cwd=ROOT,text=True,
                             input=json.dumps(query,allow_nan=False),timeout=60))
        return record
    actual = run(WORKER,args)
    baseline = run(joint.WORKER,args)
    masks = study.decode(run(study.WORKER,dict(args,turns=[None,step])))
    require(len(masks)==2,'Missing synthetic control')
    for j,both in enumerate(masks):
        for key,full in zip(('28','56'),both,strict=True):
            entry = actual[key][j]
            require(decode(entry,(1<<(48*24*24))-1)==full,'Storage mask changed')
            entry.pop('storage')
    require(actual==baseline,'Baseline changed')
    return 4


def evaluate(folder):
    pins = sources()
    baseline = read(joint.OUTPUT)
    selection = read(hold.OUTPUT)
    poses = joint.earlier.complete.poses()
    control = verify_worker()
    earlier = read('project/rig-coverage.json')
    require(earlier['sample_n']==5428 and earlier['survey_revision']==hold.pick.pilot.survey.rig.fit_study.REVISION,
            'Changed prior survey usage')
    direct = sha256(hold.direct.WORKER.encode()).hexdigest()
    require((folder/'selection.txt').read_text().strip()==FROZEN and baseline['poses']==poses
            and selection['poses']==poses[:10] and baseline['workerHash']==joint.HASH
            and baseline['selectionDigest']==selection['selectionDigest']==hold.FROZEN
            and selection['workerHash']==study.HASH and selection['directHash']==direct,
            'Changed controls or selection')
    records = sample()
    scores = standing(records)
    pairs,grid = regions()
    queries,flags = Counter(),[]
    gear,harness = set(),set()
    def one(batch):
        return classify(folder,batch,pairs,grid,records)
    inputs = list(batches(records))
    with ThreadPoolExecutor(max_workers=7) as workers:
        for (start,_),(block,totals,g,h) in zip(inputs,workers.map(one,inputs),strict=True):
            require(len(flags)==start and len(block)==4,'Lost batch')
            flags.extend(block)
            queries.update(totals)
            gear.update(g)
            harness.update(h)
    require(len(flags)==128 and all(len(row)==61 for row in flags),'Missing results')
    geometry = set(range(128))-joint.earlier.pair.ids(gear)-joint.earlier.pair.ids(harness)
    summary = hold.summarize('all',*zip(*(row[-1] for row in flags),strict=True))
    storage = {name:{i for i,r in enumerate(flags) if hold.direct.status(r[-1][k])['clear']}
               for k,name in enumerate(stance.DESIGNS)}
    matched = joint.combine(geometry,storage,scores)
    masks = dict(geometry=[i in geometry for i in range(128)])
    for name,row in zip(stance.DESIGNS,matched['rows'],strict=True):
        masks[name] = [i in storage[name] for i in range(128)]
        masks[name+'Standing'] = [s[0]==60 for s in scores[name]]
        masks[name+'Joint'] = [all(group) for group in zip(masks['geometry'],masks[name],
                              masks[name+'Standing'],strict=True)]
        require(sum(masks[name+'Joint'])==row['joint60'] and
                summary[name]['clear']==row['storage60']==sum(masks[name]),'Different pairing')
    private = (json.dumps(masks,separators=(',',':'))+'\n').encode()
    require(sources()==pins,'Changed inputs')
    result = dict(sources=pins,eligible=5428,seed=hold.pick.pilot.SEED,firstRank=257,lastRank=384,
                  selectionDigest=FROZEN,participantOverlap=0,profileOverlap=0,drawings=len(records),
                  controlMeshPoses=control,earlierStandingStepOverlap=len(records),
                  poses=poses,pairedHash=sha256(private).hexdigest(),workerHash=HASH,directHash=direct,
                  gearKg=baseline['gearKg'],wearerKg=baseline['wearerKg'],
                  originalCells=pairs[0][0].bit_count(),trimmedCells=pairs[1][0].bit_count(),
                  baseline=joint.count(gear,harness),storage60=summary,queries=queries,**matched,
                  scope='Third disjoint block on the unchanged right-hip baseline. '
                        'Same 60 selected poses and static full-interval calculation. '
                        'No new motion recordings, shape selection or population inference.',
                  actualPacking=None,adjustmentVerified=None,loadedMotion=None,physicalFit=None)
    return result,private


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--paired',type=Path)
    parser.add_argument('--resume',action='store_true')
    args = parser.parse_args()
    if not args.folder.resolve().is_relative_to((ROOT/'tmp').resolve()):
        parser.error('Keep private caches under tmp')
    if args.output is None:
        if args.paired:
            parser.error('Supply --paired only with an output')
        generate(args.folder,args.resume)
    else:
        if args.output.exists() or (args.paired and (args.paired.exists() or
                args.paired.resolve().parent!=args.folder.resolve() or args.paired.resolve()==args.output.resolve())):
            parser.error('Use fresh paths and keep individual masks inside the local cache')
        result,private = evaluate(args.folder)
        if args.paired:
            with args.paired.open('xb') as fp:
                fp.write(private)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,allow_nan=False,indent=2)
            fp.write('\n')
        print(result['rows'])
