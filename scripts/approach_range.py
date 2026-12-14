"""Fixed virtual speed at all five intermediate masses with newly matched quiet controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
import multiprocessing as mp
from pathlib import Path

from scripts import approach_disturbance as signed

a,study,ROOT = signed.a,signed.study,signed.ROOT
read = study.ledger.read
PLAN = dict(people=[70,80,90,100,110],equipment=40,personLower=.55,lower=.4,
            scale=.9,signs=[0,1,-1],steps=[.0005,.00025],maxCases=30,
            caseSeconds=600,batchSeconds=1800,
            decision='Check every intermediate mass under all three conditions at both steps. '
                     'Keep every failure. No tuning or retries based on the result.')
OUTPUT = 'project/approach-range.json'


def inputs():
    hashes,_,_ = a.inputs()
    steady,disturbed = read(a.OUTPUT),read(signed.OUTPUT)
    if (steady['hashes']!=hashes or steady['protocol']!=a.PLAN
            or disturbed['protocol']!=signed.PLAN or PLAN['scale']!=signed.PLAN['scale']
            or PLAN['lower']!=a.PLAN['lower'] or PLAN['steps']!=a.PLAN['steps']
            or PLAN['equipment']!=a.PLAN['equipment'] or PLAN['personLower']!=study.primary.PLAN['person_lower']):
        raise ValueError('Endpoint protocol changed')
    for file in (a.OUTPUT,'scripts/approach_disturbance.py',signed.OUTPUT,'scripts/approach_range.py'):
        hashes[file] = sha256((ROOT/file).read_bytes()).hexdigest()
    if not all(hashes[k]==v for k,v in disturbed['hashes'].items()):
        raise ValueError('Disturbance reference changed')
    _,pair,refs,_,_ = study.primary.sources()
    grid,base = [],{}
    for kg in PLAN['people']:
        # Both integrations start with identical body inputs. Only the solver clock changes.
        old = refs[kg,.0005]
        replay = a.b.study.span_replay
        raw = json.loads((replay.TRACES/old['trace_file']).read_bytes())
        replay.verify_trace(raw,old)
        cfg = base[kg] = raw['inputs']
        if cfg['person']['mass_kg']!=kg:
            raise ValueError('Mismatched source')
    for dt,kg,sign in product(PLAN['steps'],PLAN['people'],PLAN['signs']):
        job = (kg,sign,dt,'slower-grid',PLAN['equipment'],pair,refs[kg,.0005])
        grid.append((PLAN['scale'],(PLAN['lower'],job)))
    if len(grid)!=PLAN['maxCases']:
        raise ValueError('Unexpected scope')
    return hashes,grid,base


def collect(payload):
    task,path,digest = payload
    if path.exists():
        entry = json.loads(path.read_bytes())
        if entry['digest']!=digest:
            raise ValueError('Stale checkpoint')
        return entry['result']
    result = a.run(task)
    with path.open('x',encoding='utf-8') as stream:
        json.dump(dict(digest=digest,result=result),stream,allow_nan=False)
    return result


def report(folder):
    hashes,grid,base = inputs()
    folder.mkdir(exist_ok=True)
    work = []
    for task in grid:
        kg,sign,dt = task[1][1][:3]
        file = folder/f'{kg}-{sign}-{round(dt*1e6)}.json'
        work.append((task,file,a.b.digest([hashes,kg,sign,dt])))
    print('Verified source traces. Starting 30 intermediate cases.',flush=True)
    with ProcessPoolExecutor(max_workers=12,mp_context=mp.get_context('spawn')) as pool:
        results = list(pool.map(collect,work,timeout=PLAN['batchSeconds']))
    if hashes!=inputs()[0]:
        raise ValueError('Source changed')
    return dict(scope=__doc__,protocol=PLAN,hashes=hashes,rows=[
        summarize(item,obs,rec,base,results) for item,obs,rec in results])


def summarize(item,obs,rec,base,results):
    kg,dt,sign = item['kg'],item['dt_s'],item['sign']
    control, = [r for r,_,_ in results if (r['kg'],r['dt_s'],r['sign'])==(kg,dt,0)]
    case = item['case']
    with study.split.allocation(PLAN['lower']):
        audit = study.primary.checks(item,control,base[kg],None)
    audit.pop('prior_reproduction')
    return dict(kg=kg,dt=dt,sign=sign,setting=item['setting_hash'],audit=audit,
                peakTension=obs['summary']['maximum_tension_n'],numerical=obs.get('passed_numerical_gates'),
                observed=max((r[3] for r in rec['trace']),default=None),
                **{k:v for k,v in rec.items() if k not in ('trace','transitions')},
                **{k:case.get(k) for k in ('input_hash','initialization_hash','trajectory_hash',
                    'frames_hash','prefix','checks','mission_checks','support','masses','execution_completed',
                    'failure','fault_code','terminal_state','label_differences')})


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh destination required')
    data = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
