"""Independent translating open-mass reference before spatial gas integration.

Exact rocket limit plus pressure-driven blowdown; includes exported inertial
momentum/energy. No connection to the operating common bank is claimed.
"""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import artifact_json,n10_pneumatic as gas
from work import n10_gas_flux_port as port


def run(output):
    if output.exists():raise ValueError('Fresh flux reference required')
    output.mkdir();began=time.perf_counter();sources={str(Path(f)):hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (__file__,port.__file__,gas.__file__)}
    protocol=dict(scope=__doc__,sources=sources,budget_s=60,energy_gate_J=1e-6,momentum_gate_N_s=1e-9,mass_gate_kg=1e-12,velocity_pair_gate_m_s=1e-7,tolerances=[1e-9,1e-10],maximum_steps_s=[.005,.0025])
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');runs=[]
    for kind in ('constant_rocket','blowdown','opposed_blowdown'):
        histories=[];rows=[];p=gas.Parameters();dry=2. if kind=='constant_rocket' else 55.;volume=.001
        initial_mass=1. if kind=='constant_rocket' else 800000.*volume/(p.gas_constant*298.15)
        initial_energy=20000. if kind=='constant_rocket' else 800000.*volume/(p.gamma-1)
        # [gas m,U, bulk xyz velocity, exported m,E, exported xyz momentum]
        origin=np.r_[initial_mass,initial_energy,[3.,-2.,1.],0.,0.,[0.,0.,0.]]
        def rhs(t,y,omit=False):
            if time.perf_counter()-began>60:raise RuntimeError('Flux reference budget')
            if kind=='constant_rocket':flow=.1;u=100.;enthalpy=flow*1e5
            else:
                pressure=(p.gamma-1)*y[1]/volume;temperature=y[1]/(y[0]*p.cv)
                flow=gas.mass_flow(p,pressure,temperature,p.ambient_pressure,1e-6)
                u=np.sqrt(max(0.,2*p.cp*temperature*(1-(min(p.ambient_pressure/pressure,1.))**((p.gamma-1)/p.gamma))))
                enthalpy=flow*p.cp*temperature
            splits=((.5,1),(.5,-1)) if kind=='opposed_blowdown' else ((1.,1),)
            fluxes=[port.evaluate(y[2:5],outflow=flow*f,outgoing_relative=(sign*u,0.,0.),outgoing_enthalpy=enthalpy*f) for f,sign in splits]
            force=sum((r['reaction_N'] for r in fluxes),start=np.zeros(3));P=sum((r['exported_momentum_N'] for r in fluxes),start=np.zeros(3));E=sum(r['exported_energy_W'] for r in fluxes)
            if omit:E=enthalpy # Deliberately wrong fixed-housing export.
            return np.r_[-flow,-enthalpy,force/(dry+y[0]),flow,E,P]
        for tol,step in zip(protocol['tolerances'],protocol['maximum_steps_s']):
            sol=solve_ivp(rhs,(0.,1.),origin,rtol=tol,atol=tol*1e-3,max_step=step,t_eval=np.linspace(0.,1.,201))
            if not sol.success:raise RuntimeError(sol.message)
            history=sol.y.T;histories.append(history);M=dry+history[:,0];v=history[:,2:5]
            energies=.5*M*np.sum(v*v,axis=1)+history[:,1]+history[:,6];momenta=M[:,None]*v+history[:,7:10]
            E0=.5*(dry+origin[0])*(origin[2:5]@origin[2:5])+origin[1];P0=(dry+origin[0])*origin[2:5]
            errors=dict(energy=float(max(abs(energies-E0))),momentum=float(np.max(abs(momenta-P0))),mass=float(max(abs(history[:,0]+history[:,5]-origin[0]))))
            analytic=float(max(abs(v[:,0]-(origin[2]-100.*np.log((dry+origin[0])/M))))) if kind=='constant_rocket' else None
            row=dict(tolerance=tol,maximum_step_s=step,errors=errors,analytic_rocket_velocity_error=analytic,passed=errors['energy']<=1e-6 and errors['momentum']<=1e-9 and errors['mass']<=1e-12 and (analytic is None or analytic<=1e-8),final=history[-1].tolist())
            rows.append(row)
        pair=float(np.max(abs(histories[0][:,2:5]-histories[1][:,2:5])))
        wrong=solve_ivp(lambda t,y:rhs(t,y,True),(0.,1.),origin,rtol=1e-10,atol=1e-13,max_step=.005).y[:,-1]
        wrong_energy=.5*(dry+wrong[0])*(wrong[2:5]@wrong[2:5])+wrong[1]+wrong[6]-E0
        result=dict(case=kind,rows=rows,pair_velocity_error=pair,omitted_inertial_export_energy_error_J=float(wrong_energy),passed=all(r['passed'] for r in rows) and pair<=1e-7 and abs(wrong_energy)>1e-6)
        runs.append(result);(output/(kind+'.json')).write_text(artifact_json.dumps(dict(**result,times=sol.t.tolist(),history=histories[-1].tolist())),encoding='utf-8');print(result,flush=True)
    summary=dict(passed=all(r['passed'] for r in runs),runs=runs,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()),elapsed_s=time.perf_counter()-began,scope=__doc__)
    summary['passed'] &= summary['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
