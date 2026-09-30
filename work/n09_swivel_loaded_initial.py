"""Fresh supported equilibrium for the owned swivel package, yaw unconstrained.

Carrier/person transverse positions and attitudes have explicit supports.
Vertical positions, every cable node and yaw must balance their actual force.
Guide axial phase is cyclic; all initial velocities are zero. No keeper or
manufactured joint qualification is implied by equilibrium.
"""
from dataclasses import replace,asdict
from pathlib import Path
import argparse,hashlib,time
import numpy as np
from scipy.optimize import root
from experiments import variational_compiled as compiled
from scripts import n09_swivel_package as package,n04_model as a,n09_equilibrium_frame as frame,artifact_json


def sources():
    paths=(Path(__file__),Path(package.__file__),Path(package.original.__file__),Path(package.direct.__file__),Path(package.tubes.__file__),Path(frame.__file__))
    return {**a.source_manifest(),**{p.resolve().relative_to(a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def seed(contact_cells=16,free_cells=8,free_span=8.,ea_N=250000.):
    c,inventory=package.reference(contact_cells,free_span,free_cells=free_cells,ea_N=ea_N)
    m,e,state,report=a.build(c);mm=m.mechanical;q=np.array(state.drive.q);v=np.zeros(mm.size)
    g=package.direct.geometry(package.route.Route(),free_span,outward_shift=.12)
    center=np.array(next(r['center_m'] for r in c['package']['components'] if r['name']=='left_drum'))
    origin=center+g['pickup'];entry=center+g['guide_entry'];G=center+g['guide_center'];exit=center+g['guide_exit']
    radius=g['bend_radius_m'];arc=radius*g['wrap_angle_rad'];entry_length=np.linalg.norm(entry-origin)
    radial=(entry-G)/radius;tangent=np.array(g['incoming_direction']);Y=np.array([0.,1.,0.]);stretch=1+report['total_mass_kg']*9.81/mm.ea
    points=[]
    for length in a.w.reference_knots(mm,q[6])[1:]*stretch:
        if length<=entry_length:p=origin+length*tangent
        elif length<=entry_length+arc:
            angle=(length-entry_length)/radius;p=G+radius*(np.cos(angle)*radial+np.sin(angle)*tangent)
        else:p=exit+(length-entry_length-arc)*Y
        points.append(p)
    q[7:7+3*mm.cells]=np.array(points).ravel();hook=7+3*(mm.cells-1)
    anchor=q[hook:hook+3]+report['total_mass_kg']*9.81/100000*Y
    spring=a.e.Spring(a.e.Point('world',tuple(anchor)),a.e.Point('hook'),0.,100000.,100.)
    e=replace(e,base=replace(e.base,springs=(*e.base.springs,spring),dissipation=replace(e.base.dissipation,strain_viscosity=20.)))
    R=a.w.rotation(q[3:6])[0];shift=-(q[:3]+R@np.asarray(e.guide.center));q,e=frame.translate(mm,e,q,shift)
    state=replace(state,drive=replace(state.drive,q=tuple(q),v=tuple(v),mode='brake',isolated=True),modes=(2,0))
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    report.update(inventory=inventory,world_translation_m=shift.tolist())
    return c,m,e,state,fixed,report


def solve(m,e,state,fixed,budget_s=300.):
    mm=m.mechanical;q=np.array(state.drive.q);v=np.zeros(mm.size);params=compiled.parameters(mm)
    positions=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7,mm.swivel_index]
    scale=np.ones(len(positions));scale[-1]=1/.03
    warm=time.perf_counter();compiled.evaluate_raw(params,q,v,e(q,v)[0]);warm=time.perf_counter()-warm
    print(dict(warm_s=warm,coordinates=len(positions)),flush=True);began=time.perf_counter();calls=0;history=[]
    def force(z):
        nonlocal calls
        calls+=1
        if time.perf_counter()-began>budget_s:raise RuntimeError('Swivel static review budget')
        acc,M=compiled.evaluate_raw(params,z,v,e(z,v)[0]);return (M@acc)[positions]*scale
    origin=q.copy()
    def residual(x):
        z=origin.copy();z[positions]+=scale*x;return force(z)/1700
    answer=root(residual,np.zeros(len(positions)),tol=1e-11)
    q[positions]+=scale*answer.x
    # Explicit full-force finite-difference Jacobian: no constant-mass/yawless
    # tangent is reused. A smaller final residual is independently checked by
    # the actual constrained dynamics, including yaw acceleration and brake.
    for iteration in range(12):
        f=force(q);drive=replace(state.drive,q=tuple(q))
        y,rhs,_=a.d.interval(m,drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
        acceleration=float(max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count])))
        history.append(dict(iteration=iteration,scaled_force_residual_N=float(max(abs(f))),acceleration=acceleration))
        print(history[-1],flush=True)
        if max(abs(f))<=.001 and acceleration<=1e-4:break
        J=np.empty((len(positions),len(positions)));h=1e-7
        for j,index in enumerate(positions):
            zp=q.copy();zm=q.copy();zp[index]+=h*scale[j];zm[index]-=h*scale[j]
            J[:,j]=(force(zp)-force(zm))/(2*h)
        delta=np.linalg.solve(J,-f)
        for power in range(16):
            trial=q.copy();trial[positions]+=scale*delta*2.**(-power)
            if np.linalg.norm(force(trial))<np.linalg.norm(f):q=trial;break
        else:break
    f=force(q);drive=replace(state.drive,q=tuple(q));y,rhs,_=a.d.interval(m,drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
    acceleration=float(max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count])))
    brake=float(rhs.last_reactions.get('brake',float('inf')));hook=7+3*(mm.cells-1)
    receiver=e.base.springs[-1].evaluate(mm,q,v)[0][hook:hook+3]
    weight=(mm.dry_mass+mm.person_mass+mm.hook_mass+mm.density*mm.total_length)*9.81
    result=dict(force_residual_N=float(max(abs(f))),acceleration_max=acceleration,brake_reaction_Nm=brake,
        receiver_N=receiver,weight_error_N=abs(receiver[1]-weight),yaw_rad=q[mm.swivel_index],history=history,
        root_success=bool(answer.success),root_message=str(answer.message),calls=calls,warm_s=warm,solve_wall_s=time.perf_counter()-began)
    result['passed']=bool(max(abs(f))<=.001 and acceleration<=1e-4 and abs(brake)<=145 and abs(receiver[1]-weight)<=.002)
    return replace(state,drive=drive),result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cells',type=int,default=16);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh equilibrium output required')
    before=sources();result=dict(scope=__doc__,sources=before,completed=False,retention_qualified=False,dynamic_qualification=False)
    args.output.mkdir();(args.output/'protocol.json').write_text(artifact_json.dumps(dict(force_gate_N=.001,acceleration_gate=1e-4,weight_gate_N=.002,brake_capacity_Nm=145.,budget_after_warm_s=300.,sources=before)),encoding='utf-8')
    try:
        c,m,e,s,fixed,report=seed(args.cells);s,equilibrium=solve(m,e,s,fixed)
        result.update(completed=equilibrium['passed'],input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,equilibrium=equilibrium)
    except Exception as error:result['failure']=repr(error)
    result['sources_unchanged']=before==sources();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k in ('completed','failure','equilibrium','sources_unchanged')}),flush=True)
    raise SystemExit(0 if result['completed'] and result['sources_unchanged'] else 1)


if __name__=='__main__':main()
