"""Short common-runtime inlet fault from a real charged service checkpoint.

Retain the motor request for 20 ms; inject only regulator-fail-open. This is
not a continuing service-controller mission or a protected safe outcome.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import continue_n10_service_cycle as cycle,artifact_json


def run(parent,output):
    if output.exists():raise ValueError('Fresh fault experiment required')
    output.mkdir();raw=parent.read_bytes();cp=json.loads(raw);cycle.provenance.verify(cp['source_manifest'])
    c=cycle.core;m,env,state,schedule,_,energy=c.restart.unpack(c.restart.canonical(cp['runtime']))
    if m.caliper_bank is None or not cp['motion_authorized'] or cp['isolated']:raise ValueError('Charged authorized bank required')
    sources={**cycle.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    protocol=dict(scope=__doc__,sources=sources,parent_sha256=hashlib.sha256(raw).hexdigest(),
                  case_budget_s=600,tolerances=[1e-7,1e-8],event_gate_s=1e-5,
                  energy_gate_J=1e-5,mass_gate_kg=1e-10,hardware_qualified=False)
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    before=asdict(state);initial=replace(state,drive=replace(state.drive,bank_regulator_fault='open'))
    expected=asdict(initial);expected['drive']['bank_regulator_fault']='healthy'
    if expected!=before:raise ValueError('Fault must not reset physical state')
    began=time.perf_counter();cases=[]
    for tol in protocol['tolerances']:
        samples=[]
        final,row=c.stiff.advance(m,env,initial,.02,fixed=tuple(cp['fixed']),request=schedule[0]['request'],
            clutch_capacity=120.,brake_capacity=None,isolated=False,tolerance=tol,maximum_step=.001)
        error=c.h.accounted(m,final)+env.potential(final.drive.q)-energy
        residuals=c.d.bank_law.pressure_margins(m.caliper_bank,final.drive.bank_state)
        mass=c.d.bank_law.mass_accounted(m.caliper_bank,final.drive.bank_state)-c.d.bank_law.mass_accounted(m.caliper_bank,initial.drive.bank_state)
        checks=dict(inlet_terminal=row['event']=='bank_manifold_overpressure',
            actual_terminal=initial.drive.time<final.drive.time<initial.drive.time+.02,
            inlet_root=abs(residuals[0])<1e-4,chambers_below_limit=bool(min(residuals[1:])>0.),
            energy=abs(error)<=1e-5,mass=abs(mass)<=1e-10)
        result=dict(tolerance=tol,checks=checks,passed=all(checks.values()),initial=asdict(initial),final=asdict(final),interval=row,
            pressure_margins_Pa=residuals.tolist(),energy_error_J=error,mass_error_kg=mass)
        cases.append(result);(output/('fault-'+str(tol)+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8')
        print(dict(tolerance=tol,passed=result['passed'],event=row['event'],time_s=final.drive.time),flush=True)
    event_error=abs(cases[0]['final']['drive']['time']-cases[1]['final']['drive']['time'])
    unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items())
    result=dict(passed=all(r['passed'] for r in cases) and event_error<=1e-5 and unchanged,
        cases=[{k:v for k,v in r.items() if k not in ('initial','final','interval')} for r in cases],event_time_error_s=event_error,
        sources_unchanged=unchanged,elapsed_s=time.perf_counter()-began,scope=__doc__,physical_outcome='Unprotected inlet overpressure; rejected device outcome')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raise SystemExit(0 if run(a.parent,a.output)['passed'] else 1)
