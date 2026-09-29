"""Fresh guided vertical fixture with fixed strap rest lengths and full weight.

Ideal guides constrain transverse position and attitude, not vertical motion.
Their reactions are external support, not a free-suspension stability result.
"""
from dataclasses import replace
import numpy as np
from scipy.optimize import root
from scripts import n04_model as a


def reference():
    config=a.reference();config['gravity_m_s2']=[0.,-9.81,0.];config['cable']['ea_N']=250000.
    return dict(schema='n05-supported-v1',input=config,receiver_stiffness_N_m=100000.,receiver_damping_N_s_m=100.,
        receiver_height_m=8.10,clutch_capacity_Nm=120.,brake_capacity_Nm=145.,
        support='Ideal zero-work vertical guide on carrier, rigid person and transverse cable nodes; finite receiver spring',
        person_target_travel_m=.5)


def initial(config=None,backend='compiled'):
    c=reference() if config is None else config
    if set(c)!=set(reference()) or c['schema']!='n05-supported-v1':raise ValueError('Exact supported scenario contract')
    for name in ('receiver_stiffness_N_m','receiver_height_m','clutch_capacity_Nm','brake_capacity_Nm','person_target_travel_m'):
        a.mp.positive_mass(c[name])
    if c['receiver_damping_N_s_m']<0:raise ValueError('Passive receiver')
    m,env,state,report=a.build(c['input'],backend);mm=m.mechanical;q=np.asarray(state.drive.q).copy();v=np.asarray(state.drive.v).copy()
    anchor=np.array(c['input']['outlet_assembly_m']);anchor[1]=c['receiver_height_m']
    receiver=a.e.Spring(a.e.Point('world',tuple(anchor)),a.e.Point('hook'),0.,c['receiver_stiffness_N_m'],c['receiver_damping_N_s_m'])
    env=replace(env,springs=(*env.springs,receiver))
    fixed=(0,2,3,4,5,*[7+3*i+j for i in range(mm.cells) for j in (0,2)],mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    free_y=np.array([1,*[8+3*i for i in range(mm.cells)],mm.size-7])
    def balance(values):
        trial=q.copy();trial[free_y]=values;forces=env(trial,v)[0]
        for i in free_y:
            probe=trial.astype(complex);probe[i]+=1j*1e-25;forces[i]-=a.w.potential(mm,probe).imag/1e-25
        return forces[free_y]
    solve=root(balance,q[free_y],tol=1e-10)
    residual=float(np.max(abs(balance(solve.x))))
    if not solve.success or residual>1e-5:raise ValueError(f'No admissible fresh supported equilibrium: {solve.message}; force residual={residual}')
    q[free_y]=solve.x
    state=a.h.State(replace(state.drive,q=tuple(q),v=tuple(v),mode='both'),modes=(0,0))
    # This checks the actual constrained equations, not just a continuum estimate.
    caps=(c['clutch_capacity_Nm'],c['brake_capacity_Nm'])
    chosen=a.h.select(m,state.drive,caps,known_zero=(0,1),environment=env,fixed=fixed)
    if chosen!=(0,0):raise ValueError('Initial brake/clutch capacities cannot hold the configured load')
    report.update(equilibrium_force_residual_N=residual,support_fixed_indices=fixed,
        receiver_anchor_m=anchor.tolist(),scope=c['support'],initial_person_y_m=float(q[mm.size-7]),
        vertical_free_indices=free_y.tolist(),person_target_travel_m=c['person_target_travel_m'])
    return m,env,state,fixed,report
