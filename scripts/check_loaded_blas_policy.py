"""Fresh-process full-equation parity for a process-local BLAS thread policy."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def worker():
    from scripts import run_rotating_loaded_window as w
    fast,advance=w.compiled.adapters();rows=[]
    for n in (16,32):
        start=time.perf_counter();m,y,duty,_=w.fixture.initial(n);fast.evaluate(m,y,duty)
        initialization=time.perf_counter()-start
        end,report=advance(m,y,.001,clutch=True,caps=(150.,0.),duty=duty-.01,
                           maximum_step=.001,method='Radau',tolerance=1e-9)
        rows.append(dict(cells=n,final=end.tolist(),report=report,initialization_s=initialization))
    print(w.artifact_json.dumps(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');p.add_argument('--output',type=Path);a=p.parse_args()
    if a.worker:worker();raise SystemExit
    if a.output is None or a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    from scripts import run_rotating_loaded_window as w
    files=[Path(__file__),Path(w.__file__),Path(w.fixture.__file__),Path(w.compiled.__file__),Path(w.compiled.k.__file__),Path(w.compiled.interval.__file__)]
    sources={**w.checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (a.output/'manifest.json').write_text(w.artifact_json.dumps(dict(sources=sources,runtime=w.checkpoint.runtime(),scope='1ms full-stiffness powered rotating 16/32 cells; requested process-local BLAS policy, no force or tolerance changes.')))
    outputs=[]
    try:
        for label in ('one_thread','inherited'):
            env=os.environ.copy()
            if label=='one_thread':env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
            result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker'],env=env,capture_output=True,text=True,timeout=240)
            if result.returncode:
                (a.output/f'{label}-failure.txt').write_text(result.stdout+result.stderr);raise RuntimeError(f'{label} worker failed')
            rows=json.loads(result.stdout);outputs.append(rows)
            (a.output/f'{label}.json').write_text(w.artifact_json.dumps(dict(environment={k:env.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},rows=rows)))
            print(dict(policy=label,rows=[dict(cells=r['cells'],report=r['report'],initialization_s=r['initialization_s']) for r in rows]),flush=True)
        comparisons=[dict(cells=a['cells'],difference=max(abs(x-y) for x,y in zip(a['final'],b['final'])),speedup=b['report']['elapsed_s']/a['report']['elapsed_s']) for a,b in zip(*outputs)]
        checks=dict(parity=max(r['difference'] for r in comparisons)<1e-7,energy=max(abs(r['report']['energy_error']) for rows in outputs for r in rows)<1e-6,
                    sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,comparisons=comparisons)
        (a.output/'summary.json').write_text(w.artifact_json.dumps(report));print(report,flush=True)
        raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(w.artifact_json.dumps(dict(error=repr(exc),completed_policies=len(outputs))));raise
