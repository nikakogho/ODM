"""Paired virtual approach comparison with a single speed change and no retuning."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import traction_peak as archive

study,ROOT = archive.study,archive.ROOT
b = study.primary.b
OUTPUT = 'project/approach-study.json'
PLAN = dict(scale=[1.,.9],lower=.4,sign=0,people=[60,120],equipment=40,
            steps=[.0005,.00025],maximumCases=8,caseSeconds=600,batchSeconds=1800,
            question='Does a 10% lower cruise request reduce upward speed at settling and remove the '
                     '60 kg overshoot without losing the 120 kg control? Keep all acceptance rules.')
KERNEL = 'simulation/src/odm_sim/stage12a2_owned_kernel.py'


def inputs():
    hashes,all_cases,base = study.inputs()
    prior = study.ledger.read(study.OUTPUT)
    if hashes!=prior['hashes'] or prior['protocol']!=study.PLAN:
        raise ValueError('Changed motion archive')
    grid = [(ratio,item) for item in all_cases for ratio in PLAN['scale']
            if item[0]==PLAN['lower'] and item[1][1]==PLAN['sign']]
    if (len(grid)!=PLAN['maximumCases'] or PLAN['steps']!=study.PLAN['dt']
            or PLAN['people']!=study.PLAN['people'] or PLAN['equipment']!=study.PLAN['equipment']):
        raise ValueError('Unexpected cases')
    for name in (KERNEL,archive.SCREEN,study.OUTPUT,archive.OUTPUT,'scripts/approach_study.py'):
        hashes[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return hashes,grid,base


def sample(r):
    return [r['elapsed_i2_2c_s'],r['rise_m'],r['com_velocity_m_per_s'][1],
            r['desired_vertical_speed_m_per_s'],r['desired_vertical_acceleration_m_per_s2']]


def run(task):
    ratio,item = task
    if ratio not in PLAN['scale']:
        raise ValueError('Unplanned speed change')
    record = {}
    class Trial(b.study.Disturbed):
        def __init__(self,dynamic,*args,**options):
            speed = dynamic.cruise_speed_m_per_s
            modified = dynamic if ratio==1 else replace(dynamic,cruise_speed_m_per_s=ratio*speed)
            super().__init__(modified,*args,**options)
            record.update(cruise=speed,request=modified.cruise_speed_m_per_s,
                          target=dynamic.commanded_rise_m,duration=dynamic.duration_s,
                          onlySpeedChanged=all(v is getattr(modified,k) for k,v in vars(dynamic).items()
                                               if k!='cruise_speed_m_per_s'))
    original = b.measure
    def capture(raw,old,reference):
        case = original(raw,old,reference)
        samples = raw['samples']
        settle = next((i for i,s in enumerate(samples) if s['supervisor_state']=='TARGET_SETTLE'),None)
        top = max(samples,key=lambda r:r['rise_m']) if samples else None
        record.update(maximum=raw.get('summary',{}).get('maximum_rise_m'),
                      final=raw.get('summary',{}).get('achieved_rise_m'),
                      end=sample(samples[-1]) if samples else None,
                      settle=sample(samples[settle]) if settle is not None else None,
                      previous=sample(samples[settle-1]) if settle else None,
                      sampledPeak=sample(top) if top else None,
                      trace=[sample(s) for s in samples if 4<=s['elapsed_i2_2c_s']<=9],
                      transitions=case['transitions'])
        return case
    with patch.object(b.study,'Disturbed',Trial),patch.object(b,'measure',capture):
        result,compact = study.split.run(item)
    return result,compact,record


def reduce(grid,results,base):
    prior = study.ledger.read(study.OUTPUT)['rows']
    index = {}
    rows = []
    for (scale,(f,job)),(result,obs,record) in zip(grid,results,strict=True):
        kg,sign,dt = job[:3]
        key = (kg,dt,scale)
        index[key] = obs
        old, = [r for r in prior if (r['kg'],r['dt'],r['lower'],r['sign'])==(kg,dt,f,sign)]
        case = result['case']
        matched = all(case[k]==old[k] for k in ('initialization_hash','input_hash','masses'))
        if not matched or old['setting']!=result['setting_hash'] or not record['onlySpeedChanged']:
            raise ValueError('Unmatched initialization or additional change')
        if scale==1 and any(case[k]!=old[k] for k in ('trajectory_hash','frames_hash','mission_checks','support')):
            raise ValueError('Control replay mismatch')
        with study.split.allocation(f):
            audit = study.primary.checks(result,result,base[kg],None)
        for field in ('prior_reproduction','common_prefix','matched_control'):
            audit.pop(field)
        rows.append(dict(kg=kg,scale=scale,dt=dt,setting=result['setting_hash'],
                         matchedEquilibrium=result['matched_equilibrium'],audit=audit,
                         numerical=obs.get('passed_numerical_gates'),peakTension=obs['summary']['maximum_tension_n'],
                         **record,**{k:case.get(k) for k in ('initialization_hash','input_hash','masses',
                             'trajectory_hash','frames_hash','mission_checks','support','failure','checks',
                             'terminal_state','label_differences','execution_completed','fault_code')}))
    pairs = []
    for kg in PLAN['people']:
        for ratio in PLAN['scale']:
            pair = study.peak.baseline.pair(*(index[kg,dt,ratio] for dt in PLAN['steps']))
            pairs.append(dict(scale=ratio,**pair))
    return rows,pairs


def report(checkpoint):
    hashes,grid,base = inputs()
    if checkpoint.exists():
        data = json.loads(checkpoint.read_bytes())
        if hashes!=data['hashes']:
            raise ValueError('Stale checkpoint')
        results = data['results']
    else:
        with ProcessPoolExecutor(max_workers=8,mp_context=mp.get_context('spawn')) as pool:
            results = list(pool.map(run,grid,timeout=PLAN['batchSeconds']))
        with checkpoint.open('x',encoding='utf-8') as stream:
            json.dump(dict(hashes=hashes,results=results),stream,allow_nan=False)
    rows,pairs = reduce(grid,results,base)
    if hashes!=inputs()[0]:
        raise ValueError('Study inputs changed')
    return dict(scope=__doc__,protocol=PLAN,hashes=hashes,columns=['timeS','riseM','speedMps',
                'requestedMps','requestedMps2'],rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--checkpoint',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh destination needed')
    data = report(args.checkpoint)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,allow_nan=False,separators=(',',':')),file=stream)
