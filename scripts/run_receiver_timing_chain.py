"""Sequential file-backed timing chain in one interpreter.

Reuses in-memory compiled kernels, not cached physical states. Every component
still reads its predecessor's saved files and applies its own validation.
"""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import runpy
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.brake_capacity_profile import Profile,schedule_steps
from scripts.run_selected_regression import sources
from scripts.receiver_brake_trace import application_timing

COMPONENTS=('run_receiver_moving_brake','audit_receiver_brake','run_receiver_unload',
            'audit_unloading_states','run_finite_support_handover','audit_finite_support_handover')


def compare_unload(reference,candidate):
    rows=[]
    for filename in ('1e-07.json','1e-08.json'):
        left=(Path(reference)/filename).read_bytes();right=(Path(candidate)/filename).read_bytes()
        rows.append(dict(file=filename,identical=left==right,reference_sha256=hashlib.sha256(left).hexdigest(),candidate_sha256=hashlib.sha256(right).hexdigest()))
    return dict(passed=all(row['identical'] for row in rows),cases=rows,scope='Exact complete unloading case bytes only; no universal in-process equivalence claim.')


def run_component(name,arguments,log_path):
    if name not in COMPONENTS or not isinstance(arguments,list) or any(not isinstance(x,str) for x in arguments):
        raise ValueError('Explicit supported component and string arguments required')
    previous=sys.argv
    try:
        sys.argv=[f'scripts/{name}.py',*arguments]
        with Path(log_path).open('w',encoding='utf-8') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            try:runpy.run_path(f'scripts/{name}.py',run_name='__main__')
            except SystemExit as exc:
                if exc.code not in (None,0):raise RuntimeError(f'{name} exited with {exc.code}') from exc
    finally:
        sys.argv=previous


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('design','settling','origin','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--brake-delay',type=float,default=.04);p.add_argument('--brake-rise',type=float,default=.04)
    p.add_argument('--duration',type=float,default=.08);p.add_argument('--guard-steps',type=int,default=30)
    p.add_argument('--existing-brake',type=Path)
    p.add_argument('--reference-unload',type=Path)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh chain output required')
    schedule_steps(Profile(delay_s=a.brake_delay,rise_s=a.brake_rise),a.duration)
    if not 12<=a.guard_steps<=100:p.error('Bounded guard window required')
    files=[a.design,a.settling,a.origin]
    if a.existing_brake is not None:
        timing=application_timing(json.loads((a.existing_brake/'manifest.json').read_text()))
        if timing['profile']!=Profile(delay_s=a.brake_delay,rise_s=a.brake_rise) or timing['duration']!=a.duration:p.error('Existing brake must match the exact requested timing profile')
        files+=list(a.existing_brake.glob('*.json'))
    if a.reference_unload is not None:
        files+=[a.reference_unload/name for name in ('1e-07.json','1e-08.json','summary.json')]
        if json.loads((a.reference_unload/'summary.json').read_text()).get('probe_passed') is not True:p.error('Passing fresh-process unload reference required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    manifest=snapshot();a.output.mkdir(parents=True);began=time.perf_counter();completed=[]
    common=['--design',str(a.design),'--origin',str(a.origin)]
    root=a.output
    brake=a.existing_brake if a.existing_brake is not None else root/'brake'
    jobs=[
        (COMPONENTS[0],common+['--settling',str(a.settling),'--brake-delay',str(a.brake_delay),'--brake-rise',str(a.brake_rise),'--duration',str(a.duration)],'brake'),
        (COMPONENTS[1],common+['--settling',str(a.settling),'--input',str(brake)],'brake-audit'),
        (COMPONENTS[2],common+['--input',str(brake),'--brake-audit',str(root/'brake-audit'/'summary.json')],'unload'),
        (COMPONENTS[3],common+['--input',str(root/'unload'),'--parent',str(brake)],'unload-audit'),
        (COMPONENTS[4],common+['--input',str(root/'unload'),'--audit',str(root/'unload-audit'/'summary.json'),'--guard-steps',str(a.guard_steps)],'handover'),
        (COMPONENTS[5],common+['--input',str(root/'handover'),'--parent',str(root/'unload')],'handover-audit'),
    ]
    if a.existing_brake is not None:jobs=jobs[1:]
    (root/'manifest.json').write_text(json.dumps(dict(source_manifest=manifest,commands=[dict(component=name,arguments=arguments+['--output',str(root/label)],label=label) for name,arguments,label in jobs],reused_brake=None if a.existing_brake is None else str(a.existing_brake.resolve())),indent=2),encoding='utf-8')
    try:
        for name,arguments,label in jobs:
            arguments+=['--output',str(root/label)];started=time.perf_counter()
            print(dict(starting=label,elapsed_s=started-began),flush=True)
            run_component(name,arguments,root/f'{label}.log')
            path=root/label/'summary.json';result=json.loads(path.read_text())
            if result.get('passed',result.get('probe_passed')) is not True:raise RuntimeError(f'{label} did not pass its declared checks')
            completed.append(dict(component=name,arguments=arguments,summary=str(path.resolve()),summary_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),elapsed_s=time.perf_counter()-started))
            if label=='unload' and a.reference_unload is not None:
                comparison=compare_unload(a.reference_unload,root/'unload')
                (root/'fresh-process-comparison.json').write_text(json.dumps(comparison,indent=2),encoding='utf-8')
                if not comparison['passed']:raise RuntimeError('Shared-session unloading differs from the fresh-process reference')
            print(dict(completed=label,elapsed_s=completed[-1]['elapsed_s']),flush=True)
        unchanged=manifest==snapshot()
        report=dict(passed=unchanged,components=completed,reused_brake=None if a.existing_brake is None else str(a.existing_brake.resolve()),sources_unchanged=unchanged,source_manifest=manifest,elapsed_s=time.perf_counter()-began,disconnected=json.loads((root/'handover'/'summary.json').read_text())['disconnected'],scope='Sequential saved-state component checks with shared in-memory compiled kernels. A valid refusal need not disconnect. Not an independent model, hardware qualification or full regression.')
        (root/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
        print({k:v for k,v in report.items() if k not in ('components','source_manifest')})
        if not unchanged:raise RuntimeError('Timing-chain source drift')
    except Exception as exc:
        (root/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed=completed,elapsed_s=time.perf_counter()-began),indent=2),encoding='utf-8')
        raise
