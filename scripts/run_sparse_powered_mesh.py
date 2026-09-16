"""Prospective short full-stiffness powered mesh and time/solver comparison."""
import argparse, hashlib, json, math, sys, time
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import sparse_interval_backend as sparse, supported_scenario_inputs as inputs, compiled_continuation as cp, artifact_json

def case(n,step,method):
    config=inputs.example();config['mechanical']['cells']=n;config['gear']['ratio']=25.
    m,s,_=inputs.initial(config);size=14+6*n;y=np.array(s.physical);c=m.gear.circuit
    reaction=float(sparse.h.drive.evaluate(m,y,caps=(0.,150.))[1]['port_forces'][1])
    current=reaction/(m.gear.ratio*c.kt);power=(c.motor_resistance+c.esc_resistance)*current**2;ocv=y[size+5]
    bus=(ocv+math.sqrt(ocv**2-4*c.battery_resistance*power))/2
    duty=(c.motor_resistance+c.esc_resistance)*current/bus
    y[size]=current;y[size+3]=reaction/m.gear.mesh_stiffness;y[size+4]=bus
    s=replace(s,physical=tuple(y));energy=sparse.h.accounted(m,s);trace=[];maximum=0.;began=time.perf_counter()
    for i in range(round(.005/step)):
        # Identical constant voltage increment across all meshes and partitions.
        s,report=sparse.advance(m,s,step,duty=float(duty+.01),clutch_capacity=1000.,brake_capacity=0.,method=method,tolerance=1e-9)
        row=sparse.h.drive.evaluate(m,np.array(s.physical),float(duty+.01),caps=(1000.,0.))[1]
        maximum=max(maximum,abs(sparse.h.accounted(m,s)-energy))
        trace.append(dict(time=s.time,height=s.physical[1],velocity=s.physical[4],paid=s.physical[6],payout=s.physical[7],current=s.physical[size],modes=s.modes,port_forces=list(row['port_forces'])))
    return dict(cells=n,step=step,method=method,trace=trace,final=list(s.physical),maximum_energy_error=maximum,elapsed_s=time.perf_counter()-began,config=config)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True);files=[Path(__file__),Path(sparse.__file__),Path(inputs.__file__)]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (q.output/'manifest.json').write_text(json.dumps(dict(sources=sources,runtime=cp.runtime(),prospective_limits=dict(position_m=1e-4,velocity_m_s=.001,port_torque_Nm=.1,time_state=1e-5,energy_J=1e-6)),indent=2));rows=[]
    try:
        for n,step,method in [(8,.0002,'Radau'),(16,.0002,'Radau'),(32,.0002,'Radau'),(64,.0002,'Radau'),(64,.0001,'Radau'),(64,.0002,'BDF')]:
            r=case(n,step,method);rows.append(r);(q.output/f'{n}-{step}-{method}.json').write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items() if k not in ('trace','final','config')},flush=True)
        errors=[]
        for a,b in zip(rows[:3],rows[1:4]):
            errors.append(dict(cells=[a['cells'],b['cells']],position=max(abs(x['height']-y['height']) for x,y in zip(a['trace'],b['trace'])),velocity=max(abs(x['velocity']-y['velocity']) for x,y in zip(a['trace'],b['trace'])),port=max(float(np.max(abs(np.array(x['port_forces'])-y['port_forces']))) for x,y in zip(a['trace'],b['trace']))))
        time_error=max(float(np.max(abs(np.array(rows[3]['final'])-r['final']))) for r in rows[4:])
        checks=dict(finest_position=errors[-1]['position']<1e-4,finest_velocity=errors[-1]['velocity']<.001,finest_port=errors[-1]['port']<.1,time_and_solver=time_error<1e-5,energy=max(r['maximum_energy_error'] for r in rows)<1e-6,modes=all(tuple(t['modes'])==(0,2) for r in rows for t in r['trace']),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,mesh_errors=errors,time_solver_full_state_error=time_error,scope='5 ms preloaded 160 kg full-stiffness vertical motion only; no startup, stop, guide, slack or full-duty qualification')
        (q.output/'summary.json').write_text(artifact_json.dumps(report));print(report,flush=True);raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_cases=len(rows)),indent=2));raise
