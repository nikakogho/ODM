"""Warm exact-solve timings, separated from assembly/JIT and full lifecycle."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import arrow_mass_solve as a
from experiments import variational_winding as w

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
if args.output.exists():p.error('Refusing overwrite')
rows=[]
for cells in (2,8,32,64):
    m=w.Model(cells=cells,dry_mass=40.,person_mass=120.);q,v=w.initial(m);q[3:6]=(.1,.2,.3);matrix=w.mass(m,q);rhs=np.random.default_rng(cells).normal(size=(m.size,3));a.kernel(matrix,rhs,cells);expected=np.linalg.solve(matrix,rhs)
    functions=dict(dense=lambda:np.linalg.solve(matrix,rhs),arrow_kernel=lambda:a.kernel(matrix,rhs,cells),arrow_checked=lambda:a.solve(matrix,rhs,cells));timings={name:[] for name in functions}
    for _ in range(30):
        for name,function in functions.items():
            start=time.perf_counter_ns()
            for repeat in range(10):result=function()
            timings[name].append((time.perf_counter_ns()-start)/10/1e3)
            np.testing.assert_allclose(result,expected,rtol=1e-9,atol=1e-8)
    rows.append(dict(cells=cells,size=m.size,microseconds={name:float(np.median(values)) for name,values in timings.items()}))
sources={str(Path(path).resolve().relative_to(Path.cwd())):hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in (__file__,a.__file__,w.__file__)}
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(dict(rows=rows,sources=sources,scope='Warm mass solve only; excludes mass assembly, mechanical derivatives, mode/event logic, JIT and integration'),indent=2));print(rows)
