"""Same matrices, constraints and loads: exact projection runtime comparison."""
import argparse,time
from pathlib import Path
import numpy as np
from scripts import n09_constraint_solve as fast,n09_transport as transport,artifact_json


def case(n,repeats=30):
    _,model,env,state,fixed,_=transport.fixture('curved_payout',n);m=model.mechanical;q=np.array(state.drive.q)
    matrix=transport.a.w.mass(m,q);G=np.eye(m.size)[list(fixed)];active=[i for i in range(m.size) if i not in fixed];P=np.eye(m.size)[:,active]
    free=np.random.default_rng(20260929).normal(size=m.size);bias=np.zeros(m.size)
    def dense():return np.linalg.solve(P.T@matrix@P,P.T@matrix@(free-bias))
    def sparse():return fast.project(matrix,free,G,bias,n)[0][active]
    a,b=dense(),sparse();error=float(max(abs(a-b)))
    measurements={}
    for name,fn in (('dense',dense),('constraint_space',sparse)):
        samples=[]
        for _ in range(repeats):
            start=time.perf_counter();fn();samples.append(time.perf_counter()-start)
        measurements[name]=dict(median_s=float(np.median(samples)),minimum_s=min(samples),repeats=repeats)
    return dict(cells=n,maximum_acceleration_difference=error,parity_pass=error<1e-9,timing=measurements,
        median_speedup=measurements['dense']['median_s']/measurements['constraint_space']['median_s'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh output required')
    rows=[case(n) for n in (8,16,32,64)];result=dict(cases=rows,scope='Only fixed-global-coordinate mass projection; excludes RHS, compilation, nonlinear integration and postprocessing')
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result)
