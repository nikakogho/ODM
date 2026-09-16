"""Prospective same-physics spatial screen for the unpromoted flux candidate."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import impedance_flux_candidate as candidate,implicit_flux_trial as old


def run_case(n,stretch,tolerance):
    m=candidate.material_flux.Material(2.5e6,.015);length=2.;amplitude=1e-6
    speed=np.sqrt(m.ea*(1-1/stretch)/m.density);duration=.25*length/speed
    x=(np.arange(n)+.5)*length/n;profile=amplitude*np.sinc(1/n)*np.cos(np.pi*x)
    g=np.zeros((n,3));g[:,0]=stretch;g[:,1]=profile;v=np.zeros_like(g);v[:,1]=-speed*profile
    started=time.perf_counter();gg,vv,details=candidate.solve(m,length,g,v,duration,tolerance)
    exact=amplitude*np.sinc(1/n)*np.cos(np.pi*(x-speed*duration))
    # Exact small-amplitude semidiscrete mode: separates spatial from ODE error.
    theta=2*np.pi/n;h=length/n;decay=speed*(1-np.cos(theta))/h;omega=speed*np.sin(theta)/h
    discrete=amplitude*np.sinc(1/n)*np.exp(-decay*duration)*np.cos(np.pi*x-omega*duration)
    old_decay=np.sqrt(m.ea/m.density)*(1-np.cos(theta))/h
    old_mode=amplitude*np.sinc(1/n)*np.exp(-old_decay*duration)*np.cos(np.pi*x-omega*duration)
    return dict(cells=n,stretch=stretch,tolerance=tolerance,elapsed_s=time.perf_counter()-started,
                continuum_error=float(max(abs(gg[:,1]-exact))/amplitude),velocity_error=float(max(abs(vv[:,1]+speed*exact))/(amplitude*speed)),
                semidiscrete_error=float(max(abs(gg[:,1]-discrete))/amplitude),old_predicted_error=float(max(abs(old_mode-exact))/amplitude),
                **details),gg,vv


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh evidence directory required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(candidate.__file__),Path(old.__file__),Path(candidate.material_flux.__file__),Path('scripts/test_impedance_flux_candidate.py')]
    sources={str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in files};rows=[];pairs=[]
    limits=dict(fine_continuum_error=.05,semidiscrete_error=1e-4,tolerance_error=1e-4,energy_increase=1e-9)
    (a.output/'manifest.json').write_text(json.dumps(dict(sources=sources,limits=limits),indent=2))
    try:
        for stretch in (1.01,1.000628):
            for n in (32,64,128):
                row,g,v=run_case(n,stretch,1e-9);rows.append(row)
                (a.output/f'{stretch}-{n}.json').write_text(json.dumps(row,indent=2));print(row,flush=True)
                if n==128:
                    fine,gg,vv=run_case(n,stretch,1e-11);rows.append(fine)
                    speed=np.sqrt(2.5e6*(1-1/stretch)/.015)
                    pairs.append(float(max(np.max(abs(g-gg))/1e-6,np.max(abs(v-vv))/(1e-6*speed))))
                    (a.output/f'{stretch}-{n}-tight.json').write_text(json.dumps(fine,indent=2))
        with (a.output/'tests.log').open('w') as log:
            tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_impedance_flux_candidate'))
        checks=dict(fine_error=all(max(r['continuum_error'],r['velocity_error'])<limits['fine_continuum_error'] for r in rows if r['cells']==128),
                    semidiscrete=all(r['semidiscrete_error']<limits['semidiscrete_error'] for r in rows),tolerance=max(pairs)<limits['tolerance_error'],
                    refinement=all(b['continuum_error']<.6*a['continuum_error'] for stretch in (1.01,1.000628) for a,b in zip([r for r in rows if r['stretch']==stretch and r['tolerance']==1e-9],[r for r in rows if r['stretch']==stretch and r['tolerance']==1e-9][1:])),
                    improvement=all(r['continuum_error']<r['old_predicted_error']/3 for r in rows),energy=all(r['maximum_energy_increase']<limits['energy_increase'] for r in rows),
                    tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,rows=rows,tolerance_errors=pairs,tests_run=tests.testsRun,scope='Periodic fixed-material small transverse waves only; no moving outlet, slack pickup, gravity, body, guide or full lifecycle qualification.')
        (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=rows),indent=2));raise
