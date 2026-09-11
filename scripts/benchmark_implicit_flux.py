"""Matched semidiscrete stiff-wave check; spatial diffusion is not a solver error."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import implicit_flux_trial as solver,spatial_material_flux as f


def run():
    paths=[Path(__file__),Path(solver.__file__),Path(f.__file__)]
    manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};rows=[]
    for n in (32,128,512):
        m=f.Material(2.5e6,.015);length=2.;amplitude=1e-6;stretch=1.01
        speed=np.sqrt(m.ea*(stretch-1)/(stretch*m.density));duration=.25*length/speed
        x=(np.arange(n)+.5)*length/n;profile=amplitude*np.sinc(1/n)*np.cos(np.pi*x)
        g=np.zeros((n,3));g[:,0]=stretch;g[:,1]=profile;v=np.zeros_like(g);v[:,1]=-speed*profile
        outputs=[]
        for tolerance in (1e-8,1e-10):
            start=time.perf_counter();gg,vv,report=solver.solve(m,length,g,v,duration,tolerance)
            outputs.append((gg,vv));rows.append(dict(cells=n,tolerance=tolerance,elapsed_s=time.perf_counter()-start,**report))
        errors=dict(gradient=float(np.max(abs(outputs[0][0]-outputs[1][0])))/amplitude,velocity=float(np.max(abs(outputs[0][1]-outputs[1][1])))/(amplitude*speed))
        exact=amplitude*np.sinc(1/n)*np.cos(np.pi*(x-speed*duration))
        rows[-1]['tolerance_error']=errors;rows[-1]['continuum_gradient_error']=float(np.max(abs(outputs[1][0][:,1]-exact)))/amplitude
    refined=[r for r in rows if 'tolerance_error' in r]
    checks=dict(tolerance=max(max(r['tolerance_error'].values()) for r in refined)<1e-4,momentum=max(r['momentum_residual'] for r in rows)<1e-12,energy=max(r['maximum_saved_energy_increase'] for r in rows)<1e-9,refinement=all(b['continuum_gradient_error']<a['continuum_gradient_error'] for a,b in zip(refined,refined[1:])),sources=manifest=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    checks={k:bool(v) for k,v in checks.items()}
    return dict(passed=all(checks.values()),checks=checks,rows=rows,source_manifest=manifest,scope='Sparse implicit periodic transverse quarter-wave candidate only; spatial diffusion persists. No moving outlet/body or full-duty runtime claim.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    result=run();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
