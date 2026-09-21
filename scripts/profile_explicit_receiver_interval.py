"""Profile an unchanged 5 ms reference interval; profiling is not a speed benchmark."""
import argparse,cProfile,hashlib,io,json,pstats,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json
from scripts import carrier_person_backend as backend,person_event_continuation as motion,finite_transfer_metrics as metrics
from scripts.run_selected_regression import sources


def run(design,input_path,reference,output):
    if output.exists():raise ValueError('Fresh output required')
    files=[design,input_path,reference/'manifest.json',reference/'summary.json',reference/'1e-08.json']
    def snapshot():return {**sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    before=snapshot();model,_=inputs.parse(design.read_bytes())
    y,_,doc=initial.parse(input_path.read_bytes(),model);cmd=doc['command']
    manifest=json.loads(files[2].read_text());summary=json.loads(files[3].read_text());case=json.loads(files[4].read_text())
    if summary.get('passed') is not True or manifest['model']!=artifact_json.normalize(asdict(model)) or manifest['command']!=cmd:
        raise ValueError('Passing exact-model and command reference required')
    if manifest.get('observation_interval_s')!=.005 or case['tolerance']!=1e-8 or case['maximum_step_s']!=.00005 or case['split']!=1:
        raise ValueError('Exact 5 ms reference numerical policy required')
    if case['samples'][0]['physical']!=y.tolist():raise ValueError('Exact original state required')
    for filename,digest in manifest['sources'].items():
        path=Path(filename)
        if path.suffix=='.py' and not path.name.startswith('test_') and path.name not in ('run_selected_regression.py','run_rotating_regression.py','compare_explicit_receiver_mesh.py'):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Reference physics implementation changed')
    output.mkdir(parents=True)
    evaluate=initial.receiver.evaluator(backend.evaluator());d=model.base.drive_size
    heat=np.r_[np.arange(d-9,d),model.size-2,model.size-1]
    # Compile/setup is separately timed, outside the warm integration profile.
    start=time.perf_counter();evaluate(model,y,float(cmd['duty']),tuple(cmd['capacities_Nm']),
        **{key:cmd[key] for key in ('connected','isolated','dump')});warmup=time.perf_counter()-start
    profiler=cProfile.Profile();start=time.perf_counter()
    state,report=profiler.runcall(motion.advance,model,motion.State(tuple(map(float,y))),.005,
        mechanical=model.base.drive.mechanical,base=evaluate,heat_indices=heat,friction_heat_indices=(d-2,d-1),
        duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
        **{key:cmd[key] for key in ('connected','isolated','dump')},maximum_step=.00005,tolerance=1e-8,method='Radau',record_intervals=True)
    elapsed=time.perf_counter()-start;profiler.dump_stats(str(output/'profile.pstats'))
    stream=io.StringIO();stats=pstats.Stats(profiler,stream=stream);stats.sort_stats('cumulative').print_stats(60)
    (output/'profile.txt').write_text(stream.getvalue(),encoding='utf-8')
    expected=case['samples'][1];errors=metrics.compare_temporal_states(model.base.drive.mechanical,state.physical,expected['physical'])
    checks=dict(exact_state=artifact_json.normalize(asdict(state))==expected,
        energy=abs(report['energy_error'])<1e-6,
        closure=all(row['accepted_closure_m']<1e-9 for row in report['intervals']),
        unchanged_sources=before==snapshot())
    result=dict(passed=all(checks.values()),checks=checks,errors=errors,warmup_s=warmup,profiled_elapsed_s=elapsed,
        state=asdict(state),report=report,source_manifest=before,
        scope='Warm profiled reference interval, exact complete state comparison. Profiler overhead included; not a speedup benchmark or a new numerical policy.')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('state','report','source_manifest')},flush=True)
    if not result['passed']:raise RuntimeError('Profile reference parity failed')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','input','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();run(a.design,a.input,a.reference,a.output)
