"""Physical startup restarts inside guard dwell, release boundary and hold."""
import argparse,hashlib,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import startup_preload as runner,startup_session as session,artifact_json,startup_session_parity as parity


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);input_path=Path('work/r24-motion-handover-v2/case-0.json')
    historical=[Path(f'work/r24-startup-preload-v1/1.0-{limit}.json') for limit in (120.,20.)]
    paths=[Path(__file__),Path(parity.__file__),input_path,*historical]
    sources={**session.sources(),**{str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources));source=json.loads(input_path.read_text());cases=[];began=time.perf_counter()
    try:
        for limit,old_path in zip((120.,20.),historical):
            print('Uninterrupted',limit,flush=True)
            whole=runner.run(source,current_limit=limit)
            rows=whole['trace'];total=len(rows)
            if limit==120.:
                quiet=next(i+1 for i,r in enumerate(rows) if r['quiet_since'] is not None)
                release=next(i+1 for i,r in enumerate(rows) if r['time']==whole['release_time'])
                cuts=sorted(set([2,quiet+3,release,release+3,total]))
            else:cuts=sorted(set([2,total//3,2*total//3,total]))
            prior=0;resume=None;joined=[];receipts=[]
            for cut in cuts:
                part=runner.run(source if resume is None else None,current_limit=limit,resume=resume,pause_after_steps=cut-prior)
                resume=artifact_json.dumps(part['session']);joined+=part['trace'];prior=cut
                q=part['session']['payload']['supervisor']
                receipts.append(dict(completed_steps=cut,physical_time=part['trace'][-1]['time'],phase=q['phase'],quiet_since=q['quiet_since'],release_time=q['release_time'],session_sha256=part['session']['sha256']))
                # Retain the subtle mid-dwell / release snapshots for replay.
                if limit==120. and cut in (quiet+3,release):
                    (a.output/f'{limit}-cut-{cut}.json').write_text(resume)
                print('Restart boundary',limit,cut,q['phase'],q['quiet_since'],flush=True)
            terminal_rejected=False
            try:runner.run(resume=resume,current_limit=limit)
            except ValueError:terminal_rejected=True
            old=json.loads(old_path.read_text())['result']
            checks=dict(exact_session=part['session']==whole['session'],exact_physics=part['checkpoint']==whole['checkpoint'],exact_trace=joined==rows,
                        historical_physical_parity=parity.equivalent(whole['checkpoint'],old['checkpoint']),historical_trace_parity=parity.equivalent(rows,old['trace']),energy=whole['max_energy_error']<1e-6,
                        expected_release=whole['ready_to_release']==(limit==120.),terminal_resume_rejected=terminal_rejected)
            if limit==120.:checks['mid_dwell_and_release_covered']=any(r['phase']=='preload' and r['quiet_since'] is not None for r in receipts) and any(r['phase']=='motor_hold' and r['physical_time']==whole['release_time'] for r in receipts)
            result=dict(current_limit=limit,checks=checks,restarts=receipts,release_time=whole['release_time'],max_energy_error=whole['max_energy_error'])
            cases.append(result);(a.output/f'{limit}.json').write_text(artifact_json.dumps(dict(whole=whole,assessment=result)))
        unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
        report=dict(cases=cases,sources_unchanged=unchanged,passed=unchanged and all(all(x['checks'].values()) for x in cases),elapsed_s=time.perf_counter()-began,scope='Startup-only physical restart; original lift/stop prefix remains historical, no complete lifecycle or sensor-buffer qualification.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=cases)));raise
