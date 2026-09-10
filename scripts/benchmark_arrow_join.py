"""Compare full compiled acceleration against the same formulas with dense solve."""
import argparse,hashlib,inspect,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_compiled as c,variational_winding as w
from scripts import arrow_mass_solve,sparse_winding_mass

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
if args.output.exists():p.error('Refusing overwrite')
source=inspect.getsource(c.evaluate_raw.py_func);old='acceleration=arrow_solve(matrix,rhs.reshape((model.size,1)),model.cells)[:,0] if model.cells>=8 else np.linalg.solve(matrix,rhs)'
if source.count(old)!=1:raise RuntimeError('Dense-oracle construction no longer matches source')
# Same assembled equations/derivatives, independently dense final linear solve.
namespace=dict(vars(c));dense_source=source.replace(old,'acceleration=np.linalg.solve(matrix,rhs)').replace('sparse_mass(model,','reference.mass(model,');exec(compile(dense_source,'<dense-acceleration-oracle>','exec'),namespace);dense=namespace['evaluate_raw']
rows=[];cold={};manifest={str(Path(path).resolve().relative_to(Path.cwd())):hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in (__file__,c.__file__,w.__file__,arrow_mass_solve.__file__,sparse_winding_mass.__file__)}
for cells in (8,16,32,64):
    m=w.Model(cells=cells,dry_mass=40.,person_mass=120.);q,v=w.initial(m,stretch=1.001);q[3:6]=(.1,-.1,.2);v[:]=np.random.default_rng(cells).normal(0,.01,m.size);force=np.zeros(m.size);force[-2]=.1;params=c.parameters(m);timings={}
    for name,function in (('dense',dense),('structured',c.evaluate_raw)):
        start=time.perf_counter();result=function(params,q,v,force)
        if cells==8:cold[name]=time.perf_counter()-start
        samples=[]
        for _ in range(15):
            start=time.perf_counter_ns();result=function(params,q,v,force);samples.append((time.perf_counter_ns()-start)/1e3)
        timings[name]=float(np.median(samples))
    expected=dense(params,q,v,force)[0];actual=c.evaluate_raw(params,q,v,force)[0];np.testing.assert_allclose(actual,expected,rtol=1e-9,atol=1e-7)
    rows.append(dict(cells=cells,microseconds=timings,max_acceleration_difference=float(np.max(abs(actual-expected)))))
args.output.parent.mkdir(parents=True,exist_ok=True);report=dict(rows=rows,cold_first_call_seconds=cold,sources=manifest,scope='Full mechanical acceleration only, not electrical/static/event/adaptive lifecycle');args.output.write_text(json.dumps(report,indent=2));print(report)
