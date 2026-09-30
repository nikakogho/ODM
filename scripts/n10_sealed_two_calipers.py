"""Two sealed unequal calipers on one moving housing, including one jam.

One reservoir state and two independent chambers/piston states. No flow or
brake/disc torque join; gas mass allocation has the prior lumped sealed limit.
"""
import argparse,hashlib,json,time
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.spatial.transform import Rotation
from scripts import n10_sealed_mounted_pneumatic as one,n10_mounted_sliders as mechanics


def fixture(locked):
    p,member,origin=one.fixture();members=tuple(replace(member,housing_mass=54.5,moving_mass=.25,offset_body=(x,-.1,.3)) for x in (.2,-.2));assembly=mechanics.Assembly(members)
    chambers=[]
    for i,pressure in enumerate((200000.,250000.)):
        state=origin[12:].copy();state[5]=0. if i in locked else .01;volume=p.dead_volume+p.piston_area*state[4]
        state[2]=pressure*volume/(p.gas_constant*p.ambient_temperature);state[3]=state[2]*p.cv*p.ambient_temperature;chambers.append(state[2:])
    return p,assembly,np.r_[origin[:12],origin[12:14],*chambers]


def split(y):return [np.r_[y[12:14],y[14+8*i:22+8*i]] for i in range(2)]


def rhs(p,assembly,y,locked):
    states=split(y);R=Rotation.from_rotvec(y[3:6]).as_matrix();v=np.r_[y[6:12],[s[5] for s in states]];rows=[one.gas.evaluate(p,s,one.gas.Control()) for s in states]
    forces=[p.piston_mass*r[0][5] for r in rows]
    a,reactions=mechanics.acceleration(assembly,R,[s[4] for s in states],v,forces,locked=locked,gravity=(0.,-9.81,0.))
    rates=[r[0] for r in rows]
    for i in range(2):rates[i][5]=a[6+i]
    shared=sum((r[:2] for r in rates),start=np.zeros(2))
    return np.r_[y[6:9],one.rotation_rate(y[3:6],y[9:12]),a[:6],shared,*[r[2:] for r in rates]],dict(pad_force_N=[r[1]['pad_force_N'] for r in rows],jam_reaction_N=reactions.tolist())


def totals(p,assembly,y):
    states=split(y);R=Rotation.from_rotvec(y[3:6]).as_matrix();v=np.r_[y[6:12],[s[5] for s in states]]
    E,P,L,first=mechanics.totals(assembly,y[:3],R,[s[4] for s in states],v,(0.,-9.81,0.))
    E+=sum(one.gas.accounted(p,s)-.5*p.piston_mass*s[5]**2 for s in states)-y[13]
    return E,P,L,first


def integrate(p,assembly,y,locked,tol,deadline,start=0.,end=.1):
    # Eliminate constrained coordinates from the solver, including its numerical
    # Jacobian probes. They are not ODE states with a post-step velocity reset.
    if any(y[17+8*i]!=0. for i in locked):raise ValueError('Cannot initialize a jam from a moving piston')
    if any(getattr(p,key)!=0. for key in ('supply_area','vent_area','reservoir_conductance','chamber_conductance')):raise ValueError('Sealed adiabatic reference only')
    # Reservoir mass/energy, chamber masses and mass/enthalpy exports have
    # exactly zero derivatives in this declared sealed problem. Excluding
    # them prevents adaptive finite-difference Jacobians from escalating a
    # probe on a constant, disconnected reservoir to nonphysical pressures.
    constant=(12,13,14,18,19,22,26,27)
    fixed={j:float(y[j]) for j in (*constant,*[j for i in locked for j in (16+8*i,17+8*i)])}
    active=np.array([j for j in range(len(y)) if j not in fixed]);template=np.array(y,copy=True)
    def expand(z):
        full=template.copy();full[active]=z;return full
    def actual(t,z):
        if time.perf_counter()>deadline:raise RuntimeError('Two-caliper reference review budget')
        return rhs(p,assembly,expand(z),locked)[0][active]
    def jacobian(t,z):
        # Bounded Newton probes, not adaptive factors on zero columns (the
        # exported ledgers do not feed forces). No physical state is clipped.
        scales=np.ones(30);scales[[16,24]]=.001;J=np.empty((len(z),len(z)))
        for j,index in enumerate(active):
            h=1e-7*max(scales[index],abs(z[j]));plus=z.copy();minus=z.copy();plus[j]+=h;minus[j]-=h
            J[:,j]=(actual(t,plus)-actual(t,minus))/(2*h)
        return J
    times=np.linspace(start,end,round((end-start)/.001)+1);s=solve_ivp(actual,(start,end),y[active],rtol=tol,atol=tol*.001,method='Radau',jac=jacobian,max_step=.0002,t_eval=times)
    if not s.success or s.y.shape[1]!=len(times):raise RuntimeError('Complete two-caliper trajectory required')
    return times,np.array([expand(z) for z in s.y.T])


def run(output):
    if output.exists():raise ValueError('Fresh two-caliper reference required')
    output.mkdir();began=time.perf_counter();sources={str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,one.__file__,mechanics.__file__,mechanics.single.__file__,one.gas.__file__)};cases=[];failure=None
    protocol=dict(scope=__doc__,budget_s=600,energy_gate_J=1e-6,momentum_gate=1e-7,sources=sources)
    (output/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
    try:
        for locked in ((),(0,)):
            p,assembly,initial=fixture(locked);E0,P0,L0,first=totals(p,assembly,initial);g=np.array([0.,-9.81,0.]);histories=[];runs=[];name='jam-one' if locked else 'unequal-free'
            for tol in (1e-9,1e-10):
                times,h=integrate(p,assembly,initial,locked,tol,began+600);histories.append(h);errors=[]
                for t,y in zip(times,h):
                    E,P,L,_=totals(p,assembly,y);errors.append([abs(E-E0),max(abs(P-P0-55.*g*t)),max(abs(L-L0-np.cross(first,g)*t-.5*np.cross(P0,g)*t*t))])
                maxima=np.max(errors,axis=0);row=dict(tolerance=tol,errors=maxima.tolist(),passed=bool(np.all(maxima<=[1e-6,1e-7,1e-7])),time_s=times.tolist(),states=h.tolist(),last_forces=rhs(p,assembly,h[-1],locked)[1])
                (output/(name+'-'+str(tol)+'.json')).write_text(json.dumps(row,indent=2,allow_nan=False),encoding='utf-8');runs.append({k:v for k,v in row.items() if k not in ('time_s','states')})
            limits=np.r_[np.full(6,1e-7),np.full(6,1e-5),[1e-10,1e-5],np.tile([1e-10,1e-5,1e-7,1e-5,1e-10,1e-5,1e-5,1e-5],2)]
            pair=np.max(abs(histories[0]-histories[1]),axis=0);_,replay=integrate(p,assembly,histories[1][50],locked,1e-10,began+600,start=.05);restart=np.max(abs(replay-histories[1][50:]),axis=0)
            jam_held=not locked or all(np.all(histories[1][:,16+8*i]==initial[16+8*i]) and np.all(histories[1][:,17+8*i]==0.) for i in locked)
            case=dict(name=name,runs=runs,pair_errors=pair.tolist(),restart_errors=restart.tolist(),limits=limits.tolist(),jam_coordinate_held=jam_held,passed=all(r['passed'] for r in runs) and bool(np.all(pair<=limits) and np.all(restart<=limits)) and jam_held);cases.append(case);print(case,flush=True)
    except Exception as error:failure=repr(error)
    unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items());result=dict(**protocol,passed=failure is None and len(cases)==2 and all(c['passed'] for c in cases) and unchanged,cases=cases,failure=failure,sources_unchanged=unchanged,elapsed_s=time.perf_counter()-began)
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k in ('passed','failure','elapsed_s')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
