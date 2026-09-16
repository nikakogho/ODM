"""Full-stiffness, powered-interface transverse cable disturbance campaign."""
import argparse,hashlib,json,math,sys,time,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import directional_drive_candidate as d,supported_scenario_inputs as inputs,compiled_continuation as cp,artifact_json

def case(n,step,method,mode='brake'):
    if mode not in ('brake','powered'):raise ValueError('Explicit brake or powered mode')
    data=inputs.example();data['mechanical']['cells']=n
    if mode=='powered':data['gear']['ratio']=25.
    m,s,_=inputs.initial(data);y=np.array(s.physical);x=(np.arange(n)+.5)/n;size=14+6*n;duty=.05;caps=(0.,150.)
    # Cell-averaged smooth transverse velocity, zero endpoint velocities.
    v=y[14+3*n:14+6*n].reshape(n,3);v[:,0]=.02*np.sinc(.5/n)*np.sin(np.pi*x);v[:,2]=.01*np.sinc(1./n)*np.sin(2*np.pi*x)
    if mode=='powered':
        c=m.gear.circuit;reaction=float(d.drive.evaluate(m,y,caps=(0.,150.))[1]['port_forces'][1]);current=reaction/(m.gear.ratio*c.kt);resistance=c.motor_resistance+c.esc_resistance;ocv=y[size+5]
        bus=(ocv+math.sqrt(ocv**2-4*c.battery_resistance*resistance*current**2))/2
        y[size]=current;y[size+3]=reaction/m.gear.mesh_stiffness;y[size+4]=bus;duty=float(resistance*current/bus-.01);caps=(1000.,0.)
    s=replace(s,physical=tuple(y));energy=d.h.accounted(m,s);trace=[];maximum=0.;began=time.perf_counter()
    for _ in range(round(.01/step)):
        s,report=d.advance(m,s,step,duty=duty,clutch_capacity=caps[0],brake_capacity=caps[1],tolerance=1e-9,method=method)
        _,row=d.drive.evaluate(m,s.physical,duty,caps=caps);maximum=max(maximum,abs(d.h.accounted(m,s)-energy))
        trace.append(dict(time=s.time,body=list(s.physical[:6]),hook=list(s.physical[8:14]),current=s.physical[size],load_port_torque=row['port_forces'][0 if mode=='powered' else 1],paid_length=s.physical[6],payout_speed=s.physical[7]))
    return dict(cells=n,step=step,method=method,mode=mode,physical=s.physical,trace=trace,maximum_energy_error=maximum,elapsed_s=time.perf_counter()-began,configuration=data,modes=s.modes)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--mode',choices=('brake','powered'),default='brake');q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True)
    files=[Path(__file__),Path(d.__file__),Path(d.sparse.__file__),Path(d.flux.__file__),Path(inputs.__file__),Path('scripts/test_directional_drive_candidate.py'),Path('scripts/impedance_ale_candidate.py'),Path('scripts/implicit_flux_trial.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (q.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),mode=q.mode,prospective_limits=dict(endpoint_state=.001,cable_velocity_rms=.002,load_port_torque=.1,time_state=1e-5,energy=1e-6))))
    rows=[]
    try:
        for n,step,method in [(16,.0002,'Radau'),(32,.0002,'Radau'),(64,.0002,'Radau'),(64,.0001,'Radau'),(64,.0002,'BDF')]:
            r=case(n,step,method,q.mode);rows.append(r);(q.output/f'{n}-{step}-{method}.json').write_text(artifact_json.dumps(r));print({k:v for k,v in r.items() if k not in ('physical','trace','configuration')},flush=True)
        errors=[]
        for a,b in zip(rows[:2],rows[1:3]):
            n=a['cells'];av=np.asarray(a['physical'][14+3*n:14+6*n]).reshape(n,3);bv=np.asarray(b['physical'][14+6*n:14+12*n]).reshape(n,2,3).mean(axis=1)
            errors.append(dict(cells=[n,2*n],endpoint=max(max(float(np.max(abs(np.asarray(x[key])-y[key]))) for key in ('body','hook')) for x,y in zip(a['trace'],b['trace'])),velocity_rms=float(np.sqrt(np.mean((av-bv)**2))),load_port=max(abs(x['load_port_torque']-y['load_port_torque']) for x,y in zip(a['trace'],b['trace']))))
        temporal=max(float(np.max(abs(np.asarray(rows[2]['physical'])-r['physical']))) for r in rows[3:])
        with (q.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_directional_drive_candidate'))
        checks=dict(endpoint=errors[-1]['endpoint']<.001,velocity_rms=errors[-1]['velocity_rms']<.002,load_port=errors[-1]['load_port']<.1,time_solver=temporal<1e-5,energy=max(r['maximum_energy_error'] for r in rows)<1e-6,modes=all(r['modes']==((0,2) if q.mode=='powered' else (2,0)) for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        if q.mode=='powered':checks['actual_retraction']=all(r['physical'][6]<1 and r['physical'][7]<0 and r['physical'][1]>0 for r in rows)
        report=dict(passed=all(checks.values()),checks=checks,mesh_errors=errors,time_solver_error=temporal,tests_run=tests.testsRun,mode=q.mode,scope='10 ms full-stiffness transverse cable; explicitly selected brake-held or preloaded connected powered mode. No startup, slack, rotation, guide or full-duty qualification.')
        (q.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
