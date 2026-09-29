"""Moving-material probes using the owned N04 RHS, not another physical solver."""
import argparse,hashlib,json,time
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp,Radau,DOP853
from scripts import n04_model as a,physical_increment_jacobian as jac,artifact_json,n09_guide_contact as guide,n09_free_tangent as tangent

KINDS=('straight_payout','straight_retrieval','curved_payout','curved_retrieval','slack_retrieval','slack_pickup','guide_payout','guide_retrieval')


def fixture(kind,n,backend='compiled',viscosity=0.,partition=None):
    if kind not in KINDS or type(n) is not int or not 1<=n<=64:raise ValueError('Named case and bounded mesh required')
    if not np.isfinite(viscosity) or not 0<=viscosity<=100.:raise ValueError('Declared bounded material viscosity')
    config=a.reference();config['cable'].update(cells=n,ea_N=250000.,initial_stretch=1.,direction=[1.,0.,0.])
    if partition is not None:config['cable']['partition']=asdict(partition)
    m,env,state,report=a.build(config,backend);mm=m.mechanical
    # Fixed person and carrier cannot do work; remove irrelevant strap strain.
    env=replace(env,springs=(),dissipation=replace(env.dissipation,strain_viscosity=viscosity))
    q=np.array(state.drive.q);v=np.zeros(mm.size);s=a.w.reference_knots(mm,q[6])/q[6]
    speed=.5 if kind.endswith('payout') else -.5
    span=7.9 if kind.startswith('slack') else 8.
    origin=a.w.kinematics(mm,q)[3][0]
    points=origin+np.column_stack((span*s,np.zeros_like(s),np.zeros_like(s)))
    if kind.startswith(('curved','guide','slack')):
        points[:,1]+=.05*np.sin(np.pi*s);points[:,2]+=.03*np.sin(2*np.pi*s)
    q[7:7+3*n]=points[1:].ravel();v[6]=speed
    # Straight constant-stretch mesh motion is b_i Ldot, not zeta_i/L Ldot.
    for i in range(n):v[7+3*i]=speed*(mm.mesh_fractions[i+1] if mm.mesh_fractions else s[i+1])
    if kind=='slack_pickup':v[7:7+3*n]=0.
    state=replace(state,drive=replace(state.drive,q=tuple(q),v=tuple(v),isolated=True,mode='free'),modes=(None,None))
    if kind.startswith('guide'):
        env=guide.Environment(env,(guide.Sphere(tuple(origin+[4.,.29,0.]),.26,100000.,.2),))
    fixed=tuple(range(6))+tuple(range(mm.size-8,mm.size-2))
    report.update(support='Fixed carrier and person; free cable and spool; isolated circuit and open transmission',
        fixture='Prescribed initial geometry and velocity field, not a retained launch state')
    return config,m,env,state,fixed,report


def sources():
    paths=[Path(__file__),Path(jac.__file__),Path(guide.__file__),Path(tangent.__file__)]
    return {**a.source_manifest(),**{p.relative_to(a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def run(kind,n,*,duration=.2,tolerance=1e-8,maximum_step=.001,budget=600.,backend='compiled',viscosity=0.,jacobian_step=1e-6,mechanical_jacobian='finite',integration_method='Radau',partition=None):
    if not 0<duration<=2 or not 1e-11<=tolerance<=1e-6 or not 0<maximum_step<=.01 or not 0<budget<=1800.:raise ValueError('Declared bounded investigation required')
    if not 1e-8<=jacobian_step<=1e-3:raise ValueError('Declared physical Jacobian scale')
    if mechanical_jacobian not in ('finite','free'):raise ValueError('Explicit mechanical derivative method')
    if integration_method not in ('Radau','DOP853'):raise ValueError('Explicit transport integration method')
    if integration_method=='DOP853' and (maximum_step>.0001 or mechanical_jacobian!='finite'):raise ValueError('DOP853 requires bounded maximum step and no unused Jacobian override')
    source=sources();config,m,env,state,fixed,report=fixture(kind,n,backend,viscosity,partition);mm=m.mechanical
    if partition is not None and integration_method=='DOP853':raise ValueError('Explicit local-mesh stability envelope not yet qualified; use implicit method')
    origin,physical,finish=a.d.interval(m,state.drive,isolated=True,clutch_capacity=0.,brake_capacity=0.,environment=env,fixed=fixed)
    prepared=tangent.Derivative(m,env,state.drive,fixed) if mechanical_jacobian=='free' and tangent.applicable(m,env,state.drive,fixed) else None
    base=a.energy(m,env,state);energy_scale=max(1.,a.w.kinetic(mm,np.array(state.drive.q),np.array(state.drive.v))+a.w.potential(mm,np.array(state.drive.q))+env.potential(state.drive.q))
    gate=1e-6+1e-5*energy_scale;began=time.perf_counter();calls=0;accepted=[];worst=0.;peakforce=0.;peakvelocity=0.;peakport=0.
    active=[i for i in range(mm.size) if i not in fixed];count=physical.coordinate_count
    hook=7+3*(n-1);hook_active=[active.index(hook+i) for i in range(3)]
    def audit(t,z,save=False):
        nonlocal worst,peakforce,peakvelocity,peakport
        actual=finish(origin+z,t,check=False);q=np.array(actual.q);v=np.array(actual.v)
        p,maps=a.w.kinematics(mm,q)[3:];h=np.diff(a.w.reference_knots(mm,q[6]));edges=np.diff(p,axis=0);length=np.linalg.norm(edges,axis=1)
        forces=mm.ea*np.maximum(length/h-1,0.);velocity=np.array([mapping@v for mapping in maps])
        acceleration=physical(origin+z)[count:2*count][hook_active]
        port=mm.hook_mass*(acceleration-np.array(mm.gravity))-env(q,v)[0][hook:hook+3]
        error=a.energy(m,env,replace(state,drive=actual))-base
        worst=max(worst,abs(error));peakforce=max(peakforce,float(max(forces)));peakvelocity=max(peakvelocity,float(np.max(np.linalg.norm(velocity,axis=1))))
        peakport=max(peakport,float(np.linalg.norm(port)))
        row=dict(time_s=float(t),paid_length_m=float(q[6]),material_rate_m_s=float(v[6]),
            endpoint_position_m=p[-1].tolist(),endpoint_velocity_m_s=velocity[-1].tolist(),
            endpoint_cable_force_N=port.tolist(),segment_tension_N=forces.tolist(),node_position_m=p.tolist(),node_mesh_velocity_m_s=velocity.tolist(),
            energy_error_J=float(error),q=q.tolist(),v=v.tolist(),circuit=actual.circuit)
        if save:accepted.append(row)
        return row
    def count_evaluation(t):
        nonlocal calls
        calls+=1
        if calls%50==0 and time.perf_counter()-began>budget:raise RuntimeError('N09 moving-cable investigation budget exceeded')
    def rhs(t,z):
        count_evaluation(t)
        return physical(origin+z)
    def derivative(t,z):
        return prepared.evaluate(t,z,origin,jacobian_step,before_call=count_evaluation) if prepared is not None else jac.evaluate(rhs,t,z,origin,relative_step=jacobian_step)
    class Audited(Radau if integration_method=='Radau' else DOP853):
        def dense_output(self):
            # Reuse the same polynomial for the midpoint, roots and output
            # clock. DOP853 otherwise repeats its extra dense-stage RHS calls.
            if getattr(self,'_audit_dense',None) is None:self._audit_dense=super().dense_output()
            return self._audit_dense
        def step(self):
            old=self.t;self._audit_dense=None;message=super().step()
            if self.status!='failed':
                audit(self.t,self.y,True)
                if self.t>old:audit((old+self.t)/2,self.dense_output()((old+self.t)/2))
            return message
    audit(0.,np.zeros_like(origin),True);failure=None;rows=[];solver={}
    try:
        def reversal(t,z):return finish(origin+z,t,check=False).v[6]
        def capacity(t,z):return mm.total_length-.01-finish(origin+z,t,check=False).q[6]
        def empty(t,z):return finish(origin+z,t,check=False).q[6]-.01
        capacity.terminal=True;empty.terminal=True;capacity.direction=-1;empty.direction=-1
        sol=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=Audited,rtol=tolerance,atol=tolerance*.01,
            max_step=maximum_step,t_eval=np.linspace(0.,duration,101),events=(reversal,capacity,empty),
            **(dict(jac=derivative) if integration_method=='Radau' else {}))
        if not sol.success:raise RuntimeError(sol.message)
        rows=[audit(t,z) for t,z in zip(sol.t,sol.y.T)];solver=dict(nfev=sol.nfev,njev=sol.njev,nlu=sol.nlu,
            events={name:values.tolist() for name,values in zip(('reversal','capacity_boundary','empty_boundary'),sol.t_events)})
        if sol.status==1:failure='Inventory boundary reached: diagnostic terminates without modelling a mechanical stop'
    except Exception as error:failure=repr(error)
    return dict(kind=kind,cells=n,duration_s=duration,tolerance=tolerance,maximum_step_s=maximum_step,jacobian_step=jacobian_step,
        mechanical_jacobian='not_used' if integration_method=='DOP853' else 'free' if prepared is not None else 'finite',integration_method=integration_method,
        constitutive=dict(strain_viscosity_N_s=viscosity,status='provisional sensitivity, not measured'),
        backend=backend,completed=failure is None,failure=failure,passed=failure is None and worst<=gate,
        energy_gate_J=gate,energy_error_J=worst,peak_segment_tension_N=peakforce,peak_endpoint_cable_force_N=peakport,peak_mesh_velocity_m_s=peakvelocity,
        wall_s=time.perf_counter()-began,calls=calls,solver=solver,accepted_steps=len(accepted)-1,
        last_accepted=accepted[-1],samples=rows,config=config,model=asdict(m),package=report,
        sources=source,sources_unchanged=source==sources(),scope='N09 isolated moving-material component probe; no mesh/time/mission qualification claimed')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--kind',choices=KINDS,required=True)
    p.add_argument('--cells',type=int,default=8);p.add_argument('--duration',type=float,default=.2);p.add_argument('--tolerance',type=float,default=1e-8)
    p.add_argument('--maximum-step',type=float,default=.001);p.add_argument('--budget',type=float,default=600.);p.add_argument('--backend',choices=('compiled','reference'),default='compiled')
    p.add_argument('--viscosity',type=float,default=0.);p.add_argument('--jacobian-step',type=float,default=1e-6);p.add_argument('--mechanical-jacobian',choices=('finite','free'),default='finite');p.add_argument('--method',choices=('Radau','DOP853'),default='Radau');args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    result=run(args.kind,args.cells,duration=args.duration,tolerance=args.tolerance,maximum_step=args.maximum_step,budget=args.budget,backend=args.backend,viscosity=args.viscosity,jacobian_step=args.jacobian_step,mechanical_jacobian=args.mechanical_jacobian,integration_method=args.method)
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(result),separators=(',',':'),allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('samples','last_accepted','config','model','package','sources')},flush=True)
    raise SystemExit(0 if result['passed'] and result['sources_unchanged'] else 1)
