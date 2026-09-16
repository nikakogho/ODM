"""First full-stiffness anchored rotating hold/drive interface campaign."""
import argparse,hashlib,time,unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ideal_supported_inventory as f,run_inventory_kernel as compiled,artifact_json,ale_port_checkpoint as cp


def case(n,mode,method,maximum_step,advance):
    m,y,duty,info=f.initial(n);requested=duty-(.01 if mode=='powered' else 0.)
    end,row=advance(m,y,.001,clutch=True,caps=(1000.,0.),duty=requested,maximum_step=maximum_step,method=method,tolerance=1e-9)
    size=24+6*n;_,report=f.current.evaluate(m,end,requested,(1000.,0.))
    return dict(cells=n,mode=mode,method=method,maximum_step=maximum_step,final=end.tolist(),initial=info,energy_error=row['energy_error'],numerical_defect=row['numerical_defect'],ledger_correction=row['ledger_quadrature_correction'],wall_s=row['elapsed_s'],calls=row['calls'],height=float(end[1]),vertical_speed=float(end[10]),current=float(end[size]),rotation=end[3:6].tolist(),closure_error=float(max(abs(report['closure']))),anchor_reaction=report['anchor_reaction'].tolist())


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(f.__file__),Path(compiled.__file__),Path(compiled.k.__file__),Path(compiled.interval.__file__),Path('scripts/test_ideal_anchor.py'),Path('scripts/test_ideal_supported_inventory.py')]
    sources={**cp.sources(),**{str(x.resolve()):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),limits=dict(energy=1e-6,closure=1e-9,spatial_endpoint=1e-4,temporal=1e-5,current=100.),scope='1 ms, EA2.5MN rho0.015, 160kg dry load, ideal fixed anchor, rotating carrier and actual current; first interface movement only')))
    rows=[]
    try:
        fast,advance=compiled.adapters();m,y,duty,_=f.initial(8);began=time.perf_counter();fast.evaluate(m,y,duty,(1000.,0.));compile_s=time.perf_counter()-began
        for mode in ('hold','powered'):
            for n,method,step in [(8,'Radau',2e-5),(16,'Radau',2e-5),(16,'RK45',1e-6)]:
                row=case(n,mode,method,step,advance);rows.append(row);(a.output/f'{mode}-{n}-{method}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('final','initial')},flush=True)
        spatial=max(float(max(abs(np.array(rows[i]['final'][:24])-rows[i+1]['final'][:24]))) for i in (0,3))
        temporal=max(float(max(abs(np.array(rows[i+1]['final'])-rows[i+2]['final']))) for i in (0,3))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_ideal_anchor','scripts.test_ideal_supported_inventory','scripts.test_carrier_cable_join','scripts.test_carrier_locked_interval','scripts.test_ale_port_checkpoint']))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<1e-6,closure=max(r['closure_error'] for r in rows)<1e-9,spatial=spatial<1e-4,temporal=temporal<1e-5,current=max(abs(r['current']) for r in rows)<100.,powered_rise=rows[4]['height']>rows[1]['height']+1e-10,rotates=abs(rows[4]['rotation'][2])>1e-10,anchor=all(r['anchor_reaction'][1]>1500. for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(x).read_bytes()).hexdigest()==v for x,v in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial_endpoint=spatial,temporal=temporal,compile_warmup_s=compile_s,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(artifact_json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
