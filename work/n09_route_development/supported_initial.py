"""Fresh routed equilibrium with real straps and finite receiver.

Initialization prototype using the same physical model, not another dynamics
solver. Carrier/person vertical motion and all cable coordinates remain free.
Body transverse/attitude guides are explicit external supports.
"""
import hashlib,time
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scipy.optimize import root
from experiments import variational_compiled as compiled
from scripts import artifact_json
from work.n09_route_development import rolling_probe as rolling
a=rolling.a


def sources():return {**rolling.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def fixture(local_cells=16,open_frame=False):
    start=time.perf_counter();c,_,_,seed,_,_=rolling.fixture(local_cells)
    frame_report=None
    if open_frame:
        from scripts.n09_open_frame import apply
        c,frame_report=apply(c)
    c['gravity_m_s2']=[0.,-9.81,0.]
    m,env,s,report=a.build(c);mm=m.mechanical;q=np.asarray(s.drive.q).copy();v=np.zeros(mm.size)
    # Retain world cable seed geometry while rebuilding body principal frames
    # from the actual selected inventory; do not copy an old carrier attitude.
    q[7:7+3*mm.cells]=seed.drive.q[7:7+3*mm.cells]
    hook=7+3*(mm.cells-1);anchor=q[hook:hook+3]+[0.,report['total_mass_kg']*9.81/100000.,0.]
    receiver=a.e.Spring(a.e.Point('world',tuple(anchor)),a.e.Point('hook'),0.,100000.,100.)
    env=replace(env,base=replace(env.base,springs=(*env.base.springs,receiver),dissipation=replace(env.base.dissipation,strain_viscosity=20.)))
    indices=np.array([1,mm.size-7,*[7+3*i+j for i in range(mm.cells) for j in (0,1)]])
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    params=compiled.parameters(mm);calls=0
    def balance(x):
        nonlocal calls
        calls+=1
        if time.perf_counter()-start>300:raise RuntimeError('Routed supported initialization review budget')
        trial=q.copy();trial[indices]=x;f=env(trial,v)[0]
        acc,M=compiled.evaluate_raw(params,trial,v,f)
        return (M@acc)[indices]
    sol=root(lambda x:balance(x)/1600.,q[indices],tol=1e-10)
    residual=float(max(abs(balance(sol.x))));q[indices]=sol.x
    if residual>.001:raise RuntimeError(f'Unresolved routed equilibrium: {residual} N; {sol.message}')
    s=replace(s,drive=replace(s.drive,q=tuple(q),v=tuple(v),mode='both',isolated=True),modes=(0,0))
    chosen=a.h.select(m,s.drive,(120.,145.),known_zero=(0,1),environment=env,fixed=fixed)
    if chosen!=(0,0):raise RuntimeError('Actual holding ports cannot support routed equilibrium')
    force=receiver.evaluate(mm,q,v)[0][hook:hook+3]
    force_balance=abs(force[1]-report['total_mass_kg']*9.81)
    if force_balance>.002:raise RuntimeError(f'Global vertical receiver/weight mismatch: {force_balance}')
    # Verify all unlocked acceleration coordinates, including out of plane.
    origin,rhs,_=a.d.interval(m,s.drive,environment=env,fixed=fixed,isolated=True,clutch_capacity=120.,brake_capacity=145.)
    derivative=rhs(origin);acceleration=float(max(abs(derivative[rhs.coordinate_count:2*rhs.coordinate_count])))
    report.update(equilibrium_force_residual_N=residual,receiver_force_vector_N=force.tolist(),receiver_weight_residual_N=force_balance,
        initial_unlocked_acceleration_max=acceleration,root_calls=calls,wall_s=time.perf_counter()-start,
        scope=__doc__,receiver_anchor_m=anchor.tolist(),open_frame=frame_report)
    return c,m,env,s,fixed,report


if __name__=='__main__':
    out=Path('work/n09-routed-supported-initial16-v1')
    if out.exists():raise ValueError('Fresh output required')
    source=sources()
    try:
        c,m,e,s,fixed,report=fixture()
        result=dict(completed=True,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,sources=source)
    except Exception as error:result=dict(completed=False,failure=repr(error),sources=source)
    result['sources_unchanged']=source==sources()
    out.mkdir(parents=True);(out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(result.get('report',result),flush=True)
