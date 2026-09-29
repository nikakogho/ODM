"""Source-frozen lifecycle continuation witnesses using the same owned RHS.

This development campaign tests one-step fresh-process continuations at actual
accepted boundaries near phase changes. Full numerical accuracy and complete
long-duration restart accumulation are separate gates.
"""
from pathlib import Path
from dataclasses import asdict
import argparse,json,subprocess,sys,time,hashlib
from scripts import n09_lifecycle_checkpoint as cp,n09_state_comparison as compare,artifact_json
from work import n09_direct_probe as probe


def sources():
    paths=[Path(__file__).resolve(),Path(compare.__file__).resolve(),Path('scripts/test_n09_lifecycle_checkpoint.py').resolve(),Path('scripts/test_n09_lifecycle_continuation.py').resolve()]
    return {**cp.sources(),**{p.relative_to(cp.inner.a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def main():
    p=argparse.ArgumentParser();p.add_argument('--worker',type=Path);p.add_argument('--end',type=float);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    args.output.mkdir(parents=True)
    if args.worker:
        ctx,tol=cp.unpack(args.worker.read_text());last=[]
        result=probe.run(duration=args.end,tolerance=tol,resume_context=ctx,on_boundary=lambda c:last.append(c))
        (args.output/'raw.json').write_text(artifact_json.dumps(result),encoding='utf-8')
        if last:(args.output/'final.json').write_text(cp.pack(last[-1],tol),encoding='utf-8')
        return
    before=sources()
    targets=(.60,.98,2.,4.98,5.08,5.58,6.)
    protocol=dict(target_times_s=targets,complete_horizon_s=6.2,per_worker_budget_s=360.,continuous_budget_s=1500.,state_gate=1e-8,
        scope=__doc__,sources=before)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    saved={};previous=None;awaiting=None;references={};began=time.perf_counter()
    def boundary(ctx):
        nonlocal previous,awaiting
        now=ctx[3].drive.time
        if awaiting is not None and previous is not None and now>previous:
            references[awaiting]=dict(end_s=now,state=asdict(ctx[3]),controller=ctx[8],events=ctx[9]);awaiting=None
        for t in targets:
            name=str(t)
            if name not in saved and now>=t-1e-11:
                path=args.output/('checkpoint-'+name+'.json');path.write_text(cp.pack(ctx,1e-6),encoding='utf-8')
                saved[name]=path;awaiting=name;break
        previous=now
    whole=probe.run(on_boundary=boundary)
    (args.output/'whole-raw.json').write_text(artifact_json.dumps(whole),encoding='utf-8')
    (args.output/'references.json').write_text(artifact_json.dumps(references),encoding='utf-8')
    if not all(whole.get(k) is True for k in ('completed','energy_passed','sources_unchanged')):raise RuntimeError('Complete continuous prerequisite failed')
    rows={}
    for name,path in saved.items():
        ref=references[name];out=args.output/('restart-'+name)
        child=subprocess.run([sys.executable,'-m','work.n09_direct_lifecycle_restart','--worker',str(path),'--end',str(ref['end_s']),'--output',str(out)],capture_output=True,text=True,timeout=360.)
        (args.output/('worker-'+name+'.log')).write_text(child.stdout+child.stderr,encoding='utf-8')
        if child.returncode:rows[name]=dict(passed=False,failure='Worker failed');continue
        r=json.loads((out/'raw.json').read_text());ctx,_=cp.unpack((out/'final.json').read_text())
        assessment=compare.compare(ref['state'],r['final_state']);assessment['trajectory_complete']=all(r.get(k) is True for k in ('completed','energy_passed','sources_unchanged'))
        assessment['control_and_events_equal']=artifact_json.normalize(ref['controller'])==artifact_json.normalize(ctx[8]) and ref['events']==artifact_json.normalize(ctx[9])
        assessment['passed']=assessment['passed'] and assessment['trajectory_complete'] and assessment['control_and_events_equal'];rows[name]=assessment
        (args.output/'partial-comparisons.json').write_text(artifact_json.dumps(rows),encoding='utf-8')
        print(dict(restart=name,assessment=assessment),flush=True)
    after=sources()
    summary=dict(passed=len(rows)==len(targets) and all(r['passed'] for r in rows.values()) and before==after,comparisons=rows,
        sources=before,sources_unchanged=before==after,wall_s=time.perf_counter()-began,scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8')
    print({k:v for k,v in summary.items() if k not in ('sources','comparisons')},flush=True)


if __name__=='__main__':main()
