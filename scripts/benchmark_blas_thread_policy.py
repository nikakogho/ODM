"""Bounded process-local BLAS policy experiment; no global environment changes."""
import argparse,json,os,subprocess,sys,time,hashlib
from pathlib import Path


def worker():
    import numpy as np
    from scipy.linalg import lu_factor,lu_solve
    rng=np.random.default_rng(12130);rows=[]
    for n in (9,128,256):
        a=rng.normal(size=(n,n));a=a@a.T+np.eye(n)*n;b=rng.normal(size=n)
        for method in ('numpy_solve','scipy_lu'):
            solve=(lambda:np.linalg.solve(a,b)) if method=='numpy_solve' else (lambda:lu_solve(lu_factor(a),b))
            solve();start=time.perf_counter()
            for _ in range(12):x=solve()
            rows.append(dict(size=n,method=method,elapsed_s=time.perf_counter()-start,solution=x.tolist(),residual=float(max(abs(a@x-b)))))
    print(json.dumps(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');p.add_argument('--output',type=Path);args=p.parse_args()
    if args.worker:worker();raise SystemExit
    if args.output is None or args.output.exists():p.error('Fresh output required')
    args.output.mkdir(parents=True);runs=[]
    for label in ('inherited','one_thread'):
        env=os.environ.copy()
        if label=='one_thread':env['OPENBLAS_NUM_THREADS']='1';env['OMP_NUM_THREADS']='1'
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker'],env=env,capture_output=True,text=True,timeout=60,check=True)
        rows=json.loads(result.stdout);runs.append(rows)
        (args.output/f'{label}.json').write_text(json.dumps(dict(environment={k:env.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},rows=rows),indent=2))
    comparisons=[]
    for a,b in zip(*runs):
        comparisons.append(dict(size=a['size'],method=a['method'],maximum_difference=max(abs(x-y) for x,y in zip(a['solution'],b['solution'])),speedup=a['elapsed_s']/b['elapsed_s'],inherited_s=a['elapsed_s'],one_thread_s=b['elapsed_s']))
    report=dict(passed=all(r['maximum_difference']<1e-12 for r in comparisons) and all(row['residual']<1e-12 for run in runs for row in run),comparisons=comparisons,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Linear algebra microbenchmark under concurrent machine load. Environment request only; actual thread count not measured. Not full solver parity or a production policy change.')
    (args.output/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
