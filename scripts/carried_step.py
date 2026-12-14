"""Coarse-step cross-check of the two retained 120 kg cases, without rerunning the primary."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path

from scripts import carried_balance as primary

ROOT = primary.ROOT
RECEIPT = ROOT/'project/carried-balance.json'
EXPECTED = '607c7890e631fae5d0d9795815768631f0c77f2e1dacb8725c46bb76f7fbcd6e'
COARSE, FINE = .0005, .00025
LIMITS = primary.b.nominal.rows.LIMITS


def source():
    hashes,pair,refs,_,ledger = primary.sources()
    raw = RECEIPT.read_bytes()
    prior = json.loads(raw)
    if (sha256(raw).hexdigest()!=EXPECTED or hashes!=prior['hashes']
            or not prior['baseline_reproduced'] or not prior['sources_unchanged']):
        raise ValueError('Primary result changed')
    old = refs[120,COARSE]
    if any(old[k]!=refs[120,FINE][k] for k in ('name','input_hash','initialization_hash')):
        raise ValueError('Incompatible archived inputs or starting states')
    original = json.loads((primary.b.study.span_replay.TRACES/old['trace_file']).read_bytes())
    primary.b.study.span_replay.verify_trace(original,old)
    fine = [r for r in prior['rows'] if r['kg']==120 and r['variant']=='retained']
    cfg = primary.configuration(original['inputs'],ledger['retainedKg'])
    if [r['sign'] for r in fine]!=[0,1] or any(
            r['dt_s']!=FINE or r['case']['input_hash']!=primary.b.digest(cfg)
            or r['equipment_kg']!=ledger['retainedKg'] for r in fine):
        raise ValueError('Changed retained inputs')
    return pair,old,original['inputs'],fine


def compare(coarse,fine):
    a,b = coarse['case'],fine['case']
    diff = primary.b.delta
    rise = diff(a['achieved_rise_m'],b['achieved_rise_m'])
    return dict(same_inputs=a['input_hash']==b['input_hash'],
                same_start=a['initialization_hash']==b['initialization_hash']
                           and coarse['setting_hash']==fine['setting_hash'],
                same_outcome=all(a[k]==b[k] for k in ('completed','terminal_state','fault_code')),
                same_share_decision=a['checks']['row_share']==b['checks']['row_share'],
                same_load_decision=a['checks']['both_loaded']==b['checks']['both_loaded'],
                same_mission_checks=a['mission_checks']==b['mission_checks'],
                minimum_share_change=diff(a['support']['minimum_share'],b['support']['minimum_share']),
                peak_angle_change_rad=diff(a['peak_sampled_rad'],b['peak_sampled_rad']),
                achieved_rise_change_m=rise,
                rise_comparison=None if rise is None else abs(rise)<=LIMITS['absolute_achieved_rise_difference_m'],
                peak_tension_comparison=None)


def report():
    pair,old,inputs,fine = source()
    jobs = [(120,r['sign'],COARSE,'retained',r['equipment_kg'],pair,old) for r in fine]
    with ProcessPoolExecutor(max_workers=2,mp_context=mp.get_context('spawn')) as pool:
        coarse = list(pool.map(primary.run,jobs,timeout=650))
    for candidate,reference in zip(coarse,fine,strict=True):
        candidate['audit'] = primary.checks(candidate,coarse[0],inputs,None)
        candidate['fine_minus_coarse'] = compare(candidate,reference)
    source()
    return dict(scope=__doc__,primary_sha256=EXPECTED,script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                primary_dt_s=FINE,coarse_dt_s=COARSE,case_limit_s=600,rows=coarse,
                limits=LIMITS,peak_tension_note='Primary reduced record has no peak tension. Full step agreement remains unverified.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Fresh output required')
    payload = json.dumps(report(),indent=2,allow_nan=False)
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        print(payload,file=stream)
