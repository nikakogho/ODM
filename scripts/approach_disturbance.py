"""Test both disturbance signs against the matched slower quiet trajectory."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from scripts import approach_study as a

study,ROOT = a.study,a.ROOT
OUTPUT = 'project/approach-disturbance.json'
PLAN = dict(scale=.9,lower=.4,signs=[1,-1],maxCases=8,
            decision='Reuse the quiet comparison unaltered. Keep every disturbance and time step.')


def inputs(quiet):
    hashes,all_cases,base = study.inputs()
    saved = study.ledger.read(a.OUTPUT)
    if not quiet.is_file() or a.report(quiet)!=saved:
        raise ValueError('Expected the unchanged quiet study checkpoint')
    prior = json.loads(quiet.read_bytes())['results']
    controls = {(row['kg'],row['dt_s']):row for row,_,rec in prior if rec['request']==rec['cruise']*PLAN['scale']}
    grid = [(PLAN['scale'],item) for item in all_cases if item[0]==PLAN['lower']
            and item[1][1] in PLAN['signs']]
    if len(grid)!=PLAN['maxCases'] or len(controls)!=4:
        raise ValueError('Different quiet or disturbed scope')
    for file in (a.OUTPUT,'scripts/approach_disturbance.py'):
        hashes[file] = sha256((ROOT/file).read_bytes()).hexdigest()
    return hashes,grid,base,controls


def report(quiet,checkpoint):
    hashes,grid,base,controls = inputs(quiet)
    if checkpoint.exists():
        prior = json.loads(checkpoint.read_bytes())
        if prior['hashes']!=hashes:
            raise ValueError('Stale disturbance checkpoint')
        results = prior['results']
    else:
        with ProcessPoolExecutor(max_workers=8,mp_context=mp.get_context('spawn')) as pool:
            results = list(pool.map(a.run,grid,timeout=a.PLAN['batchSeconds']))
        with checkpoint.open('x',encoding='utf-8') as stream:
            json.dump(dict(hashes=hashes,results=results),stream,allow_nan=False)
    rows,index,pairs = [],{},[]
    for (ratio,(f,job)),(item,obs,rec) in zip(grid,results,strict=True):
        kg,sign,dt = job[:3]
        case = item['case']
        control = controls[kg,dt]
        with study.split.allocation(f):
            audit = study.primary.checks(item,control,base[kg],None)
        audit.pop('prior_reproduction')
        index[kg,sign,dt] = obs
        rows.append(dict(kg=kg,sign=sign,dt=dt,scale=ratio,lower=f,audit=audit,
                         peakTension=obs['summary']['maximum_tension_n'],numerical=obs['passed_numerical_gates'],
                         setting=item['setting_hash'],quietPrefix=control['case']['prefix'],
                         **{k:v for k,v in rec.items() if k!='trace'},
                         **{k:case.get(k) for k in ('input_hash','initialization_hash','trajectory_hash',
                             'frames_hash','prefix','checks','mission_checks','support','masses',
                             'execution_completed','failure','fault_code','terminal_state','label_differences')}))
    for kg in a.PLAN['people']:
        for sign in PLAN['signs']:
            pair = study.peak.baseline.pair(*(index[kg,sign,dt] for dt in a.PLAN['steps']))
            pairs.append(dict(sign=sign,**pair))
    if hashes!=inputs(quiet)[0]:
        raise ValueError('Sources changed')
    return dict(scope=__doc__,protocol=PLAN,hashes=hashes,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output','quiet','checkpoint'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh destination needed')
    data = report(args.quiet,args.checkpoint)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
