"""Paired audit operation benchmark, not end-to-end mission speedup."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from experiments import variational_winding as w,variational_compiled as compiled
from scripts import artifact_json


def run():
    rows=[]
    for n in (16,32,52):
        m=w.Model(cells=n);q,v=w.initial(m,8.,1.001);v[:]=np.random.default_rng(n).normal(0,.1,m.size)
        p=compiled.parameters(m);fast=lambda:compiled.mechanical_energy(p,q,v);dense=lambda:.5*v@w.mass(m,q)@v+w.potential(m,q)
        warm=time.perf_counter();actual=fast();warm=time.perf_counter()-warm;expected=dense()
        samples=[[],[]]
        for i in range(40):
            for index in ((0,1) if i%2 else (1,0)):
                began=time.perf_counter();value=(dense,fast)[index]();samples[index].append(time.perf_counter()-began)
                if abs(value-expected)>1e-9:raise ValueError('Energy benchmark parity failure')
        med=[float(np.median(x)) for x in samples]
        rows.append(dict(cells=n,compiled_setup_s=warm,absolute_error_J=abs(actual-expected),dense_median_s=med[0],scalar_median_s=med[1],operation_ratio=med[0]/med[1]))
    return dict(cases=rows,scope='Alternating paired mechanical-energy operation timings on busy host; not mission throughput',
        sources={str(Path(x).resolve()):hashlib.sha256(Path(x).read_bytes()).hexdigest() for x in (__file__,w.__file__,compiled.__file__)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    result=run();args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['cases'])
