"""Full-stiffness supported-person brake event from an explicit perturbation."""
import argparse,hashlib,os,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import phase_transition_interval as interval,artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);modules=(fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,
        interval,interval.phase,interval.geometry,interval.jacobian,interval.quadrature)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],Path('scripts/test_explicit_friction_phase.py'),Path('scripts/test_phase_transition_interval.py')]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},
        limits=dict(horizon_s=.005,initial_payout_m_s=.001,clutch_Nm=150.,brake_Nm=150.,energy_J=1e-6,closure_m=1e-9,event_time_spatial_s=1e-5,event_time_temporal_s=1e-7,temporal_full_state=1e-4),
        scope='Fresh supported person fixture with imposed 1mm/s payout and exactly synchronous motor/gear rates. Full EA, ideal anchor, instantaneous brake application. Not a continuation from a completed lift or an actuator-delay qualification.')))
    rows=[]
    try:
        evaluate=backend.evaluator();m,y,duty,_=fixture.initial(8);start=time.perf_counter();evaluate(m,y,duty);warm=time.perf_counter()-start
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            m,y,duty,info=fixture.initial(n);r=interval.static.c.geometry(m.drive.mechanical.carrier,y[6])[0]
            y[15]=.001;y[17]=y[15]/r;y[16]=m.drive.gear.ratio*y[17]
            caps=(150.,150.);modes=evaluate(m,y,duty,caps)[1]['modes']
            if modes!=(0,1):raise ValueError('Perturbation must start with clutch locked and brake slipping forward')
            final,report=interval.advance(m,y,.005,mechanical=m.drive.mechanical,base=evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],
                friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=modes,caps=caps,duty=duty,method='Radau',maximum_step=.0005,tolerance=tol)
            row=dict(cells=n,tolerance=tol,initial=y.tolist(),final=final.tolist(),report=report,brake_heat_J=float(final[m.drive_size-1]-y[m.drive_size-1]),body_heat_J=float(final[-1]-y[-1]),
                person_state=final[m.drive_size:-1].tolist(),current_A=float(final[24+6*n]))
            rows.append(row);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('initial','final','person_state')},flush=True)
        spatial=abs(rows[0]['report']['elapsed']-rows[1]['report']['elapsed']);temporal=abs(rows[1]['report']['elapsed']-rows[2]['report']['elapsed'])
        state=float(np.max(abs(np.array(rows[1]['final'])-rows[2]['final'])))
        checks=dict(event=all(len(r['report']['events'])==1 and r['report']['events'][0]['kind']=='zero_slip' and r['report']['events'][0]['port']==1 for r in rows),
            time_spatial=spatial<1e-5,time_temporal=temporal<1e-7,state_temporal=state<1e-4,energy=max(abs(r['report']['energy_error']) for r in rows)<1e-6,
            closure=max(r['report']['accepted_closure_m'] for r in rows)<1e-9,arrested=all(abs(r['report']['slip'][1])<1e-8 for r in rows),
            heat=all(r['brake_heat_J']>0 and r['body_heat_J']>=0 for r in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,event_time_spatial_s=spatial,event_time_temporal_s=temporal,state_temporal=state,warmup_s=warm)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
