"""One finer spatial witness for the declared compliant-receiver probe."""
import argparse,hashlib,json,os,sys
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import compliant_receiver_person as receiver,supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    prior=json.loads((a.input/'summary.json').read_text());baseline=json.loads((a.input/'16-1e-08.json').read_text())
    if prior.get('passed') is not True:p.error('Passing parent probe required')
    a.output.mkdir(parents=True)
    modules=(receiver,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,core,core.geometry)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],a.input/'summary.json',a.input/'16-1e-08.json']
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),limits=dict(cells=[8,32],tolerance=1e-8,horizon_s=.005,velocity_difference_ratio=.75,energy_J=1e-6,closure_m=1e-9),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='Same receiver geometry at 8/16/32 cells, taking physical anchor from the 16-cell parent. Reuses the matching 16-cell result and recomputes both other meshes. Endpoint witness, not full trajectory convergence.')))
    try:
        base=backend.evaluator();evaluate=receiver.evaluator(base);cases={}
        for cells in (8,32):
            ideal,y,duty,_=fixture.initial(cells)
            free=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
            model=receiver.Model(free,tuple(baseline['model']['anchor']));data=asdict(model)
            compatible=json.loads(artifact_json.dumps(data));compatible['base']['drive']['mechanical']['cells']=16
            if compatible!=baseline['model']:raise ValueError('Only cell count may differ from parent probe')
            initial=np.r_[y,0.];initial[22]=.01;evaluate(model,initial,duty,(150.,0.))
            final,report=core.advance(model,initial,.005,mechanical=free.drive.mechanical,evaluate=evaluate,heat_indices=np.r_[np.arange(free.drive_size-9,free.drive_size),free.size-1,model.size-1],clutch=True,caps=(150.,0.),duty=duty,maximum_step=.0005,tolerance=1e-8,method='Radau')
            cases[cells]=dict(model=data,initial=initial.tolist(),final=final.tolist(),report=report)
            (a.output/f'{cells}.json').write_text(artifact_json.dumps(cases[cells]));print(dict(cells=cells,report=report),flush=True)
        coarse=float(np.max(abs(np.array(cases[8]['final'][21:24])-baseline['hook_velocity'])))
        difference=float(np.max(abs(np.array(cases[32]['final'][21:24])-baseline['hook_velocity'])));ratio=difference/coarse
        checks=dict(decreasing_spatial_speed=difference<.75*coarse,energy=max(abs(c['report']['energy_error']) for c in cases.values())<1e-6,closure=max(c['report']['maximum_accepted_cable_closure_m'] for c in cases.values())<1e-9,heat=all(c['final'][-1]>0 for c in cases.values()),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,velocity_difference_m_s=difference,same_geometry_8_16_velocity_difference_m_s=coarse,ratio_to_8_16_difference=ratio)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc))));raise
