"""Matched acceleration workload, cold compilation and warm timings separate."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_winding as w,variational_compiled as compiled


def reference(m,q,v,f):
    matrix=w.mass(m,q);dm,du=w.derivatives(m,q)
    mdot=np.einsum('ijk,k->ij',dm,v);gradient=.5*np.einsum('i,ijk,j->k',v,dm,v)
    return np.linalg.solve(matrix,f-du+gradient-mdot@v),matrix


def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('experiments').glob('*.py')}


def timing(fn,count=5):
    result=[]
    for _ in range(3):
        start=time.perf_counter()
        for _ in range(count):fn()
        result.append((time.perf_counter()-start)/count)
    return float(np.median(result))


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    a.output.mkdir(parents=True);before=sources();rows=[]
    for cells in (2,8,32):
        m=w.Model(cells=cells,lower_mass=80.,dry_mass=80.,outlet=(0.,.2,.1));q,v=w.initial(m,stretch=1.001)
        v[:]=np.random.default_rng(839).normal(0,.02,m.size);f=np.zeros(m.size);f[-2]=.1;parameters=compiled.parameters(m)
        start=time.perf_counter();actual=compiled.evaluate_raw(parameters,q,v,f);cold=time.perf_counter()-start
        expected=reference(m,q,v,f)
        equivalent=np.allclose(actual[0],expected[0],rtol=2e-9,atol=2e-8) and np.allclose(actual[1],expected[1],rtol=2e-13,atol=2e-12)
        slow=timing(lambda:reference(m,q,v,f));fast=timing(lambda:compiled.evaluate_raw(parameters,q,v,f))
        rows.append(dict(cells=cells,coordinates=m.size,first_call_seconds=cold,reference_seconds=slow,compiled_seconds=fast,speedup=slow/fast,equivalent=equivalent))
    report=dict(source_manifest=before,sources_unchanged=before==sources(),cases=rows,
                scope='Matched acceleration/matrix workload; not full simulation runtime')
    report['passed']=report['sources_unchanged'] and all(r['equivalent'] for r in rows)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='source_manifest'})
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
