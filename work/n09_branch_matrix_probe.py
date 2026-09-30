"""Compare assembled guide derivatives at an actual saved slack state.

Independent whole-guide finite differences, not a trajectory qualification.
"""
from dataclasses import replace
from pathlib import Path
import argparse,json,time,hashlib
import numpy as np
from scripts import n09_direct_checkpoint as cp,n09_branch_guide_tangent as branch,n09_rolling_tangent as old,n09_brake_only_tangent as brake,artifact_json


def load(path):
    run=json.loads(path.read_text());m,e,template,_=cp.a.build(run['input'])
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=cp.a.restart.restore(cp.legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),run['environment'])
    s=cp.a.restart.restore(cp.legacy.native_template(replace(template,modes=(2,0))),run['final_state'])
    mm=m.mechanical;fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    return run,m,e,s,fixed


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh diagnostic required')
    args.output.mkdir();started=time.perf_counter();run,m,e,s,fixed=load(args.input);fake=brake.surrogate(s.drive);mm=m.mechanical
    q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);K,C=branch.evaluate(m,e,fake,fixed);oldK,oldC=old.evaluate(m,e,fake,fixed)
    active=brake.Prepared(m,e,s.drive,fixed).active;ix=np.ix_(active,active)
    def force(q,v):
        return branch.rolling.evaluate(mm,q,v,e.guide,e.order)[0]
    rows=[]
    for step in (1e-8,1e-9,1e-10):
        numericalK=np.zeros_like(K);numericalC=np.zeros_like(C)
        for j in active:
            d=np.zeros(mm.size);d[j]=step
            numericalK[:,j]=(force(q+d,v)-force(q-d,v))/(2*step)
            numericalC[:,j]=(force(q,v+d)-force(q,v-d))/(2*step)
        norm=max(1.,np.linalg.norm(numericalK[ix]));cnorm=max(1.,np.linalg.norm(numericalC[ix]))
        rows.append(dict(step=step,branch_K_relative=float(np.linalg.norm((K-numericalK)[ix])/norm),old_K_relative=float(np.linalg.norm((oldK-numericalK)[ix])/norm),
                         branch_C_relative=float(np.linalg.norm((C-numericalC)[ix])/cnorm),old_C_relative=float(np.linalg.norm((oldC-numericalC)[ix])/cnorm)))
    result=dict(scope=__doc__,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),rows=rows,time_s=s.drive.time,wall_s=time.perf_counter()-started,
                helpers={str(Path(x.__file__).name):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest() for x in (branch,old,brake)},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
