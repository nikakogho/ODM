"""Actual fresh-process switch-crossing tests, separate from boundary approach."""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys,time
from scripts import n09_lifecycle_checkpoint as cp,n09_state_comparison as compare,artifact_json
from work import n09_direct_probe as probe


CASES=(('release','0.98',1.),('braking','4.98',5.),('unload','5.08',5.1),('isolation','5.58',5.6))


def sources():
    paths=[Path(__file__).resolve(),Path(compare.__file__).resolve(),Path('work/n09_direct_lifecycle_restart.py').resolve()]
    return {**cp.sources(),**{p.relative_to(cp.inner.a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh campaign required')
    args.output.mkdir(parents=True);before=sources();began=time.perf_counter();rows={}
    (args.output/'protocol.json').write_text(artifact_json.dumps(dict(cases=CASES,end_offset_s=.04,state_gate=1e-8,sources=before,scope=__doc__)),encoding='utf-8')
    for name,key,boundary in CASES:
        root=args.output/name;root.mkdir();source=args.inputs/('checkpoint-'+key+'.json');encoded=source.read_text()
        (root/'source-checkpoint.json').write_text(encoded,encoding='utf-8');ctx,tol=cp.unpack(encoded);final=[];split=[];end=boundary+.04
        def capture(context):
            final[:]=[context]
            if abs(context[3].drive.time-boundary)<=1e-10:
                split[:]=[context];(root/'split.json').write_text(cp.pack(context,tol),encoding='utf-8')
        whole=probe.run(duration=end,tolerance=tol,resume_context=ctx,on_boundary=capture)
        (root/'whole-raw.json').write_text(artifact_json.dumps(whole),encoding='utf-8')
        if not split or not all(whole.get(k) is True for k in ('completed','energy_passed','sources_unchanged')):
            rows[name]=dict(passed=False,failure='Continuous switch-crossing prerequisite failed',detail=whole.get('failure'));break
        child=subprocess.run([sys.executable,'-m','work.n09_direct_lifecycle_restart','--worker',str(root/'split.json'),'--end',str(end),'--output',str(root/'suffix')],capture_output=True,text=True,timeout=360.)
        (root/'worker.log').write_text(child.stdout+child.stderr,encoding='utf-8')
        if child.returncode:rows[name]=dict(passed=False,failure='Fresh child failed');break
        suffix=json.loads((root/'suffix'/'raw.json').read_text());restored,_=cp.unpack((root/'suffix'/'final.json').read_text())
        r=compare.compare(whole['final_state'],suffix['final_state'])
        r['control_equal']=artifact_json.normalize(final[-1][8:])==artifact_json.normalize(restored[8:])
        r['trajectory_complete']=all(suffix.get(k) is True for k in ('completed','energy_passed','sources_unchanged'))
        r['boundary_s']=split[0][3].drive.time;r['accepted_end_s']=suffix['accepted_end_s']
        r['passed']=r['passed'] and r['control_equal'] and r['trajectory_complete'];rows[name]=r
        (args.output/'partial-comparisons.json').write_text(artifact_json.dumps(rows),encoding='utf-8');print(dict(case=name,result=r),flush=True)
    summary=dict(passed=len(rows)==len(CASES) and all(r['passed'] for r in rows.values()) and before==sources(),comparisons=rows,
        sources=before,sources_unchanged=before==sources(),wall_s=time.perf_counter()-began,scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8');print({k:v for k,v in summary.items() if k not in ('sources','comparisons')},flush=True)


if __name__=='__main__':main()
