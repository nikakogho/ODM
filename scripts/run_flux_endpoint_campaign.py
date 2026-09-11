"""Spatial fixed-material endpoint recoil refinement with angular error exposed."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_endpoint_masses as j


def angular(m,y):
    x,u,g,v=j.unpack(m,y);h=m.length/m.cells;nodes=np.vstack((x[0],x[0]+h*np.cumsum(g,axis=0)));centers=(nodes[:-1]+nodes[1:])/2
    return np.sum(np.cross(x,np.asarray(m.masses)[:,None]*u),axis=0)+m.material.density*h*np.sum(np.cross(centers,v),axis=0)


def case(n):
    m=j.Model(cells=n);y=j.initial(m);x=(np.arange(n)+.5)/n;g=y[12:12+3*n].reshape(n,3);g[:,1]=.05*np.sinc(1/n)*np.cos(2*np.pi*x);y[3:6]=m.length/n*sum(g);v=y[12+3*n:].reshape(n,3);v[:,1]=.1*np.sin(np.pi*x)
    before=j.evaluate(m,y)[1];moment=angular(m,y);start=time.perf_counter()
    def rhs(t,z):
        dy,row=j.evaluate(m,z[:-1]);return np.r_[dy,row['numerical_dissipation_rate']]
    result=solve_ivp(rhs,(0,.05),np.r_[y,0.],rtol=1e-10,atol=1e-12,method='DOP853',max_step=.1/n/np.sqrt(m.material.ea/m.material.density))
    if not result.success:raise RuntimeError(result.message)
    final=result.y[:-1,-1];after=j.evaluate(m,final)[1]
    return dict(cells=n,elapsed_s=time.perf_counter()-start,rhs_calls=result.nfev,energy_residual=float(after['energy']+result.y[-1,-1]-before['energy']),numerical_energy_loss=float(result.y[-1,-1]),momentum_error=float(max(abs(after['momentum']-before['momentum']))),angular_momentum_error=float(max(abs(angular(m,final)-moment))),closure_error=float(max(abs(after['closure']))),endpoint_positions=final[:6].tolist(),endpoint_velocities=final[6:12].tolist())


def run():
    paths=[Path(__file__),Path(j.__file__),Path(j.f.__file__)];sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};rows=[case(n) for n in (8,16,32,64)]
    checks=dict(energy=max(abs(r['energy_residual']) for r in rows)<1e-8,momentum=max(r['momentum_error'] for r in rows)<1e-11,closure=max(r['closure_error'] for r in rows)<1e-11,nonnegative_defect=min(r['numerical_energy_loss'] for r in rows)>=0,source_unchanged=sources=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    return dict(passed=all(checks.values()),checks=checks,rows=rows,source_manifest=sources,scope='50 ms fixed-material translating endpoint component. Angular momentum error reported, not gated or claimed exact. No payout, gravity, rotation, capture or full-duty qualification.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    result=run();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
