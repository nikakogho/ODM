"""One reviewed exact-state suffix for a full-case capacity-campaign timeout.

Reuses the unchanged campaign integration function. No reinitialization,
impulse, tolerance change or brake-rating change. Original timeout remains
retained. Restricted to its still-held, no-event accepted prefix; no implicit
reset of a pending event or slack history is allowed.
"""
from pathlib import Path
from dataclasses import asdict
import argparse,hashlib,json,time
from scripts import artifact_json,n09_held_response as held,n09_brake_only_tangent as tangent
from work import n09_capacity_campaign as campaign,n09_branch_matrix_probe as loader


def combine(prefix,suffix):
    prefix=artifact_json.normalize(prefix);suffix=artifact_json.normalize(suffix)
    if prefix['final_state']!=suffix['initial_state']:raise ValueError('Exact complete physical join required')
    for key in ('input','model','environment','sources','tolerance','energy_gate_J'):
        if prefix[key]!=suffix[key]:raise ValueError('Unchanged suffix '+key+' required')
    if prefix['events'] or prefix['final_state']['modes']!=[2,0]:raise ValueError('Only pre-event held prefix supported')
    if not all(r['sources_unchanged'] and r['energy_passed'] for r in (prefix,suffix)):raise ValueError('Conservative source-frozen pieces required')
    if not suffix['uniform_samples'] or suffix['uniform_samples'][0]['time_s']!=prefix['accepted_end_s']:raise ValueError('Exact suffix boundary observation required')
    for key in ('q','v'):
        if suffix['uniform_samples'][0][key]!=prefix['final_state']['drive'][key]:raise ValueError('Full boundary observation required')
    samples=prefix['uniform_samples']+suffix['uniform_samples'][1:]
    expected=[i*.01 for i in range(round(suffix['accepted_end_s']/.01)+1)]
    if len(samples)!=len(expected) or any(abs(s['time_s']-t)>1e-9 for s,t in zip(samples,expected)):raise ValueError('Complete unique observation clock required')
    peaks={k:max(prefix['peaks'].get(k,0.),suffix['peaks'].get(k,0.)) for k in prefix['peaks'].keys()|suffix['peaks'].keys()}
    # The suffix reports energy relative to its own exact initial state. The
    # triangle bound with the original prefix retains the whole-case gate.
    peaks['energy_error_J']=prefix['peaks']['energy_error_J']+suffix['peaks']['energy_error_J']
    return {**suffix,'initial_state':prefix['initial_state'],'uniform_samples':samples,
        'states':prefix['states']+suffix['states'][1:],'intervals':prefix['intervals']+suffix['intervals'],
        'peaks':peaks,'energy_error_is_conservative_join_bound':True,'energy_passed':peaks['energy_error_J']<=prefix['energy_gate_J'],
        'wall_s':prefix['wall_s']+suffix['wall_s'],'retained_original_failure':prefix['failure']}


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh continuation required')
    prefix,m,e,start,fixed=loader.load(args.input)
    if prefix['failure']!="RuntimeError('Full capacity campaign case review budget')" or prefix['completed'] or prefix['sources']!=campaign.sources():
        raise ValueError('Exact unchanged campaign whole-case timeout required')
    if prefix['events'] or prefix['final_state']['modes']!=[2,0]:raise ValueError('Only pre-event held prefix supported')
    args.output.mkdir();began=time.perf_counter();a=loader.cp.a
    protocol=dict(scope=__doc__,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
        driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),additional_case_budget_s=600.,
        rationale='Completed baseline release/recapture; finish one full-case temporal comparison from an accepted boundary, not another solver-method search',
        original_case_wall_s=prefix['wall_s'],physical_origin_state=asdict(start))
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    y,rhs,_=a.d.interval(m,start.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    with held.installed():rhs(y)
    prepared=tangent.Prepared(m,e,start.drive,fixed);prepared.evaluate(m,e,start.drive,fixed,False)
    warm=time.perf_counter()-began;out=args.output/'suffix';out.mkdir()
    suffix=campaign.run(prefix,m,e,start,fixed,prefix['tolerance'],out,prefix['sources'])
    # run() already retains raw states before any comparison/reporting step.
    result=combine(prefix,suffix);result['continuation_review']={**protocol,'warmup_s':warm,'new_driver_wall_s':time.perf_counter()-began}
    result['wall_s']+=warm
    (args.output/'combined.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    baseline=json.loads(args.baseline.read_text());comparison=campaign.comparison(baseline,result) if result['completed'] and result['energy_passed'] else None
    (args.output/'comparison.json').write_text(artifact_json.dumps(comparison),encoding='utf-8')
    print(dict(completed=result['completed'],failure=result['failure'],energy_passed=result['energy_passed'],comparison=comparison,wall_s=result['wall_s']),flush=True)


if __name__=='__main__':main()
