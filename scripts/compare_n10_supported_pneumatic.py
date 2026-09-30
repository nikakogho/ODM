"""Strict paired saved-state/event comparison, NOT continuous trajectory proof."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def compare(left,right):
    dense=left.get('comparison_protocol')=='n10-pneumatic-dense-v1'
    if left.get('comparison_protocol')!=right.get('comparison_protocol'):raise ValueError('Matched comparison protocol required')
    for row in (left,right):
        if not row['completed'] or row['failure'] is not None or not row['sources_unchanged']:raise ValueError('Completed conservative source-frozen cases required')
        if any(not Path(name).is_file() or hashlib.sha256(Path(name).read_bytes()).hexdigest()!=value for name,value in row['sources'].items()):raise ValueError('Stale source snapshot')
        if abs(row['final_state']['drive']['time']-.35)>1e-12:raise ValueError('Full declared horizon required')
        if max(abs(f['energy_error_J']) for f in row['frames'])>1e-5:raise ValueError('Global conservation gate failed')
        if dense:
            samples=row.get('samples',[]);grid=np.arange(351)*.001
            if len(samples)!=351 or max(abs(s['time_s']-t) for s,t in zip(samples,grid))>1e-12:raise ValueError('Complete uniform-clock physical samples required')
            if max(abs(s['energy_error_J']) for s in samples)>1e-5:raise ValueError('Dense conservation gate failed')
    for key in ('model','initial_state','exhaust_blocked','sources'):
        if left[key]!=right[key]:raise ValueError('Matched physical case required: '+key)
    a=left['final_state']['events'];b=right['final_state']['events']
    if len(a)!=len(b) or any((x['reason'],x['before'],x['after'])!=(y['reason'],y['before'],y['after']) for x,y in zip(a,b)):raise ValueError('Matched complete event sequence required')
    if len(left['frames'])!=len(right['frames']):raise ValueError('Same saved interval/event order required; use dense common-clock reruns otherwise')
    checks={};errors={}
    def check(name,error,limit):errors[name]=dict(error=float(error),limit=float(limit));checks[name]=bool(error<=limit)
    check('event_time_s',max((abs(x['time']-y['time']) for x,y in zip(a,b)),default=0.),1e-6)
    fields={'time_s':1e-6,'paid_length_m':1e-5,'payload_down_m':1e-5,'payload_speed_m_s':1e-4,'brake_heat_J':1e-4,
            'chamber_pressure_Pa':50.,'reservoir_pressure_Pa':50.,'chamber_temperature_K':.01,'reservoir_temperature_K':.01}
    if left['model'].get('valves') is not None:fields.update(bus_voltage_V=.01,pilot_heat_J=1e-4,supply_fraction=1e-5,exhaust_fraction=1e-5)
    pairs=list(zip(left['frames'],right['frames']))
    if dense:pairs+=list(zip(left['samples'],right['samples']))
    for key,limit in fields.items():check(key,max(abs(x[key]-y[key]) for x,y in pairs),limit)
    force_pairs=[];discontinuous=[]
    for x,y in pairs:
        if dense and x.get('kind')==y.get('kind')=='before_brake_activation' and max(abs(x['piston_position_m']),abs(y['piston_position_m']))<1e-12:
            # Kelvin-Voigt pad damping jumps at x=0. The raw pre-join value
            # can be either one-sided limit from roundoff. Preserve/report it;
            # compare actual right-bracket values AND common-clock samples.
            discontinuous.append(dict(time_s=x['time_s'],left_raw_pad_N=x['pad_force_N'],right_raw_pad_N=y['pad_force_N']))
        else:force_pairs.append((x,y))
    if dense and discontinuous:
        for row in (left,right):
            if sum(f.get('kind')=='after_brake_activation' for f in row['frames'])!=len(discontinuous):raise ValueError('Every discontinuous onset needs a retained right-side bracket')
    for key in ('pad_force_N','brake_torque_Nm'):
        # Torque mapped to tangential force so this is the same force budget.
        factor=1. if key=='pad_force_N' else 1./left['model']['pneumatic']['braking_radius_m']
        normalized=max(abs(x[key]-y[key])*factor/(2.+.005*max(abs(x[key]),abs(y[key]))*factor) for x,y in force_pairs)
        check(key+'_force_budget_fraction',normalized,1.)
    a=left['final_state']['drive'];b=right['final_state']['drive']
    check('final_current_A',abs(a['circuit'][0]-b['circuit'][0]),.01)
    check('final_circuit_energy_counters_J',max(abs(x-y) for x,y in zip(a['circuit'][3:],b['circuit'][3:])),1e-4)
    return dict(passed=all(checks.values()),checks=checks,errors=errors,discontinuous_onset_diagnostics=discontinuous,
                scope=('Uniform 1 ms physical-state samples, smooth event fields and right-side contact brackets. Raw force exactly at discontinuous onset is retained but not a pointwise convergence claim. No spatial, settling, safety or full-system qualification.' if dense else 'Matched saved interval/event states and exact endpoint/event sequence only. Not a dense uniform-clock or spatial convergence test, settling, safety or full-system qualification.'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('left',type=Path);p.add_argument('right',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh comparison output required')
    report=compare(json.loads(args.left.read_text()),json.loads(args.right.read_text()))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    report['inputs']={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in (args.left,args.right)}
    report['comparison_source']={__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print(json.dumps(report))
    if not report['passed']:raise SystemExit(1)
