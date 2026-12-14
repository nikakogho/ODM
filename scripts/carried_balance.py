"""Unoccupied E04 sensitivity to the retained equipment subtotal, with matched controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import body_balance as b, body_start, climb_scope

ROOT = b.study.ROOT
LEDGER = ROOT/'project/climb-scope.json'
PLAN = dict(masses_kg=[60,90,120], steps_s=[.0005,.0005,.00025], signs=[0,1],
            person_lower=.55, equipment_lower=.45, shared_comparison='retainedKg',
            preparation='Repeat the existing equilibrium and pair solve once per case. Freeze thereafter.',
            checks='Unchanged mission, numerical and pair checks. Compare like steps. No retries.',
            max_cases=12, case_limit_s=600, batch_limit_s=1800,
            onset_s=1.5, prefix_count=76)


def sources():
    hashes, pair, refs, _ = b.source()
    receipt = body_start.BALANCE.read_bytes()
    prior = json.loads(receipt)
    if (sha256(receipt).hexdigest()!=body_start.BALANCE_HASH or prior['hashes']!=hashes
            or not prior['sources_unchanged'] or prior['protocol']!=b.PROTOCOL):
        raise ValueError('Changed balance archive')
    ledger = climb_scope.report()
    if (ledger!=json.loads(LEDGER.read_bytes()) or ledger['retainedKg']!=62.14300191
            or b.study.PLAN['onset_s']!=PLAN['onset_s'] or b.nominal.rows.LIMITS['minimum_row_share']!=.1):
        raise ValueError('Changed ledger, disturbance or contact criterion')
    for file in (body_start.BALANCE, LEDGER, Path(climb_scope.__file__), Path(__file__)):
        hashes[file.relative_to(ROOT).as_posix()] = sha256(file.read_bytes()).hexdigest()
    archive = {(r['kg'],r['sign']):r for r in prior['rows']}
    return hashes,pair,refs,archive,ledger


def configuration(inputs, mass):
    cfg = deepcopy(inputs)
    cfg['person']['lower_fraction'] = PLAN['person_lower']
    if cfg['equipment']['lower_fraction'] != PLAN['equipment_lower']:
        raise ValueError('Changed equipment distribution')
    cfg['equipment']['mass_kg'] = mass
    return cfg


def run(job):
    kg, sign, dt, variant, mass, pair, old = job
    base = json.loads((b.study.span_replay.TRACES/old['trace_file']).read_bytes())
    b.study.span_replay.verify_trace(base,old)
    s = b.nominal.screen
    cfg = s.inputs.validate(configuration(base['inputs'],mass))
    p = s.inputs.p
    d,x,eyes,_ = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    setting = {}
    amp = kg*b.study.GRAVITY*sign*b.study.PLAN['equivalent_offset_m']
    world = partial(b.study.Disturbed,pair=pair,setting=setting,amplitude=amp)
    with patch.object(b.nominal,'register',b.rebalance):
        raw = s.run_case(d,x,eyes,cfg,old['name'],'none',None,dt,world_class=world)
    t = b.tilt_replay
    reference = t.verified(t.CHECKPOINT,t.CHECKPOINT_SHA)['runtime']['body_state_26'][3:7]
    case = b.measure(raw,old,reference)
    print(kg, sign, variant, round(raw['elapsed_s'],1), case['failure'],
          case['fault_code'], case['support']['minimum_share'], flush=True)
    return dict(kg=kg,sign=sign,dt_s=dt,variant=variant,equipment_kg=mass,
                elapsed_wall_s=raw['elapsed_s'],setting_hash=b.digest(setting),
                matched_equilibrium=setting.get('matched',False),case=case)


def checks(item,control,inputs,expected):
    case, quiet = item['case'], control['case']
    k,m = item['kg'],item['equipment_kg']
    desired = configuration(inputs,m)
    lower = k*PLAN['person_lower'] + m*PLAN['equipment_lower']
    a = case.get('exposure')
    amplitude = k*b.study.GRAVITY*item['sign']*b.study.PLAN['equivalent_offset_m']
    return dict(
        expected_input=case['input_hash']==b.digest(desired),
        expected_mass=all(abs(case['masses'].get(field,math.inf)-target)<1e-10 for field,target in
                          [('total_mass_kg',k+m),('lower_mass_kg',lower),('upper_mass_kg',k+m-lower)]),
        matched_control=item['matched_equilibrium'] and item['setting_hash']==control['setting_hash']
                        and case['initialization_hash']==quiet['initialization_hash'],
        common_prefix=case['prefix']['count']==PLAN['prefix_count'] and case['prefix']==quiet['prefix'],
        exposure=bool(a and a['evaluations']==a['expected']==a['derivatives']
                      and a['amplitude_Nm']==amplitude and a['peak_Nm']==abs(amplitude)
                      and a['reached_plateau'] and a['clock_error_s']<1e-8 and a['impulse_error_Nms']<1e-7),
        paired_states=case.get('paired_states_match',False),
        paired_loads=case['reconstruction'].get('max_error_N',math.inf)<1e-8
                     and case['reconstruction'].get('max_delay_s',math.inf)<1e-8,
        prior_reproduction=None if expected is None else
            b.digest(case)==b.digest(expected['changed']) and item['setting_hash']==b.digest(expected['setting']))


def report():
    hashes,pair,refs,archive,ledger = sources()
    jobs,inputs = [],{}
    for kg,dt in zip(PLAN['masses_kg'],PLAN['steps_s'],strict=True):
        old = refs[kg,dt]
        raw = json.loads((b.study.span_replay.TRACES/old['trace_file']).read_bytes())
        b.study.span_replay.verify_trace(raw,old)
        inputs[kg] = cfg = raw['inputs']
        mass = cfg['equipment']['mass_kg']
        if (abs(mass-ledger['originalKg'])>1e-8 or
                b.digest(configuration(cfg,mass)) != archive[kg,0]['changed']['input_hash']):
            raise ValueError('Changed baseline input')
        for sign in PLAN['signs']:
            for key,value in [('original',mass),('retained',ledger['retainedKg'])]:
                jobs.append((kg,sign,dt,key,value,pair,old))
    if len(jobs)!=PLAN['max_cases']:
        raise ValueError('Unexpected case grid')
    print('Verified archived inputs. Beginning matched integrations.',flush=True)
    with ProcessPoolExecutor(max_workers=len(jobs),mp_context=mp.get_context('spawn')) as pool:
        outputs = list(pool.map(run,jobs,timeout=PLAN['batch_limit_s']))
    controls = {(v['kg'],v['variant']):v for v in outputs if v['sign']==0}
    for row in outputs:
        kg,sign,name = row['kg'],row['sign'],row['variant']
        expected = archive.get((kg,sign)) if name=='original' else None
        row['audit'] = checks(row,controls[kg,name],inputs[kg],expected)
    repeated = [v['audit']['prior_reproduction'] for v in outputs
                if v['audit']['prior_reproduction'] is not None]
    return dict(scope=__doc__,protocol=PLAN,hashes=hashes,sources_unchanged=hashes==sources()[0],
                baseline_reproduced=len(repeated)==4 and all(repeated),rows=outputs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(data,file=dest)
