"""Virtual 40 kg comparison at the two wearer endpoints, independent of installed mass."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
import multiprocessing as mp
from pathlib import Path

from scripts import carried_split as split, traction_ledger as ledger

primary, peak = split.primary, split.peak
ROOT = peak.ROOT
OUTPUT = 'project/traction-motion.json'
PLAN = dict(people=[60,120], equipment=40, lower=[.40,.50], personLower=.55, signs=[0,1,-1],
            dt=list(peak.STEPS), minimumShare=.1, maxCases=24, caseSeconds=600, batchSeconds=1800,
            decision='Compare quiet and both signs of pitch disturbance at both steps. Preserve all outcomes. '
                     'A failed contact check prevents treating the allocation as covering both endpoints. '
                     'The 50% split is an optimistic sensitivity control, independent of the parts ledger.')


def inputs():
    receipt = ledger.read(ledger.OUTPUT)
    hashes,pair,refs,_,_ = primary.sources()
    if (receipt != ledger.report() or receipt['trialKg'] != PLAN['equipment'] or
            split.PLAN['alternatives'] != PLAN['lower'] or
            primary.PLAN['person_lower'] != PLAN['personLower'] or
            primary.PLAN['case_limit_s'] != PLAN['caseSeconds'] or
            primary.b.nominal.rows.LIMITS['minimum_row_share'] != PLAN['minimumShare']):
        raise ValueError('Trial inputs changed')
    for path in (Path(__file__),Path(split.__file__),Path(peak.__file__),ROOT/ledger.OUTPUT):
        hashes[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    base,grid = {},[]
    for kg,dt in product(PLAN['people'],PLAN['dt']):
        old = refs[kg,dt]
        replay = primary.b.study.span_replay
        raw = json.loads((replay.TRACES/old['trace_file']).read_bytes())
        replay.verify_trace(raw,old)
        cfg = raw['inputs']
        if cfg['person']['mass_kg'] != kg or base.setdefault(kg,cfg) != cfg:
            raise ValueError('Inconsistent time step references')
        for f,sign in product(PLAN['lower'],PLAN['signs']):
            grid.append((f,(kg,sign,dt,'traction-trial',PLAN['equipment'],pair,old)))
    if len(grid)!=PLAN['maxCases']:
        raise ValueError('Unexpected case count')
    return hashes,grid,base


def reduce(grid,outputs,base):
    indexed = {(job[0],f,job[2],job[1]):out for (f,job),out in zip(grid,outputs,strict=True)}
    rows,pairs = [],[]
    for (kg,f,dt,sign),(item,obs) in indexed.items():
        control = indexed[kg,f,dt,0][0]
        case = item['case']
        with split.allocation(f):
            audit = primary.checks(item,control,base[kg],None)
        cfg = primary.configuration(base[kg],PLAN['equipment'])
        cfg['equipment']['lower_fraction'] = f
        audit.pop('prior_reproduction')
        audit['only_mass_and_split'] = case['input_hash']==primary.b.digest(cfg)
        rows.append(dict(kg=kg,lower=f,sign=sign,dt=dt,equipment=item['equipment_kg'],
                         setting=item['setting_hash'],audit=audit,numerical=obs.get('passed_numerical_gates'),
                         maximum_tension_n=obs['summary']['maximum_tension_n'],
                         **{k:case.get(k) for k in ('input_hash','initialization_hash','trajectory_hash',
                            'frames_hash','prefix','masses','support','fault_code','execution_completed',
                            'terminal_state','failure','checks','mission_checks','achieved_rise_m',
                            'first_sampled_loss_s','first_sensor_fault_s','label_differences')}))
    for kg,f,sign in product(PLAN['people'],PLAN['lower'],PLAN['signs']):
        cases = [indexed[kg,f,dt,sign] for dt in PLAN['dt']]
        pair = peak.baseline.pair(*(obs for _,obs in cases))
        shares = [item['case']['support']['minimum_share'] for item,_ in cases]
        if pair.pop('kg',kg) != kg:
            raise ValueError('Mismatched wearer mass')
        pairs.append(dict(kg=kg,lower=f,sign=sign,**pair,
                          meetsShare=all(s is not None and s>=PLAN['minimumShare'] for s in shares)))
    return rows,pairs


def report(checkpoint):
    hashes,grid,base = inputs()
    if checkpoint.exists():
        saved = json.loads(checkpoint.read_bytes())
        if saved['hashes'] != hashes or saved['plan'] != PLAN:
            raise ValueError('Stale checkpoint')
        outputs = saved['outputs']
    else:
        print('Source checks passed. Starting 24 endpoint cases.',flush=True)
        with ProcessPoolExecutor(max_workers=12,mp_context=mp.get_context('spawn')) as pool:
            outputs = list(pool.map(split.run,grid,timeout=PLAN['batchSeconds']))
        if hashes != inputs()[0]:
            raise ValueError('Source changes during integration')
        with checkpoint.open('x',encoding='utf-8') as stream:
            json.dump(dict(hashes=hashes,plan=PLAN,outputs=outputs),stream,allow_nan=False)
    rows,pairs = reduce(grid,outputs,base)
    if inputs()[0] != hashes:
        raise ValueError('Changed inputs')
    return dict(scope=__doc__,protocol=PLAN,hashes=hashes,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--checkpoint',type=Path,required=True)
    args = parser.parse_args()
    path = args.output
    if path.exists():
        parser.error('Fresh output required')
    data = report(args.checkpoint)
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
