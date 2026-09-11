"""Independent existing nodal-cable limit of the new fixed-material flux join."""
import argparse,json,hashlib,sys,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.src.odm_sim import r10_planar_cable as nodal
from scripts import flux_endpoint_masses as flux
from scripts.run_flux_endpoint_campaign import angular


def compare(n):
    m=flux.Model(cells=n);h=m.length/n;coordinates=np.linspace(0.,1.,n+1);positions=np.column_stack((1.01*coordinates,.05*np.sin(2*np.pi*coordinates)/(2*np.pi),np.zeros(n+1)));velocities=np.column_stack((np.zeros(n+1),.1*np.sin(np.pi*coordinates),np.zeros(n+1)))
    g=np.diff(positions,axis=0)/h;v=np.column_stack((np.zeros(n),.1*np.sinc(.5/n)*np.sin(np.pi*(coordinates[:-1]+coordinates[1:])/2),np.zeros(n)))
    y=np.r_[positions[[0,-1]].ravel(),velocities[[0,-1]].ravel(),g.ravel(),v.ravel()]
    model=nodal.Model(dimension=3,cells=n,ea=m.material.ea,rho=m.material.density,viscosity=0.,gravity=(0.,0.,0.),contact_damping=0.);size=3*(n+1);node_y=np.r_[positions.ravel(),velocities.ravel()]
    def node_evaluate(z):
        p=z[:size].reshape(-1,3);v=z[size:].reshape(-1,3);state=nodal.State(0.,m.length,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.));row=nodal.evaluate(model,state,end_forces=((0.,0.,0.),(0.,0.,0.)));a=row['acceleration'].copy();a[[0,-1]]*=((m.material.density*h/2)/(np.asarray(m.masses)+m.material.density*h/2))[:,None]
        row['energy']+=.5*np.sum(np.asarray(m.masses)[:,None]*v[[0,-1]]**2);row['angular_momentum']+=np.sum(np.cross(p[[0,-1]],np.asarray(m.masses)[:,None]*v[[0,-1]]),axis=0)
        return np.r_[v.ravel(),a.ravel()],row
    before=node_evaluate(node_y)[1];initial_angular=angular(m,y);start=time.perf_counter();dt=.1*h/np.sqrt(m.material.ea/m.material.density)
    a=solve_ivp(lambda t,y:flux.evaluate(m,y)[0],(0.,.05),y,method='DOP853',rtol=1e-10,atol=1e-12,max_step=dt)
    b=solve_ivp(lambda t,y:node_evaluate(y)[0],(0.,.05),node_y,method='DOP853',rtol=1e-10,atol=1e-12,max_step=dt)
    if not a.success or not b.success:raise RuntimeError('Independent integration failed')
    end=a.y[:,-1];node=b.y[:,-1];after=node_evaluate(node)[1]
    return dict(cells=n,elapsed_s=time.perf_counter()-start,endpoint_position_error=float(np.max(abs(end[:6]-node[:size].reshape(-1,3)[[0,-1]].ravel()))),endpoint_velocity_error=float(np.max(abs(end[6:12]-node[size:].reshape(-1,3)[[0,-1]].ravel()))),flux_angular_error=float(np.max(abs(angular(m,end)-initial_angular))),nodal_angular_error=float(np.max(abs(after['angular_momentum']-before['angular_momentum']))),nodal_energy_error=float(abs(after['energy']-before['energy'])))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cells',type=int,nargs='+',default=[16,32,64,128]);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    if len(a.cells)<2 or any(n<2 or n>512 for n in a.cells) or any(b!=2*c for c,b in zip(a.cells,a.cells[1:])):p.error('Bounded doubling sequence required')
    paths=(Path(__file__),Path(nodal.__file__),Path(flux.__file__),Path(flux.f.__file__),Path('scripts/run_flux_endpoint_campaign.py'));manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    limits=dict(endpoint_position_error=2e-5,endpoint_velocity_error=.002,flux_angular_error=1e-6,nodal_angular_error=1e-10,nodal_energy_error=1e-9)
    rows=[]
    for n in a.cells:rows.append(compare(n));print(rows[-1],flush=True)
    checks={k:rows[-1][k]<v for k,v in limits.items()};checks['sources_unchanged']=manifest=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=dict(passed=all(checks.values()),checks=checks,limits=limits,rows=rows,source_manifest=manifest,scope='Matched fixed-material 50 ms endpoint cross-discretization screen. No payout/guide qualification. Explicit angular gate separate from energy.')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
