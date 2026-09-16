"""Fresh two-cycle supported lifecycle and repeated boundary/process restart."""
import argparse,hashlib,sys,subprocess,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import motion_lifecycle as life,artifact_json


def same(a,b):return life.contract.canonical(artifact_json.normalize(a))==life.contract.canonical(artifact_json.normalize(b))


def fresh_process(text):
    expected=life.advance(text,steps=1)
    code="import sys; from scripts import motion_lifecycle as l; r=l.advance(sys.stdin.read(),steps=1); print(r['snapshot']['sha256'])"
    child=subprocess.run([sys.executable,'-c',code],input=text,text=True,capture_output=True,check=True,timeout=90)
    return dict(passed=child.stdout.strip()==expected['snapshot']['sha256'],expected_sha256=expected['snapshot']['sha256'],fresh_sha256=child.stdout.strip(),input_phase=life.unpack(text)[0]['phase'],input_cycle=life.unpack(text)[0]['cycle'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cycles',type=int,choices=(1,2),default=2);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**life.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources));began=time.perf_counter();stages=[];all_rows=[];last_snapshot=None
    try:
        for stage in range(a.cycles*3):
            last=[-1.]
            def progress(row):
                if row['time']-last[0]>=.05:
                    last[0]=row['time'];print('baseline',stage,row['time'],row['body_height'],row['current'],flush=True)
            result=life.begin(cycles=a.cycles,steps=9000,progress=progress) if stage==0 else life.advance(life.contract.canonical(last_snapshot),steps=9000,progress=progress)
            last_snapshot=result['snapshot'];all_rows+=result['trace'];stages.append(result)
            (a.output/f'baseline-stage-{stage}.json').write_text(artifact_json.dumps(result))
        if last_snapshot['payload']['phase']!='complete':raise ValueError('Baseline did not finish all requested cycles')
        replay=None;replay_rows=[];receipts=[];process=[]
        for index,baseline in enumerate(stages):
            kind=baseline['trace'][0]['phase'];rows=baseline['trace'];total=len(rows)
            child=baseline['snapshot']['payload']['child'];child_values=life.child_state(child)[1]
            if kind=='motion':cuts=sorted(set([1000,1500,2500,3250,total]))
            elif kind=='handover':
                quiet=next(i+1 for i,r in enumerate(rows) if r.get('disconnect_decision',{}).get('reasons')==['insufficient_dwell']);release=next(i+1 for i,r in enumerate(rows) if r['time']==child_values[6]['release_time']);cuts=sorted(set([1,quiet+3,release,release+3,total]))
            else:
                quiet=next(i+1 for i,r in enumerate(rows) if r['quiet_since'] is not None);release=next(i+1 for i,r in enumerate(rows) if r['time']==child_values[6]['release_time']);cuts=sorted(set([1,quiet+3,release,release+3,total]))
            previous=0
            for cut in cuts:
                last=[-1.]
                def progress(row):
                    if row['time']-last[0]>=.05:last[0]=row['time'];print('replay',index,cut,row['time'],row['body_height'],flush=True)
                result=life.begin(cycles=a.cycles,steps=cut,progress=progress) if replay is None else life.advance(life.contract.canonical(replay),steps=cut-previous,progress=progress)
                replay=result['snapshot'];replay_rows+=result['trace'];previous=cut;pstate,_,values=life.unpack(life.contract.canonical(replay))
                receipts.append(dict(stage=index,completed_phase_steps=cut,time=values[1].time,phase=pstate['phase'],cycle=pstate['cycle'],window_count=len(pstate['window']),snapshot_sha256=replay['sha256']))
                print('boundary',index,cut,pstate['phase'],values[1].time,flush=True)
                if index<3 and ((kind=='motion' and cut in (3250,total)) or (kind=='handover' and cut==total) or (kind=='startup' and cut==total and a.cycles==2)):
                    (a.output/f'replay-stage-{index}-cut-{cut}.json').write_text(artifact_json.dumps(replay));process.append(fresh_process(life.contract.canonical(replay)))
        checks=dict(complete=replay['payload']['phase']=='complete',exact_snapshot=same(replay,last_snapshot),exact_trajectory=same(replay_rows,all_rows),fresh_processes=bool(process) and all(x['passed'] for x in process),
                    energy=last_snapshot['payload']['maximum']<1e-6,electrical=all(abs(r['current'])<=121 and 42<r['bus']<80 and -9<=r['battery_current']<=90 for r in all_rows),
                    phase_entry_count=len(last_snapshot['payload']['transitions'])==a.cycles*3-1)
        endpoints=[]
        for index in range(2,len(stages),3):
            snapshot=stages[index]['snapshot'];_,_,values=life.unpack(life.contract.canonical(snapshot));s=values[1];cycle=snapshot['payload']['cycle']
            endpoints.append(dict(cycle=cycle,time=s.time,body_height=s.physical[1],body_vertical_speed=s.physical[4],payout_speed=s.physical[7],modes=s.modes))
        checks['supported_cycle_endpoints']=all(abs(e['body_height']-.03*e['cycle'])<.002 and abs(e['body_vertical_speed'])<.005 and abs(e['payout_speed'])<.005 and e['modes']==(0,2) for e in endpoints)
        checks['fresh_nonzero_motion_origin']=a.cycles==1 or stages[3]['snapshot']['payload']['child']['payload']['policy']['origin_time']==endpoints[0]['time']
        terminal=False
        try:life.advance(life.contract.canonical(replay))
        except ValueError as exc:terminal=str(exc)=='Terminal lifecycle cannot advance'
        checks['terminal_rejected']=terminal;checks['sources_unchanged']=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
        report=dict(passed=all(checks.values()),checks=checks,endpoints=endpoints,restarts=receipts,process_checks=process,maximum_energy_error=last_snapshot['payload']['maximum'],elapsed_s=time.perf_counter()-began,scope='Fresh preattached translating four-cell supported lifecycle, not launch/full 3D/spatial convergence/endurance or hardware qualification.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_baseline_stages=len(stages),last_snapshot_sha256=None if last_snapshot is None else last_snapshot['sha256'])));raise
