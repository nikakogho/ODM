"""Fresh-process, exact-state short continuation probes at service checkpoints."""
import argparse,json,hashlib,subprocess,sys,time
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from scripts import run_n10_service as service


def held_tail(m,env,state,fixed,tolerance):
    """Same absolute-time interval grid as the mission, no state reset."""
    if not state.drive.isolated or state.drive.time<2.3-1e-12:raise ValueError('Actual isolated holding checkpoint required')
    start=state.drive.time;intervals=[]
    while state.drive.time<3.-1e-12:
        before=state.drive.time
        state,row=service.stiff.advance(m,env,state,min(3.,before+.01)-before,fixed=fixed,command=lambda s:0.,clutch_capacity=0.,brake_capacity=None,
            isolated=True,tolerance=tolerance,maximum_step=.001)
        intervals.append(row)
        if row['event'] and row['event'].startswith(('brake_','clutch_')):
            state,_=service.events.transition(m,env,state,row['event'],caps=(0.,None),fixed=fixed,request=0.,isolated=True,bracket_s=1e-8 if tolerance==1e-7 else 5e-9)
        elif row['event']:raise ValueError('Unexpected terminal/electrical event in nominal held tail')
        if state.drive.time<=before or len(intervals)>1000:raise RuntimeError('Held-tail progress failure')
    return state,dict(start_s=start,end_s=state.drive.time,intervals=len(intervals),maximum_interval_energy_J=max(abs(r['energy_error_J']) for r in intervals))


def worker(directory,output):
    if output.exists():raise ValueError('Fresh restart receipt required')
    summary=json.loads((directory/'summary.json').read_bytes())
    if not summary['passed'] or summary.get('scenario')!='nominal':raise ValueError('A passing full nominal service trace is required')
    rows=[];began=time.perf_counter();tail=None
    for name in summary['checkpoints']:
        path=directory/name;raw=path.read_bytes();saved=json.loads(raw)
        for file,digest in saved['source_manifest'].items():
            p=Path(file);p=p if p.is_absolute() else service.restart.ROOT/p
            if not p.resolve().is_relative_to(service.restart.ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Checkpoint source mismatch')
        m,env,state,commands,dt,energy=service.restart.unpack(service.restart.canonical(saved['runtime']))
        if not np.isfinite(saved['length']) or saved['travel'] not in (-.1,.1):raise ValueError('Declared controller target required')
        now=state.drive.time;isolated=saved['isolated']
        if now>=.2-1e-12 and (saved['preload'] is None or abs(saved['preload'])>=5.):raise ValueError('Release requires passed preload')
        if now>=1.8-1e-12:
            stop=saved['stop_check']
            if stop is None or abs(stop['position_error_m'])>=.005 or max(abs(stop['paid_speed_m_s']),abs(stop['payload_speed_m_s']))>=.01:raise ValueError('Brake application requires passed motor stop')
        if now>=.4-1e-12 and (not saved['motion_authorized'] or not saved['release_check']['passed']):raise ValueError('Nominal motion requires passed actual release')
        if now>=2.-1e-12 and (not saved['unload_authorized'] or not saved['holding_check']['passed']):raise ValueError('Motor unloading requires independent brake holding')
        if now>=2.3-1e-12 and saved['unload_authorized'] and not isolated:
            isolated=service.guards.isolation_ready(m,env,state,tuple(saved['fixed']))['passed']
        state=replace(state,drive=replace(state.drive,isolated=isolated,pneumatic_control=service.pneu.Control(release=.2-1e-12<=now<1.8-1e-12)))
        def command(s):
            return service.policy.force(s,length=saved['length'],travel=saved['travel'],mass=m.mechanical.hook_mass+m.mechanical.density/2,
                motion_authorized=saved['motion_authorized'],unload_authorized=saved['unload_authorized'])
        end,receipt=service.stiff.advance(m,env,state,2e-6,fixed=tuple(saved['fixed']),command=command,clutch_capacity=0. if isolated else 120.,brake_capacity=None,
            isolated=isolated,tolerance=saved['tolerance'],maximum_step=1e-6)
        if not receipt['completed_interval'] or abs(receipt['energy_error_J'])>1e-6:raise ValueError('Fresh continuation probe failed')
        rows.append(dict(checkpoint=name,input_sha256=hashlib.sha256(raw).hexdigest(),time_s=now,continued_state=asdict(end),energy_error_J=receipt['energy_error_J']))
        if name=='isolation.json':
            final,tail=held_tail(m,env,state,tuple(saved['fixed']),saved['tolerance'])
            tail['exact_uninterrupted_final_match']=service.restart.canonical(asdict(final))==service.restart.canonical(summary['final'])
            if not tail['exact_uninterrupted_final_match']:raise ValueError('Restarted held tail differs from uninterrupted final state')
    if tail is None:raise ValueError('Missing isolated tail checkpoint')
    result=dict(passed=True,rows=rows,tail=tail,elapsed_s=time.perf_counter()-began,verification_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='All phase loads and 2 microsecond continuations; complete isolated tail versus uninterrupted final state. Not full-mission restart from every phase.')
    output.write_text(service.restart.canonical(result),encoding='utf-8')


def run(directory,output):
    if output.exists():raise ValueError('Fresh output directory required')
    output.mkdir(parents=True);results=[]
    for index in (1,2):
        path=output/f'fresh-{index}.json'
        child=subprocess.run([sys.executable,'-m','scripts.verify_n10_service_restarts',str(directory),'--output',str(path),'--worker'],capture_output=True,text=True,timeout=600)
        (output/f'fresh-{index}.log').write_text(child.stdout+child.stderr,encoding='utf-8')
        if child.returncode:raise RuntimeError('Fresh continuation process failed; see retained log')
        results.append(json.loads(path.read_bytes()))
    exact=results[0]['rows']==results[1]['rows'] and results[0]['tail']==results[1]['tail']
    report=dict(passed=exact,exact_fresh_process_match=exact,checkpoints=len(results[0]['rows']),process_wall_s=[r['elapsed_s'] for r in results],
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),tail=results[0]['tail'],scope=results[0]['scope'])
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report,flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--worker',action='store_true');args=p.parse_args()
    if args.worker:worker(args.directory,args.output)
    else:raise SystemExit(0 if run(args.directory,args.output)['passed'] else 1)
