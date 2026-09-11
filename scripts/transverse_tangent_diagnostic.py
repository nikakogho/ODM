"""Frozen mechanical transverse tangent screen, not time-varying stability proof."""
import argparse,json,sys,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import rigid_lifecycle_inputs as inputs
from experiments import variational_compiled as compiled


def tangent(acceleration,q,v,indices,epsilon):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);index=np.asarray(indices,dtype=int)
    if q.shape!=v.shape or index.ndim!=1 or len(set(index))!=len(index) or np.min(index)<0 or np.max(index)>=len(q) or not np.isfinite(epsilon) or epsilon<=0:raise ValueError('Resolved tangent inputs')
    n=len(index);k=np.empty((n,n));d=np.empty((n,n))
    for j,i in enumerate(index):
        delta=np.zeros(len(q));delta[i]=epsilon
        k[:,j]=(acceleration(q+delta,v)[index]-acceleration(q-delta,v)[index])/(2*epsilon)
        d[:,j]=(acceleration(q,v+delta)[index]-acceleration(q,v-delta)[index])/(2*epsilon)
    return np.block([[np.zeros((n,n)),np.eye(n)],[k,d]])


def run(paths):
    results=[];hashes={}
    for path in paths:
        report_path=path/('summary.json' if (path/'summary.json').exists() else 'failure.json')
        report=json.loads(report_path.read_text())
        for file in (report_path,path/'frames.json'):hashes[str(file)]=hashlib.sha256(file.read_bytes()).hexdigest()
        frames=json.loads((path/'frames.json').read_text());mm=inputs.contract.restore(inputs.w.Model(),report['model']['mechanical']);raw=report['environment'];e=inputs.e
        env=e.Environment(mm,tuple(inputs.contract.restore(e.Spring(e.Point('upper'),e.Point('hook'),0.,0.),s) for s in raw['springs']),inputs.contract.restore(e.dissipation.Parameters(),raw['dissipation']),inputs.contract.restore(e.bending.Parameters(),raw['bending']),inputs.contract.restore(e.self_contact.Parameters(),raw['self_contact']))
        params=compiled.parameters(mm);index=[7+3*i+j for i in range(mm.cells) for j in (1,2)]
        def acc(q,v):return compiled.evaluate_raw(params,q,v,env.evaluate(q,v)[0])[0]
        for target in (.05,.075,.1):
            frame=min(frames,key=lambda f:abs(f['time']-target));q=np.asarray(frame['q']);v=np.asarray(frame['v']);operators=[tangent(acc,q,v,index,eps) for eps in (1e-6,5e-7)]
            values=[np.linalg.eigvals(a) for a in operators]
            results.append(dict(cells=mm.cells,target_time=target,saved_time=frame['time'],maximum_real_eigenvalue_per_s=[float(max(x.real)) for x in values],operator_difference=float(np.max(abs(operators[0]-operators[1]))),operator_scale=float(np.max(abs(operators[1])))))
    hashes[str(Path(__file__))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return dict(scope=__doc__+' Y/Z cable sub-block, mechanical/environment forces only; rotor electrical forces omitted, no retuned physics, no continuum claim.',rows=results,inputs=hashes)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=run(a.paths);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
