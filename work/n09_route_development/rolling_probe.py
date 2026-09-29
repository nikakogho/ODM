"""Owned N04 grooved-guide equilibrium and short shared-RHS disturbance.

Fixed carrier, person and hook are explicit external supports. This is not a
wearable mission or hardware guide selection. Geometry/rates remain assumed.
"""
import argparse,copy,hashlib,json,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
from scipy.optimize import root
from scripts import n04_model as a,n09_mesh_contract as mesh,n09_rolling_guide as rolling,n05_stiff_interval as stiff,artifact_json,n09_error_scales as scales


def sources():
    return {**a.source_manifest(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scripts/n05_stiff_interval.py':hashlib.sha256(Path(stiff.__file__).read_bytes()).hexdigest(),
        'scripts/n09_error_scales.py':hashlib.sha256(Path(scales.__file__).read_bytes()).hexdigest()}


def fixture(local_cells=16,free_cells=4,order=16):
    partition=mesh.outlet_refined(local_cells,free_cells,.15,.3,19.9)
    c=a.reference();c['cable'].update(cells=partition.cells,ea_N=250000.,initial_stretch=1.,direction=[1.,0.,0.],partition=asdict(partition))
    entry=.03;tension=1600.;g=rolling.Guide((0.,0.,0.),outer_radius=.03,groove_major_radius=.032,groove_minor_radius=.006,half_width=.007)
    cable_R=g.groove_major_radius-g.groove_minor_radius+.0025;radius=cable_R-tension/(g.stiffness*cable_R)
    center=np.asarray(c['outlet_assembly_m'])+np.array([entry,radius,0.])
    row=copy.deepcopy(c['package']['components'][-1]);row.update(name='left_guide_block',group='guide',mass_kg=.292,
        center_m=center.tolist(),dimensions_m=[.07,.10,.032],source='Ronstan 60 mm block mass class; provisional box/groove/inertia, not exact product geometry')
    c['package']['components'].append(row)
    mount=copy.deepcopy(row);mount.update(name='left_guide_mount',group='guide_mount',mass_kg=.1,center_m=(center+[0.,-.035,.024]).tolist(),
        dimensions_m=[.05,.08,.008],source='0.0864 kg aluminium plate envelope plus 0.0136 kg allocated fasteners; not strength qualified')
    c['package']['components'].append(mount)
    c['guide_rotor']=dict(component_name=row['name'],axis_assembly=[0.,0.,1.],inertia_kg_m2=.00002)
    raw=asdict(g);raw.pop('center');raw.update(center_assembly_m=center.tolist(),quadrature_order=order);c['rolling_guide']=raw
    m,env,state,report=a.build(c);mm=m.mechanical
    env=replace(env,base=replace(env.base,springs=(),dissipation=replace(env.base.dissipation,strain_viscosity=20.)))
    q=np.asarray(state.drive.q).copy();v=np.zeros(mm.size);knots=a.w.reference_knots(mm,q[6]);stretch=1+tension/mm.ea
    points=[];origin=np.asarray(c['outlet_assembly_m'])
    for arc in knots*stretch:
        if arc<=entry:p=(arc,0.,0.)
        elif arc<=entry+np.pi*radius/2:
            theta=-np.pi/2+(arc-entry)/radius;p=(entry+radius*np.cos(theta),radius+radius*np.sin(theta),0.)
        else:p=(entry+radius,radius+arc-entry-np.pi*radius/2,0.)
        points.append(origin+np.asarray(p))
    q[7:7+3*mm.cells]=np.asarray(points[1:]).ravel();indices=np.array([7+3*i+j for i in range(mm.cells-1) for j in (0,1)])
    hs=np.diff(knots);calls=0;began=time.perf_counter()
    def evaluate(x):
        nonlocal calls
        calls+=1
        if time.perf_counter()-began>180:raise RuntimeError('Guide equilibrium setup review budget')
        trial=q.copy();trial[indices]=x;pts=a.w.kinematics(mm,trial)[3];edges=np.diff(pts,axis=0);length=np.linalg.norm(edges,axis=1)
        nodal=np.zeros_like(pts);loads=mm.ea*np.maximum(length/hs-1,0.);f=loads[:,None]*edges/length[:,None];nodal[:-1]+=f;nodal[1:]-=f
        # Independent static assembly, no variational acceleration evaluation.
        force=rolling.evaluate(mm,trial,v,env.guide,order)[0];force[7:7+3*mm.cells]+=nodal[1:].ravel()
        return trial,force
    sol=root(lambda x:evaluate(x)[1][indices]/tension,q[indices],tol=1e-10);q,f=evaluate(sol.x);residual=float(max(abs(f[indices])))
    if residual>.001:raise RuntimeError(f'Guide equilibrium not resolved: residual={residual}, message={sol.message}')
    fixed=tuple(range(6))+tuple(range(mm.size-8,mm.size-2))+tuple(range(7+3*(mm.cells-1),7+3*mm.cells))
    state=replace(state,drive=replace(state.drive,q=tuple(q),v=tuple(v),mode='both',isolated=True),modes=(0,0))
    report.update(equilibrium_force_residual_N=residual,equilibrium_calls=calls,guide_setup_wall_s=time.perf_counter()-began,
        support='Fixed carrier, person and hook; internal cable nodes and sheave spin free; drum held by actual shaft ports',
        removed_ports='Straps removed only in this fixed-body component probe; not a supported-person mission')
    return c,m,env,state,fixed,report


def run(local_cells=8,free_cells=4,duration=.005,tolerance=1e-8,maximum_step=.0001,order=16,method='BDF',mechanical_jacobian='held',interval_duration=.001,error_scale='uniform'):
    if not 0<duration<=.1 or not 1e-11<=tolerance<=1e-6 or not 0<maximum_step<=.001:raise ValueError('Bounded guide disturbance required')
    if not 0<interval_duration<=.005:raise ValueError('Bounded independently audited interval')
    source=sources();began=time.perf_counter();c,m,env,state,fixed,report=fixture(local_cells,free_cells,order);mm=m.mechanical
    v=np.asarray(state.drive.v).copy();v[mm.guide_index]=10.;state=replace(state,drive=replace(state.drive,v=tuple(v)));initial=state
    # Compile/evaluate the same physical RHS once without advancing state.
    # Cold setup remains in total case wall time; the 120 s interval budget
    # measures integration, not a first-call compiler invocation.
    warm=time.perf_counter();origin,physical,_=a.d.interval(m,state.drive,environment=env,fixed=fixed,isolated=True,clutch_capacity=120.,brake_capacity=145.)
    physical(origin);warm=time.perf_counter()-warm
    base=a.energy(m,env,state);gate=1e-6+1e-5*max(1.,a.w.kinetic(mm,np.array(state.drive.q),v)+a.w.potential(mm,np.array(state.drive.q))+env.potential(state.drive.q))
    rows=[];failure=None;peaks={};worst=0.;intervals=[]
    def diagnostics(drive):
        q=np.array(drive.q);v=np.array(drive.v);f,H,U,info=rolling.evaluate(mm,q,v,env.guide,order)
        return dict(energy_error_J=abs(a.energy(m,env,replace(state,drive=drive))-base),guide_load_N=float(np.linalg.norm(info['owner_reaction_N'])),
            guide_spin_rad_s=abs(v[mm.guide_index]),contact_penetration_m=info['penetration_m'])
    def save(s):rows.append(dict(time_s=s.drive.time,q=s.drive.q,v=s.drive.v,environment_heat_J=s.drive.environment_heat,outputs=diagnostics(s.drive)))
    save(state);clock=np.linspace(0.,duration,11)[1:]
    try:
        while state.drive.time<duration-1e-12:
            if time.perf_counter()-began>600:raise RuntimeError('Guide dynamic case review budget')
            dt=min(interval_duration,duration-state.drive.time);now=state.drive.time
            samples=clock[(clock>now+1e-12)&(clock<=now+dt+1e-12)]-now
            samples=np.clip(samples,0.,dt)
            state,row=stiff.advance(m,env,state,dt,fixed=fixed,clutch_capacity=120.,brake_capacity=145.,isolated=True,tolerance=tolerance,
                maximum_step=min(maximum_step,dt),diagnostics=diagnostics,sample_times=samples,on_sample=save,method=method,mechanical_jacobian=mechanical_jacobian,error_scale=error_scale)
            intervals.append(row);worst=max(worst,row['accepted_midpoint_diagnostic_peaks']['energy_error_J'])
            for k,value in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),value)
            if row['event']:raise RuntimeError('Unqualified shaft transition in guide disturbance: '+row['event'])
    except Exception as error:failure=repr(error)
    return dict(completed=failure is None,passed=failure is None and worst<=gate,failure=failure,energy_error_J=worst,energy_gate_J=gate,
        accepted_end_s=state.drive.time,duration_s=duration,local_cells=local_cells,free_cells=free_cells,quadrature_order=order,
        tolerance=tolerance,maximum_step_s=maximum_step,interval_duration_s=interval_duration,method=method,mechanical_jacobian=mechanical_jacobian,error_scale=error_scale,cold_rhs_setup_wall_s=warm,wall_s=time.perf_counter()-began,peaks=peaks,frames=rows,intervals=intervals,
        input=c,model=asdict(m),environment=asdict(env),initial_state=asdict(initial),final_state=asdict(state),package=report,
        sources=source,sources_unchanged=source==sources(),scope='Fixed-body loaded-guide spin disturbance; not a routed retrieval or launch mission')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--local-cells',type=int,default=8);p.add_argument('--duration',type=float,default=.005)
    p.add_argument('--tolerance',type=float,default=1e-8);p.add_argument('--maximum-step',type=float,default=.0001);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    try:result=run(args.local_cells,duration=args.duration,tolerance=args.tolerance,maximum_step=args.maximum_step)
    except Exception as error:result=dict(completed=False,passed=False,failure=repr(error))
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
    raise SystemExit(0 if result['passed'] and result.get('sources_unchanged') else 1)
