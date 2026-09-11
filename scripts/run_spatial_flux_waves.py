"""Independent stiff axial/transverse periodic wave refinement for flux candidate."""
import argparse,json,time,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import spatial_material_flux as f


def case(n,kind):
    m=f.Material(2.5e6,.015);length=2.;stretch=1.01;amplitude=1e-6;x=(np.arange(n)+.5)*length/n;k=2*np.pi/length
    speed=np.sqrt(m.ea/m.density) if kind=='axial' else np.sqrt(m.ea*(stretch-1)/(stretch*m.density));duration=.25*length/speed
    component=0 if kind=='axial' else 1;profile=amplitude*np.sinc(1/n)*np.cos(k*x)
    g=np.zeros((n,3));g[:,0]=stretch;g[:,component]+=profile;v=np.zeros_like(g);v[:,component]=-speed*profile
    initial=f.batch_inventory(m,0.,length,g,v);began=time.perf_counter();time_now=0.;steps=0;defect=0.;minimum_defect=0.
    while time_now<duration*(1-1e-14):
        dt=min(.4*length/n/np.sqrt(m.ea/m.density),duration-time_now)
        g,v,row=f.step(m,0.,length,g,v,dt,0.,length,periodic=True,backend='vectorized')
        time_now+=dt;steps+=1;defect+=row['numerical_energy_defect'];minimum_defect=min(minimum_defect,row['numerical_energy_defect'])
    exact=amplitude*np.sinc(1/n)*np.cos(k*(x-speed*duration));predicted=g[:,component]-(stretch if component==0 else 0.)
    final=f.batch_inventory(m,0.,length,g,v)
    return dict(cells=n,kind=kind,duration_s=duration,steps=steps,elapsed_s=time.perf_counter()-began,relative_gradient_error=float(max(abs(predicted-exact))/amplitude),relative_velocity_error=float(max(abs(v[:,component]+speed*exact))/(speed*amplitude)),momentum_residual=float(max(abs(final['momentum']-initial['momentum']))),numerical_energy_defect=defect,minimum_step_defect=minimum_defect,energy_ledger_residual=float(initial['energy']-final['energy']-defect))


def run():
    manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(f.__file__))}
    rows=[case(n,kind) for kind,counts in (('axial',(16,32,64,128)),('transverse',(32,64,128,256,512))) for n in counts]
    checks={}
    for kind,limit in (('axial',.05),('transverse',.15)):
        selected=[r for r in rows if r['kind']==kind]
        checks[kind+'_fine']=max(selected[-1]['relative_gradient_error'],selected[-1]['relative_velocity_error'])<limit
        checks[kind+'_refinement']=all(b['relative_gradient_error']<.8*a['relative_gradient_error'] for a,b in zip(selected,selected[1:]))
    checks['momentum']=max(r['momentum_residual'] for r in rows)<1e-12
    checks['energy_ledger']=max(abs(r['energy_ledger_residual']) for r in rows)<1e-10
    checks['no_unexplained_energy_gain']=min(r['minimum_step_defect'] for r in rows)>-1e-9
    checks['sources_unchanged']=manifest=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(f.__file__))}
    return dict(passed=all(checks.values()),checks=checks,rows=rows,source_manifest=manifest,scope='EA2.5 MN periodic first-order flux candidate, quarter-wave period; exact axial and small-amplitude transverse reference. No outlet, body or full-duty benchmark. Numerical diffusion is not physical heat.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=run();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
