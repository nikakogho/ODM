"""Sealed-chamber finite piston joined to a translating/rotating housing.

Reuses the existing gas, spring, pad, stop and heat laws. No intake/exhaust;
constant gas mass is included in the stated housing allocation. Its finite
spatial distribution is not resolved. This is a mechanical coupling witness,
not an operating brake mission, two-caliper model or moving-flow qualification.
"""
import argparse,hashlib,json,time
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.spatial.transform import Rotation
from scripts import n10_mounted_slider as mechanics,n10_pneumatic as gas


def fixture():
    p=replace(gas.Parameters(),supply_area=0.,vent_area=0.,reservoir_conductance=0.,chamber_conductance=0.,piston_gravity=0.)
    m=mechanics.Parameters(55.-p.piston_mass,((3.,0.,0.),(0.,4.,0.),(0.,0.,5.)),p.piston_mass,(.2,-.1,.3),(0.,1.,0.))
    y=gas.initial(p,500000.);y[4]=.001;y[5]=.01;volume=p.dead_volume+p.piston_area*y[4]
    y[2]=200000.*volume/(p.gas_constant*p.ambient_temperature);y[3]=y[2]*p.cv*p.ambient_temperature
    return p,m,np.r_[np.array([.1,.2,-.1]),[.2,-.1,.3],[.2,-.1,.3],[.1,.2,-.15],y]


def rotation_rate(phi,omega):
    # Right-Jacobian inverse: Rdot = R [omega]x. No attitude projection/reset.
    theta=np.linalg.norm(phi);K=mechanics.skew(phi)
    if theta>=np.pi:raise ValueError('Declared local rotation-vector chart required')
    factor=1/12+theta*theta/720 if theta<1e-3 else (1-.5*theta/np.tan(.5*theta))/(theta*theta)
    return (np.eye(3)+.5*K+factor*K@K)@omega


def ports(p,m,y,held):
    R=Rotation.from_rotvec(y[3:6]).as_matrix();pneu=y[12:];v=np.r_[y[6:12],pneu[5]];g=np.array([0.,-9.81,0.])
    rates,detail=gas.evaluate(p,pneu,gas.Control())
    # The gas law's zero-gravity axial force is applied internally once.
    F=p.piston_mass*rates[5]
    if held:
        acceleration=np.zeros(7);acceleration[6]=F/p.piston_mass+g@(R@np.asarray(m.axis_body))
    else:acceleration=mechanics.acceleration(m,R,pneu[4],v,F,gravity=g)
    rates[5]=acceleration[6]
    result=np.r_[np.zeros(3) if held else y[6:9],np.zeros(3) if held else rotation_rate(y[3:6],y[9:12]),acceleration[:6],rates]
    return result,detail


def totals(p,m,y):
    R=Rotation.from_rotvec(y[3:6]).as_matrix();pneu=y[12:];v=np.r_[y[6:12],pneu[5]]
    energy=mechanics.energy(m,y[:3],R,pneu[4],v,(0.,-9.81,0.))+gas.accounted(p,pneu)-.5*p.piston_mass*pneu[5]**2
    P,L=mechanics.momentum(m,y[:3],R,pneu[4],v)
    r=np.asarray(m.offset_body)+pneu[4]*np.asarray(m.axis_body)
    first_moment=(m.housing_mass+m.moving_mass)*y[:3]+m.moving_mass*R@r
    return energy,P,L,first_moment


def integrate(p,m,initial,held,tol,deadline,start=0.,end=.1):
    def rhs(t,y):
        if time.perf_counter()>deadline:raise RuntimeError('Mounted sealed-piston review budget')
        return ports(p,m,y,held)[0]
    times=np.linspace(start,end,round((end-start)/.001)+1)
    sol=solve_ivp(rhs,(start,end),initial,method='Radau',rtol=tol,atol=tol*.001,max_step=.0002,t_eval=times)
    if not sol.success or sol.y.shape[1]!=len(times):raise RuntimeError('Complete mounted-piston trajectory required')
    return times,sol.y.T


def run(output):
    if output.exists():raise ValueError('Fresh coupled actuator reference required')
    output.mkdir();began=time.perf_counter();p,m,origin=fixture();sources={str(Path(f)):hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (__file__,mechanics.__file__,gas.__file__)}
    protocol=dict(scope=__doc__,gas=asdict(p),mechanics=asdict(m),source_manifest=sources,budget_s=300,energy_gate_J=1e-6,momentum_gate=1e-7)
    (output/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8');cases=[];failure=None
    try:
        for held in (True,False):
            initial=origin.copy()
            if held:initial[6:12]=0.
            E0,P0,L0,first=totals(p,m,initial);g=np.array([0.,-9.81,0.]);histories=[];checks=[]
            for tol in (1e-8,1e-9):
                times,h=integrate(p,m,initial,held,tol,began+300);histories.append(h);errors=[];perrors=[];lerrors=[]
                for t,y in zip(times,h):
                    E,P,L,_=totals(p,m,y);errors.append(abs(E-E0))
                    perrors.append(float(max(abs(P-P0-(m.housing_mass+m.moving_mass)*g*t))))
                    lerrors.append(float(max(abs(L-L0-np.cross(first,g)*t-.5*np.cross(P0,g)*t*t))))
                row=dict(held=held,tolerance=tol,energy_error_J=max(errors),linear_momentum_error=max(perrors),angular_momentum_error=max(lerrors),
                    rotation_error=max(float(np.max(abs(Rotation.from_rotvec(y[3:6]).as_matrix().T@Rotation.from_rotvec(y[3:6]).as_matrix()-np.eye(3)))) for y in h),time_s=times.tolist(),states=h.tolist())
                row['passed']=bool(row['energy_error_J']<=1e-6 and row['rotation_error']<=1e-10 and (held or max(row['linear_momentum_error'],row['angular_momentum_error'])<=1e-7))
                (output/(('held' if held else 'free')+'-'+str(tol)+'.json')).write_text(json.dumps(row,indent=2,allow_nan=False),encoding='utf-8');checks.append({k:v for k,v in row.items() if k not in ('states','time_s')})
            delta=np.max(abs(histories[0]-histories[1]),axis=0)
            # Exact state-dimension numerical gates, separately from conservation.
            limits=np.r_[np.full(6,1e-7),np.full(6,1e-5),[1e-10,1e-5,1e-10,1e-5,1e-7,1e-5,1e-10,1e-5,1e-5,1e-5]]
            case=dict(held=held,runs=checks,pair_max_errors=delta.tolist(),pair_limits=limits.tolist(),passed=all(r['passed'] for r in checks) and bool(np.all(delta<=limits)))
            # Replay the actual midpoint with all gas/heat/body states intact.
            _,replayed=integrate(p,m,histories[1][50],held,1e-9,began+300,start=.05)
            restart=np.max(abs(replayed-histories[1][50:]),axis=0);case['restart_errors']=restart.tolist();case['restart_passed']=bool(np.all(restart<=limits));case['passed'] &= case['restart_passed'];cases.append(case)
            print(case,flush=True)
    except Exception as error:failure=repr(error)
    unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items())
    result=dict(**protocol,passed=failure is None and len(cases)==2 and all(r['passed'] for r in cases) and unchanged,cases=cases,failure=failure,sources_unchanged=unchanged,elapsed_s=time.perf_counter()-began,whole_device_qualified=False)
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k in ('passed','failure','elapsed_s','sources_unchanged')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
