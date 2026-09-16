"""Independent nodal versus directional-flux endpoint/refinement screen."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import impedance_endpoint_candidate as flux
from scripts.run_flux_endpoint_campaign import angular
from simulation.src.odm_sim import r10_planar_cable as nodal


def case(n):
    m=flux.Model(cells=n);h=m.length/n;coordinates=np.linspace(0,1,n+1)
    positions=np.column_stack((1.01*coordinates,.05*np.sin(2*np.pi*coordinates)/(2*np.pi),np.zeros(n+1)))
    velocities=np.column_stack((np.zeros(n+1),.1*np.sin(np.pi*coordinates),np.zeros(n+1)))
    g=np.diff(positions,axis=0)/h;v=np.column_stack((np.zeros(n),.1*np.sinc(.5/n)*np.sin(np.pi*(coordinates[:-1]+coordinates[1:])/2),np.zeros(n)))
    y=np.r_[positions[[0,-1]].ravel(),velocities[[0,-1]].ravel(),g.ravel(),v.ravel()]
    model=nodal.Model(dimension=3,cells=n,ea=m.material.ea,rho=m.material.density,viscosity=0.,gravity=(0.,0.,0.),contact_damping=0.)
    size=3*(n+1);z=np.r_[positions.ravel(),velocities.ravel()];began=time.perf_counter();calls=0
    def node_evaluate(z):
        p=z[:size].reshape(-1,3);v=z[size:].reshape(-1,3);state=nodal.State(0.,m.length,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.))
        row=nodal.evaluate(model,state,end_forces=((0.,0.,0.),(0.,0.,0.)));a=row['acceleration'].copy();a[[0,-1]]*=((m.material.density*h/2)/(np.asarray(m.masses)+m.material.density*h/2))[:,None]
        row['energy']+=.5*np.sum(np.asarray(m.masses)[:,None]*v[[0,-1]]**2)
        row['angular_momentum']+=np.sum(np.cross(p[[0,-1]],np.asarray(m.masses)[:,None]*v[[0,-1]]),axis=0)
        return np.r_[v.ravel(),a.ravel()],row
    def rhs(t,z):
        nonlocal calls
        calls+=1
        if calls>30000 or time.perf_counter()-began>180:raise RuntimeError('Declared endpoint flux budget')
        dy,row=flux.evaluate(m,z[:-1]);return np.r_[dy,row['numerical_dissipation_rate']]
    before=flux.evaluate(m,y)[1];node_before=node_evaluate(z)[1]
    a=solve_ivp(rhs,(0,.05),np.r_[y,0.],method='Radau',jac_sparsity=flux.sparsity(n),rtol=1e-9,atol=1e-11,max_step=.001)
    b=solve_ivp(lambda t,z:node_evaluate(z)[0],(0,.05),z,method='DOP853',rtol=1e-10,atol=1e-12,max_step=.1*h/np.sqrt(m.material.ea/m.material.density))
    if not a.success or not b.success:raise RuntimeError('Independent solver failure')
    final=a.y[:-1,-1];other=b.y[:,-1];after=flux.evaluate(m,final)[1];node_after=node_evaluate(other)[1]
    return dict(cells=n,elapsed_s=time.perf_counter()-began,flux_rhs_calls=calls,nodal_rhs_calls=b.nfev,endpoint_position_error=float(np.max(abs(final[:6]-other[:size].reshape(-1,3)[[0,-1]].ravel()))),endpoint_velocity_error=float(np.max(abs(final[6:12]-other[size:].reshape(-1,3)[[0,-1]].ravel()))),flux_angular_error=float(np.max(abs(angular(m,final)-angular(m,y)))),nodal_angular_error=float(np.max(abs(node_after['angular_momentum']-node_before['angular_momentum']))),nodal_energy_error=float(abs(node_after['energy']-node_before['energy'])),flux_energy_residual=float(after['energy']+a.y[-1,-1]-before['energy']),flux_momentum_error=float(np.max(abs(after['momentum']-before['momentum']))),closure_error=float(np.max(abs(after['closure']))),numerical_energy_loss=float(a.y[-1,-1]))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(flux.__file__),Path(flux.flux.__file__),Path(flux.base.__file__),Path(flux.base.f.__file__),Path(nodal.__file__),Path('simulation/src/odm_sim/stage12a2_energy_ports.py'),Path('scripts/run_flux_endpoint_campaign.py'),Path('scripts/test_impedance_endpoint_candidate.py'),Path('scripts/test_impedance_flux_candidate.py')]
    sources={str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in files}
    limits=dict(endpoint_position_error=2e-5,endpoint_velocity_error=.002,flux_angular_error=1e-6,nodal_angular_error=1e-10,nodal_energy_error=1e-9,flux_energy_residual=1e-8,flux_momentum_error=1e-10,closure_error=1e-10)
    (a.output/'manifest.json').write_text(json.dumps(dict(sources=sources,limits=limits),indent=2));rows=[]
    try:
        for n in (32,64,128):
            row=case(n);rows.append(row);(a.output/f'{n}.json').write_text(json.dumps(row,indent=2));print(row,flush=True)
        with (a.output/'tests.log').open('w') as log:
            tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_impedance_flux_candidate','scripts.test_impedance_endpoint_candidate']))
        checks={k:abs(rows[-1][k])<v for k,v in limits.items()};checks.update(tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,rows=rows,tests_run=tests.testsRun,scope='50 ms soft fixed-material cross-discretization endpoint screen, no payout, moving guide, gravity, drive, body rotation or lifecycle qualification.')
        (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=len(rows)),indent=2));raise
