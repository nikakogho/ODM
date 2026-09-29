"""Test guide-centred coordinates for the SAME physical initial equilibrium."""
from pathlib import Path
from dataclasses import replace,asdict
import argparse,time,hashlib
import numpy as np
from scripts import n09_direct_initial as initial,n09_held_tangent as held,artifact_json
from experiments import variational_compiled as compiled


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh evidence required')
    args.output.mkdir();before=initial.sources();original=initial.a.d.interval;captured=[];results=[]
    def capture(m,s,**kw):captured.append((m,s,kw));return original(m,s,**kw)
    initial.a.d.interval=capture
    for cells in (32,48):
        captured.clear();began=time.perf_counter()
        try:initial.fixture(cells)
        except RuntimeError as error:print(str(error),flush=True)
        m,s,kw=captured[-1];env=kw['environment'];fixed=kw['fixed'];mm=m.mechanical
        active=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7];q=np.array(s.q);v=np.array(s.v);params=compiled.parameters(mm)
        R=initial.a.w.rotation(q[3:6])[0]
        shift=-(q[:3]+R@(np.asarray(env.guide.center)+np.asarray(mm.carriage_slope)*(q[6]-mm.carriage_reference_length)))
        for start in [0,*range(7,7+3*mm.cells,3),mm.size-8]:q[start:start+3]+=shift
        def move(point):return replace(point,position=tuple(np.array(point.position)+shift)) if point.body=='world' else point
        env=replace(env,base=replace(env.base,springs=tuple(replace(spring,a=move(spring.a),b=move(spring.b)) for spring in env.base.springs)))
        kw={**kw,'environment':env};rows=[];best=None
        for iteration in range(13):
            state=replace(s,q=tuple(q));y,rhs,_=original(m,state,**kw);n=rhs.coordinate_count
            acc=float(max(abs(rhs(y)[n:2*n])));f=env(q,v)[0];a,M=compiled.evaluate_raw(params,q,v,f);r=(M@a)[active]
            rows.append(dict(iteration=iteration,max_acceleration=acc,max_force=float(max(abs(r)))))
            if best is None or acc<best[0]:best=(acc,state)
            print(cells,rows[-1],flush=True)
            if acc<=1e-4:break
            unlocked,K,_=held.mechanical_blocks(m,env,state,fixed,guide_derivative='local')
            F=M[np.ix_(unlocked,unlocked)]@K;indices=[list(unlocked).index(i) for i in active]
            q[active]+=np.linalg.solve(F[np.ix_(indices,indices)],-r)
        row=dict(cells=cells,shift=shift,iterations=rows,best_acceleration=best[0],best_state=asdict(best[1]),passed=best[0]<=1e-4,wall_s=time.perf_counter()-began)
        results.append(row);(args.output/(str(cells)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
    initial.a.d.interval=original
    (args.output/'summary.json').write_text(artifact_json.dumps(dict(cases=results,sources=before,sources_unchanged=before==initial.sources(),scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())),encoding='utf-8')


if __name__=='__main__':main()
