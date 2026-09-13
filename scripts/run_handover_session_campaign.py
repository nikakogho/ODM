"""Exact nonlinear handover restart, missing-observation refusal and process checks."""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import motion_brake_handover as runner,handover_session as session,artifact_json,event_policy_handoff


def same(a,b):
    return session.contract.canonical(artifact_json.normalize(a))==session.contract.canonical(artifact_json.normalize(b))


def fresh_process(text):
    q=session.unpack(text)[-1]
    expected=runner.run(resume=text,dt_scale=q['dt_scale'],observation_mode=q['observation_mode'],pause_after_steps=3)
    program="import sys; from scripts import handover_session as s,motion_brake_handover as r; text=sys.stdin.read(); q=s.unpack(text)[-1]; result=r.run(resume=text,dt_scale=q['dt_scale'],observation_mode=q['observation_mode'],pause_after_steps=3); print(result['session']['sha256'])"
    child=subprocess.run([sys.executable,'-c',program],input=text,text=True,capture_output=True,check=True,timeout=90)
    return dict(passed=child.stdout.strip()==expected['session']['sha256'],expected_sha256=expected['session']['sha256'],fresh_process_sha256=child.stdout.strip(),input_guard=q['guard'],output_guard=expected['session']['payload']['supervisor']['guard'],interpreter=sys.executable)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);input_path=Path('work/r24-stopping-retrieval-v1/0.0002-1e-08.json');old_path=Path('work/r24-motion-handover-v2/case-0.json')
    paths=[Path(__file__),Path(event_policy_handoff.__file__),event_policy_handoff.ARCHIVE,input_path,old_path]
    sources={**session.sources(),**{str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources));source=json.loads(input_path.read_text());converted,record=event_policy_handoff.transition(source['checkpoint']);source={**source,'checkpoint':converted}
    (a.output/'input-policy-handoff.json').write_text(artifact_json.dumps(record));old=json.loads(old_path.read_text());initial=runner.checkpoint.unpack(artifact_json.dumps(converted))[1].physical;cases=[];began=time.perf_counter()
    try:
        for mode in ('exact','missing'):
            print('Uninterrupted',mode,flush=True);last=[-1.]
            def progress(row):
                if row['time']-last[0]>=.03:last[0]=row['time'];print(mode,row['time'],row['current'],flush=True)
            whole=runner.run(source,observation_mode=mode,progress=progress);rows=whole['trace'];total=len(rows)
            if mode=='exact':
                quiet=next(i+1 for i,r in enumerate(rows) if r.get('disconnect_decision',{}).get('reasons')==['insufficient_dwell'])
                release=next(i+1 for i,r in enumerate(rows) if r['time']==whole['release_time'])
                cuts=sorted(set([1,quiet+3,release,release+3,total]))
            else:cuts=sorted(set([1,total//3,2*total//3,total]))
            prior=0;resume=None;joined=[];receipts=[];process=[]
            for cut in cuts:
                part=runner.run(source if resume is None else None,observation_mode=mode,resume=resume,pause_after_steps=cut-prior)
                resume=artifact_json.dumps(part['session']);joined+=part['trace'];prior=cut;q=part['session']['payload']['supervisor']
                receipts.append(dict(completed_steps=cut,time=part['trace'][-1]['time'],phase=q['phase'],guard=q['guard'],release_time=q['release_time'],session_sha256=part['session']['sha256']))
                print('Restart',mode,cut,q['phase'],q['guard']['quiet_since'],flush=True)
                if mode=='exact' and cut in (quiet+3,release):
                    (a.output/f'{mode}-cut-{cut}.json').write_text(resume)
                    process.append(fresh_process(resume))
            terminal=False
            try:runner.run(resume=resume,observation_mode=mode)
            except ValueError as exc:terminal=str(exc)=='Terminal handover cannot continue'
            checks=dict(exact_session=same(whole['session'],part['session']),exact_physical=same(whole['checkpoint'],part['checkpoint']),exact_trajectory=same(rows,joined),exact_entry=same(initial,whole['initial_physical']),
                        expected_disconnect=whole['ready_to_disconnect']==(mode=='exact'),terminal_rejected=terminal,energy=whole['max_energy_error']<1e-6,
                        body_quiet=all(r['body_speed']<.005 and abs(r['body_height']-.03)<.001 for r in rows),
                        electrical=all(abs(r['current'])<=121 and 42<r['bus']<80 and -9<=r['battery_current']<=90 for r in rows))
            if mode=='exact':
                checks.update(historical_physical=same(whole['checkpoint'],old['checkpoint']),historical_trajectory=same(rows,old['trace']),fresh_processes=all(r['passed'] for r in process) and len(process)==2,
                              dwell_pause=any(r['phase']=='unload' and r['guard']['quiet_since'] is not None for r in receipts),decision_pause=any(r['phase']=='brake_hold' and r['time']==whole['release_time'] for r in receipts),
                              brake_only_final=tuple(rows[-1]['modes'])==(2,0),hold_duration=abs(rows[-1]['time']-whole['release_time']-.02)<1e-12)
            else:
                checks.update(clutch_retained=all(c['clutch_capacity']==1000. for c in whole['commands'][q['initial_commands']:]),missing_cannot_accumulate_dwell=q['guard']['last_sample'] is None and q['guard']['quiet_since'] is None,
                              refused_phase=q['phase']=='refused',both_ports_static_final=tuple(rows[-1]['modes'])==(0,0))
            case=dict(mode=mode,checks=checks,restarts=receipts,process_checks=process,release_time=whole['release_time'],max_energy_error=whole['max_energy_error'],final_observation=rows[-1]);cases.append(case)
            (a.output/f'{mode}.json').write_text(artifact_json.dumps(dict(whole=whole,assessment=case)))
        unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
        report=dict(cases=cases,sources_unchanged=unchanged,passed=unchanged and all(all(c['checks'].values()) for c in cases),elapsed_s=time.perf_counter()-began,scope='Brake-handover supervisor only. Exact-state plant feedback with exact or missing disconnect observations; no full lifecycle rerun, measured hardware or mid-solver restart.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=cases)));raise
