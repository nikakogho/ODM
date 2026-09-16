"""Independent every-column audit of the structural mask away from vertical hold."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import sparse_interval_backend as sparse,supported_scenario_inputs as inputs,compiled_continuation as cp

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    args.output.mkdir(parents=True);files=[Path(__file__),Path(sparse.__file__),Path(inputs.__file__)]
    sources={**cp.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (args.output/'manifest.json').write_text(json.dumps(sources,indent=2));rng=np.random.default_rng(83271);rows=[];began=time.perf_counter()
    try:
        for n in (4,16):
            for kind in ('slack','mixed','taut'):
                data=inputs.example();data['mechanical']['cells']=n;m,s,_=inputs.initial(data);initial=np.array(s.physical);size=14+6*n
                direction=rng.normal(size=(n,3));direction/=np.linalg.norm(direction,axis=1)[:,None]
                stretches=rng.uniform(.7,.99,n) if kind=='slack' else rng.uniform(1.0001,1.02,n) if kind=='taut' else rng.uniform(.95,1.05,n)
                initial[14:14+3*n]=(direction*stretches[:,None]).ravel();initial[14+3*n:size]=rng.normal(size=3*n)*.1;initial[3:6]=rng.normal(size=3)*.05;initial[7]=.03;initial[size:size+4]=[10.,1.,.2,.001]
                for caps in ((0.,0.),(1000.,0.),(0.,150.),(1000.,150.)):
                    modes=sparse.h.drive.evaluate(m,initial,caps=caps)[1]['modes'];active=np.arange(size+6);zero=np.zeros(len(active))
                    def rhs(delta):return sparse.h.drive.evaluate(m,initial+np.r_[delta,np.zeros(11)],caps=caps,selected=modes,event_probe=True)[0][active]
                    colored=sparse.colored_jacobian(rhs,zero,initial,active,n).toarray();dense=np.zeros_like(colored)
                    for j in active:
                        step=1e-6*max(1.,abs(initial[j]));delta=zero.copy();delta[j]=step;dense[:,j]=(rhs(delta)-rhs(-delta))/(2*step)
                    error=float(np.max(abs(colored-dense)));passed=bool(np.allclose(colored,dense,rtol=1e-10,atol=1e-7));rows.append(dict(cells=n,kind=kind,capacities=caps,modes=modes,maximum_error=error,passed=passed))
                    if not passed:raise RuntimeError(f'Coloring mismatch: {rows[-1]}')
        report=dict(passed=all(r['passed'] for r in rows) and all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()),rows=rows,elapsed_s=time.perf_counter()-began,scope='24 seeded nonvertical slack/mixed/taut fixed-mode Jacobians; algebraic comparison only, not physical scenario validity or dynamic slack qualification')
        (args.output/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    except Exception as exc:
        (args.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=rows),indent=2));raise
