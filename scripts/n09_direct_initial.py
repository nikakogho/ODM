"""Fresh direct-route supported equilibrium, not a launch/capture continuation.

Only carrier/person transverse translation and attitude have external supports.
Vertical body motion, all cable coordinates and guide spin remain free in the
subsequent dynamics. The planar initializer is checked in the full 3D RHS.
"""
from dataclasses import replace,asdict
from pathlib import Path
import hashlib,time,argparse
import numpy as np
from scipy.optimize import root
from experiments import variational_compiled as compiled
from scripts import n04_model as a,n09_direct_package as package,n09_direct_exit_route as direct,n09_single_layer_route as route,n09_equilibrium_frame as frame,artifact_json


def sources():
    modules=(package,direct,route,frame)
    paths=[Path(__file__).resolve(),*[Path(x.__file__).resolve() for x in modules],Path(__file__).with_name('n09_finite_redirect.py'),Path(__file__).with_name('n09_spool_route.py')]
    return {**a.source_manifest(),**{p.relative_to(a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def fixture(contact_cells=16,free_span=8.,*,free_cells=4,ea_N=250000.):
    began=time.perf_counter();c=package.reference(contact_cells,free_span,free_cells=free_cells,ea_N=ea_N);m,env,state,report=a.build(c);mm=m.mechanical
    q=np.asarray(state.drive.q).copy();v=np.zeros(mm.size);g=direct.geometry(route.Route(),free_span)
    center=np.array(next(row['center_m'] for row in c['package']['components'] if row['name']=='left_drum'))
    origin=center+g['pickup'];entry=center+g['guide_entry'];G=center+g['guide_center'];exit=center+g['guide_exit']
    Y=np.array([0.,1.,0.]);u=np.array(g['incoming_direction']);u-=Y*(u@Y);u/=np.linalg.norm(u)
    basis=np.column_stack((u,Y));normal=np.cross(u,Y)
    entry_length=np.linalg.norm(entry-origin);radius=g['bend_radius_m'];theta=g['wrap_angle_rad'];arc=radius*theta
    radial=(entry-G)/radius;tangent=np.asarray(g['incoming_direction'])
    stretch=1+report['total_mass_kg']*9.81/mm.ea
    points=[]
    for s in a.w.reference_knots(mm,q[6])[1:]*stretch:
        if s<=entry_length:p=origin+s*tangent
        elif s<=entry_length+arc:
            angle=(s-entry_length)/radius;p=G+radius*(np.cos(angle)*radial+np.sin(angle)*tangent)
        else:p=exit+(s-entry_length-arc)*Y
        points.append(p)
    q[7:7+3*mm.cells]=np.array(points).ravel()
    hook=7+3*(mm.cells-1);anchor=q[hook:hook+3]+report['total_mass_kg']*9.81/100000.*Y
    receiver=a.e.Spring(a.e.Point('world',tuple(anchor)),a.e.Point('hook'),0.,100000.,100.)
    env=replace(env,base=replace(env.base,springs=(*env.base.springs,receiver),dissipation=replace(env.base.dissipation,strain_viscosity=20.)))
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    # A linear map makes the initializer independent of the world orientation
    # of the guide plane. No projected dynamics or planar force law is used.
    B=np.zeros((mm.size,2+2*mm.cells));B[1,0]=1.;B[mm.size-7,1]=1.
    for i in range(mm.cells):B[7+3*i:10+3*i,2+2*i:4+2*i]=basis
    params=compiled.parameters(mm);calls=0
    def balance(x):
        nonlocal calls
        calls+=1
        if time.perf_counter()-began>300:raise RuntimeError('Direct equilibrium setup review budget')
        trial=q+B@x;force=env(trial,v)[0];acc,M=compiled.evaluate_raw(params,trial,v,force)
        return B.T@(M@acc)
    sol=root(lambda x:balance(x)/1700.,np.zeros(B.shape[1]),tol=1e-12)
    residual=float(max(abs(balance(sol.x))));q+=B@sol.x
    if residual>.001:raise RuntimeError(f'Direct equilibrium unresolved: {residual} N; {sol.message}')
    # The root solver stops on coordinate increments. Tiny contact-element
    # masses also require a force/acceleration check; correct the remaining
    # static residual using the existing held tangent, not a looser gate.
    from scripts import n09_held_tangent as held
    correction_history=[]
    for _ in range(3):
        state=replace(state,drive=replace(state.drive,q=tuple(q),v=tuple(v),mode='both',isolated=True),modes=(0,0))
        f=env(q,v)[0];acc,M=compiled.evaluate_raw(params,q,v,f);r=B.T@(M@acc)
        correction_history.append(float(max(abs(r))))
        if max(abs(r))<1e-10:break
        active,K,_=held.mechanical_blocks(m,env,state.drive,fixed,guide_derivative='local')
        restricted=B[active];D=restricted.T@M[np.ix_(active,active)]@K@restricted
        q+=B@np.linalg.solve(D,-r)
    # Fine contact elements amplify roundoff in absolute world coordinates.
    # Translate the ENTIRE system, including fixed world spring endpoints,
    # into a guide-centred frame; this is not a geometry/design change.
    R=a.w.rotation(q[3:6])[0]
    shift=-(q[:3]+R@(np.asarray(env.guide.center)+np.asarray(mm.carriage_slope)*(q[6]-mm.carriage_reference_length)))
    q,env=frame.translate(mm,env,q,shift);receiver=env.base.springs[-1];anchor+=shift
    positions=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7]
    spatial_corrections=[]
    for iteration in range(13):
        drive=replace(state.drive,q=tuple(q),v=tuple(v),mode='both',isolated=True)
        y,rhs,_=a.d.interval(m,drive,environment=env,fixed=fixed,isolated=True,clutch_capacity=120.,brake_capacity=145.)
        n=rhs.coordinate_count;acceleration=float(max(abs(rhs(y)[n:2*n])))
        spatial_corrections.append(acceleration)
        if acceleration<=1e-4:break
        if iteration==12:raise RuntimeError(f'Guide-centred full 3D equilibrium unresolved: {acceleration}')
        force=env(q,v)[0];acc,M=compiled.evaluate_raw(params,q,v,force);r=(M@acc)[positions]
        active,K,_=held.mechanical_blocks(m,env,drive,fixed,guide_derivative='local')
        force_tangent=M[np.ix_(active,active)]@K;indices=[list(active).index(i) for i in positions]
        q[positions]+=np.linalg.solve(force_tangent[np.ix_(indices,indices)],-r)
    force=env(q,v)[0];acc,M=compiled.evaluate_raw(params,q,v,force)
    residual=float(max(abs(B.T@(M@acc))))
    if residual>.001:raise RuntimeError(f'Corrected static force residual: {residual} N')
    state=replace(state,drive=replace(state.drive,q=tuple(q),v=tuple(v),mode='both',isolated=True),modes=(0,0))
    selected=a.h.select(m,state.drive,(120.,145.),known_zero=(0,1),environment=env,fixed=fixed)
    if selected!=(0,0):raise RuntimeError('Actual holding ports cannot support direct route')
    force=receiver.evaluate(mm,q,v)[0][hook:hook+3];weight_error=abs(force[1]-report['total_mass_kg']*9.81)
    if weight_error>.002:raise RuntimeError(f'Receiver/weight mismatch: {weight_error} N')
    origin_state,rhs,_=a.d.interval(m,state.drive,environment=env,fixed=fixed,isolated=True,clutch_capacity=120.,brake_capacity=145.)
    derivative=rhs(origin_state);acceleration=float(max(abs(derivative[rhs.coordinate_count:2*rhs.coordinate_count])))
    if acceleration>1e-4:raise RuntimeError(f'Unresolved full 3D acceleration: {acceleration}')
    report.update(equilibrium_force_residual_N=residual,receiver_force_vector_N=force.tolist(),receiver_weight_residual_N=weight_error,
        initial_unlocked_acceleration_max=acceleration,root_calls=calls,wall_s=time.perf_counter()-began,
        initializer_plane_basis=basis.tolist(),initializer_plane_normal=normal.tolist(),receiver_anchor_m=anchor.tolist(),correction_force_residuals_N=correction_history,
        world_translation_m=shift.tolist(),spatial_correction_accelerations_m_s2=spatial_corrections,scope=__doc__)
    return c,m,env,state,fixed,report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--cells',type=int,default=16);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    before=sources()
    try:
        c,m,e,s,fixed,report=fixture(args.cells)
        result=dict(completed=True,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report)
    except Exception as error:result=dict(completed=False,failure=repr(error))
    result.update(sources=before,sources_unchanged=before==sources())
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(result.get('report',{k:v for k,v in result.items() if k!='sources'}),flush=True)
    raise SystemExit(0 if result['completed'] and result['sources_unchanged'] else 1)
