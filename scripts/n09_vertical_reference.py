"""Independent constant-material 1D limit of the held-drum assembly.

Direct consistent-mass chain plus actual 3D strap lengths projected to vertical
motion. No mass projection, ALE acceleration or runtime RHS is used to solve.
Initialization and parameter identity are shared; this is not a full simulator.
"""
import argparse,hashlib,json,time
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n09_supported_stress as stress,artifact_json


def run(cells,duration=.5,tolerance=1e-10,maximum_step=.0005,partition=None):
    if not 0<duration<=2 or not 1e-12<=tolerance<=1e-8 or not 0<maximum_step<=.001:raise ValueError('Bounded reference settings')
    began=time.perf_counter();source=stress.sources();c,m,env,state,fixed,_,caps=stress.fixture('stop',cells,partition=partition);mm=m.mechanical
    q0=np.array(state.drive.q);v0=np.array(state.drive.v);indices=np.array([1,*[8+3*i for i in range(cells)],mm.size-7]);n=len(indices)
    L=q0[6];hs=np.diff(stress.a.w.reference_knots(mm,L));rho=mm.density;M=np.zeros((n,n))
    M[0,0]=mm.dry_mass+rho*(mm.total_length-L);M[-2,-2]=mm.hook_mass;M[-1,-1]=mm.person_mass
    for i,h in enumerate(hs):M[i:i+2,i:i+2]+=rho*h/6*np.array([[2.,1.],[1.,2.]])
    gravity=M@np.full(n,mm.gravity[1]);outlet=stress.a.w.kinematics(mm,q0)[3][0]
    points=stress.a.w.kinematics(mm,q0)[3]
    if np.max(abs(points[:,[0,2]]-outlet[[0,2]]))>1e-12 or np.max(abs(v0[np.setdiff1d(np.arange(mm.size),indices)]))>1e-12:raise ValueError('Exactly vertical invariant state required')
    outlet_offset=outlet[1]-q0[1];eta=env.dissipation.strain_viscosity
    springs=[]
    for spring in env.springs:
        pa,_=stress.a.e.point(mm,q0,spring.a);pb,_=stress.a.e.point(mm,q0,spring.b)
        def body_index(p):
            return {'upper':0,'person':n-1,'hook':n-2,'world':None}[p.body]
        ia=body_index(spring.a);ib=body_index(spring.b);B=np.zeros(n)
        if ia is not None:B[ia]-=1
        if ib is not None:B[ib]+=1
        springs.append((spring,pb-pa,B))
    x0=q0[indices];u0=v0[indices];lengths0=np.diff(x0[:-1]);lengths0[0]-=outlet_offset
    elastic0=mm.ea*(lengths0/hs-1)
    def force(displacement,u,derivatives=False):
        f=gravity.copy();K=np.zeros_like(M);C=np.zeros_like(M);heat=0.
        for i in range(cells):
            h=hs[i]
            change=displacement[i+1]-displacement[i];length=lengths0[i]+change;rate=u[i+1]-u[i]
            if length<=0:raise ValueError('Vertical invariant cannot represent an inverted element')
            elastic=elastic0[i]+mm.ea/h*change
            load=max(0.,elastic+eta*rate/h) if length>h else 0.
            f[i]+=load;f[i+1]-=load
            if length>h:
                heat+=(load-elastic)*rate
                if load>0:
                    B=np.zeros(n);B[i]=-1;B[i+1]=1
                    K-=mm.ea/h*np.outer(B,B);C-=eta/h*np.outer(B,B)
        for spring,delta0,B in springs:
            delta=delta0.copy();delta[1]+=B@displacement;rate=B@u
            if spring.rest==0 and spring.mode=='both':
                load=spring.stiffness*delta[1]+spring.damping*rate
                ky=spring.stiffness;cv=spring.damping;heat+=spring.damping*rate**2
            else:
                length=np.linalg.norm(delta);ny=delta[1]/length;axial_speed=ny*rate
                extension=length-spring.rest
                on=spring.mode=='both' or (extension>0 if spring.mode=='tension' else extension<0)
                if not on:continue
                elastic=spring.stiffness*extension;axial_load=elastic+spring.damping*axial_speed
                clipped=(spring.mode=='tension' and axial_load<=0) or (spring.mode=='compression' and axial_load>=0)
                if clipped:axial_load=0.
                load=axial_load*ny;cv=spring.damping*ny**2
                ky=spring.stiffness*ny**2+spring.damping*rate*ny*(1-ny**2)/length+axial_load*(1-ny**2)/length
                if clipped:ky=0.;cv=0.
                heat+=(axial_load-elastic)*axial_speed
            f-=B*load;K-=ky*np.outer(B,B);C-=cv*np.outer(B,B)
        return f,heat,K,C
    # Increment positions avoid an arbitrary absolute-coordinate tolerance scale.
    calls=0
    def rhs(t,z):
        nonlocal calls
        calls+=1
        if calls>250000 or time.perf_counter()-began>180:raise RuntimeError(f'Independent reference review budget: calls={calls}, trial_time={t}')
        x=z[:n];u=u0+z[n:2*n];f,heat,_,_=force(x,u)
        return np.r_[u,np.linalg.solve(M,f),heat]
    def jac(t,z):
        x=z[:n];u=u0+z[n:2*n];_,_,K,C=force(x,u);J=np.zeros((2*n+1,2*n+1))
        J[:n,n:2*n]=np.eye(n);J[n:2*n,:n]=np.linalg.solve(M,K);J[n:2*n,n:2*n]=np.linalg.solve(M,C)
        # The passive heat ledger has no feedback into physical motion.
        for i in range(2*n):
            d=np.zeros_like(z);d[i]=1e-6
            J[-1,i]=(rhs(t,z+d)[-1]-rhs(t,z-d)[-1])/(2e-6)
        return J
    solution=solve_ivp(rhs,(0.,duration),np.zeros(2*n+1),method='Radau',rtol=tolerance,atol=tolerance*.01,
        max_step=maximum_step,jac=jac,dense_output=True)
    if not solution.success:raise RuntimeError(solution.message)
    def full(t):
        z=solution.sol(t);q=q0.copy();v=v0.copy();q[indices]=x0+z[:n];v[indices]=u0+z[n:2*n]
        return replace(state,drive=replace(state.drive,q=tuple(q),v=tuple(v),time=float(t),environment_heat=float(z[-1])))
    base=stress.a.energy(m,env,state);gate=1e-6+1e-5*stress.initial_energy_scale(m,env,state)
    def outputs(s,vectors=False):
        q=np.array(s.drive.q);v=np.array(s.drive.v);values=[];vector_values={}
        for i,spring in enumerate(env.springs):
            f,_,_=spring.evaluate(mm,q,v);index=7+3*(cells-1) if spring.b.body=='hook' else mm.size-8
            values.append(float(np.linalg.norm(f[index:index+3])))
            key='receiver_force_vector_N' if i==len(env.springs)-1 else f'strap_{i}_force_vector_N'
            vector_values[key]=f[index:index+3].tolist()
        return dict(receiver_force_N=values[-1],strap_0_force_N=values[0],strap_1_force_N=values[1],person_speed_m_s=abs(v[-7]),**(vector_values if vectors else {}))
    peaks={};worst=0.
    audit=np.unique(np.r_[solution.t,(solution.t[:-1]+solution.t[1:])/2])
    for t in audit:
        s=full(t);worst=max(worst,abs(stress.a.energy(m,env,s)-base))
        for k,v in outputs(s).items():peaks[k]=max(peaks.get(k,0.),v)
    frames=[]
    for t in np.arange(int(round(duration/.01))+1)*.01:
        if t>duration+1e-12:continue
        s=full(min(t,duration));frames.append(dict(time_s=s.drive.time,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,modes=s.modes,
            energy_error_J=stress.a.energy(m,env,s)-base,outputs=outputs(s,vectors=True)))
    end=full(duration)
    return dict(kind='stop',cells=cells,ea_N=mm.ea,viscosity_N_s=eta,duration_s=duration,tolerance=tolerance,maximum_step_s=maximum_step,
        completed=True,conservation_pass=worst<=gate,energy_error_J=worst,energy_gate_J=gate,accepted_end_s=duration,
        frames=frames,events=[],peaks=peaks,input=c,model=asdict(m),environment=asdict(env),initial_state=asdict(state),final_state=asdict(end),
        sources=source,sources_unchanged=source==stress.sources(),wall_s=time.perf_counter()-began,nfev=solution.nfev,njev=solution.njev,
        reference_solver=dict(name='independent vertical consistent-mass limit',source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
        scope='Straight held-drum invariant only; not payout, bending, sway, free suspension or full-N09 qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cells',type=int,default=16);p.add_argument('--tolerance',type=float,default=1e-10);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    try:r=run(args.cells,tolerance=args.tolerance)
    except Exception as error:r=dict(completed=False,failure=repr(error),scope='Failed independent reference attempt; no qualification')
    args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(r),separators=(',',':'),allow_nan=False))
    print({k:v for k,v in r.items() if k not in ('frames','input','model','environment','initial_state','final_state','sources')},flush=True)
    raise SystemExit(0 if r.get('completed') and r.get('conservation_pass') else 1)
