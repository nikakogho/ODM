"""Preflight actual initial body geometry and compile without advancing launch state."""
import argparse, hashlib, json, time
from dataclasses import asdict, replace
from pathlib import Path
import numpy as np
from scripts import n06_launch as launch, artifact_json
from work import n10_mission_body_review as body


def preflight(config):
    c=config['input'];prepared=body.geometry(c);m,q,*_=prepared
    row=dict(time=0.,phase='initial-geometry-only',q=q.tolist(),straps=[],
        person_travel_m=0.,fixed_coordinates=list(range(6)),support_N={})
    result=body.frame(c,prepared,row)
    return dict(passed=not result['overlaps'],body_review=result,
        scope='Initial rigid-box body clearance only; not dynamics, all-pair CAD, mounts or human fit.')


def run(config_path,output,tolerance):
    if output.exists():raise ValueError('Fresh warmed launch directory required')
    c=json.loads(config_path.read_bytes());before=launch.sources()
    own={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in
         (Path(__file__),config_path,Path(body.__file__),Path('work/n11_body_package_screen.py'))}
    check=preflight(c)
    if not check['passed']:raise ValueError('Initial body/equipment proxy overlap; launch inhibited')
    start=time.perf_counter();m,base,s,fixed,_=launch.initial(c)
    env=launch.Environment(base,c,dict(phase='loaded',launch_exited=False))
    original=launch.a.restart.canonical(asdict(s))
    print(dict(phase='cold_compile_only',initial_body_clearance=True),flush=True)
    for locks in (fixed,(*fixed,*range(7,7+3*m.mechanical.cells))):
        launch.a.h.system(m,s.drive,env,locks)
        drive=replace(s.drive,mode='free',isolated=False)
        y,rhs,_=launch.a.d.interval(m,drive,fixed=locks,environment=env,request=0.,
            clutch_capacity=0.,brake_capacity=0.,_event_probe=True)
        if not np.all(np.isfinite(rhs(y))):raise ValueError('Nonfinite warmup rates')
    elapsed=time.perf_counter()-start
    if original!=launch.a.restart.canonical(asdict(s)) or before!=launch.sources():raise ValueError('Warmup changed state/source')
    if elapsed>240:raise RuntimeError('Separate cold compilation exceeded 240 second review budget')
    print(dict(phase='compiled_without_advancing_state',elapsed_s=elapsed),flush=True)
    result=launch.run(output,config=c,tolerance=tolerance)
    receipt=dict(scope=__doc__,warmup_s=elapsed,physical_state_unchanged=True,
        physical_interval_budget_s=120.,preflight=check,source_manifest=own,
        sources_unchanged=before==launch.sources() and all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in own.items()))
    (output/'warmup-and-preflight.json').write_text(artifact_json.dumps(receipt),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);a=p.parse_args()
    r=run(a.config,a.output,a.tolerance);raise SystemExit(0 if r['numerical_pass'] and r['expected_outcome'] else 1)
