"""Same-state spring-port timing, excluding compilation and the full solver."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scripts import n09_supported_stress as stress,n09_spring_kernel as fast


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    _,m,env,s,_,_,_=stress.fixture('stop',16);q=np.array(s.drive.q);v=np.array(s.drive.v)
    def original():
        f=np.zeros(m.mechanical.size);h=0.;u=0.
        for spring in env.springs:
            ff,hh,uu=spring.evaluate(m.mechanical,q,v);f+=ff;h+=hh;u+=uu
        return f,h,u
    def compiled():return fast.evaluate(m.mechanical,q,v,env.springs)
    a=original();b=compiled();error=max(float(np.max(abs(a[0]-b[0]))),abs(a[1]-b[1]),abs(a[2]-b[2]))
    samples={'reference':[],'compiled':[]}
    for batch in range(20):
        methods=[('reference',original),('compiled',compiled)]
        if batch%2:methods.reverse()
        for name,fn in methods:
            start=time.perf_counter()
            for _ in range(25):fn()
            samples[name].append((time.perf_counter()-start)/25)
    timing={name:dict(median_s=float(np.median(values)),minimum_s=min(values),maximum_s=max(values),batches=20,calls_per_batch=25) for name,values in samples.items()}
    result=dict(parity_pass=error<1e-9,maximum_force_heat_potential_error=error,timing=timing,
        median_speedup=timing['reference']['median_s']/timing['compiled']['median_s'],
        source_sha256={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in (Path(__file__),Path(fast.__file__))},
        scope='Three point-spring ports only, same state, no compilation or full-mission speedup claim')
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(result,indent=2));print(result)
