"""Fresh full-stiffness compliant receiver scenario, not retrofit of a live state."""
import argparse,hashlib,os,sys,unittest
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import compliant_receiver_person as receiver,supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    modules=(receiver,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,core,core.geometry)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],Path('scripts/test_compliant_receiver_person.py')]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    limits=dict(duration_s=.005,receiver_stiffness_N_m=1e5,receiver_damping_N_s_m=10.,initial_terminal_speed_m_s=.01,energy_J=1e-6,closure_m=1e-9,spatial_position_m=1e-4,spatial_speed_m_s=1e-3,temporal_full_state=1e-4)
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),limits=limits,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='Fresh 120+40kg supported reference with ideal anchor removed, finite preloaded three-axis receiver, 10mm/s terminal velocity perturbation. Existing terminal mass retained exactly once. No capture, retention failure, wall/substrate model or real safety validation.')))
    rows=[]
    try:
        base=backend.evaluator();evaluate=receiver.evaluator(base)
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            ideal,y,duty,_=fixture.initial(n);reaction=base(ideal,y,duty,(150.,0.))[1]['anchor_reaction']
            free=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
            model=receiver.Model(free,tuple(map(float,y[18:21]+reaction/1e5)))
            initial=np.r_[y,0.];initial[22]=.01
            final,report=core.advance(model,initial,.005,mechanical=free.drive.mechanical,evaluate=evaluate,heat_indices=np.r_[np.arange(free.drive_size-9,free.drive_size),free.size-1,model.size-1],clutch=True,caps=(150.,0.),duty=duty,maximum_step=.0005,tolerance=tol,method='Radau')
            _,before=evaluate(model,initial,duty,(150.,0.));_,after=evaluate(model,final,duty,(150.,0.))
            row=dict(cells=n,tolerance=tol,model=asdict(model),initial=initial.tolist(),final=final.tolist(),report=report,receiver_heat_J=float(final[-1]),receiver_force=after['receiver_force'],receiver_potential_J=after['receiver_potential'],energy_error=float(after['accounted']+report['numerical_defect']-before['accounted']),hook_position=final[18:21].tolist(),hook_velocity=final[21:24].tolist(),person_position=final[free.drive_size:free.drive_size+3].tolist())
            rows.append(row);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('initial','final','model')},flush=True)
        position=max(float(np.max(abs(np.array(rows[0][key])-rows[1][key]))) for key in ('hook_position','person_position'))
        speed=float(np.max(abs(np.array(rows[0]['hook_velocity'])-rows[1]['hook_velocity'])))
        temporal=float(np.max(abs(np.array(rows[1]['final'])-rows[2]['final'])))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_compliant_receiver_person'))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<1e-6,closure=max(r['report']['maximum_accepted_cable_closure_m'] for r in rows)<1e-9,heat=all(r['receiver_heat_J']>0 for r in rows),spatial_position=position<1e-4,spatial_speed=speed<1e-3,temporal=temporal<1e-4,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial_position_m=position,spatial_speed_m_s=speed,temporal_full_state=temporal,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
