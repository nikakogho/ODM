"""Exact mechanical tangent for the explicitly held, fixed-attitude fixture.

Not applicable to paying cable or free body rotations. The explicitly owned
rolling-guide port is supported using a local force-only numerical derivative.
The physical RHS remains owned by variational_electrical; this supplies only
the q/v blocks of its solver Jacobian in a guarded constant-mass regime.
"""
import numpy as np
from experiments import variational_winding as w,variational_ports as ports,variational_environment as e
from scripts import n09_rolling_guide as rolling


def applicable(m,env,state,fixed):
    mm=m.mechanical
    base=env.base if type(env) is rolling.Environment else env
    rotations={3,4,5,*range(mm.size-5,mm.size-2)}
    return (state.mode=='both' and mm.person_mass>0 and mm.lower_mass==0 and not mm.swivel_mass
        and rotations.issubset(fixed) and type(base) is e.Environment
        and base.dissipation.air_density==0 and vars(base.bending)==vars(e.bending.Parameters())
        and vars(base.self_contact)==vars(e.self_contact.Parameters()))


def load_tangent(edge,dv,elastic_slope,elastic_load,damping,active=True,clip=None):
    """Derivative of (elastic load + damping * axial speed) times direction."""
    length=np.linalg.norm(edge)
    if length<1e-12:raise ValueError('Regular nonzero axial element required')
    n=edge/length;P=np.eye(3)-np.outer(n,n)
    load=elastic_load+damping*(n@dv)
    if not active or (clip=='tension' and load<=0) or (clip=='compression' and load>=0):return np.zeros((3,3)),np.zeros((3,3))
    return np.outer(n,elastic_slope*n+damping/length*(P@dv))+load/length*P,damping*np.outer(n,n)


class Prepared:
    def __init__(self,m,env,state,fixed):
        if not applicable(m,env,state,fixed):raise ValueError('Held tangent scope is not satisfied')
        self.m=m;self.env=env;self.fixed=fixed;mm=m.mechanical
        self.system=ports.Sticking(mm,np.asarray(state.q),np.asarray(state.v),clutch=True,brake=True,fixed=fixed)
        self.held=tuple(sorted((*fixed,6,mm.size-1)));self.values=np.asarray(state.q)[list(self.held)].copy()
        active=self.system.active;M=w.mass(mm,np.asarray(state.q))[np.ix_(active,active)];self.inverse=np.linalg.inv(M)
        f=np.zeros(mm.size);f[-2]=m.electrical.gear.circuit.kt;self.current_column=self.inverse@f[active]

    def check(self,m,env,state,fixed):
        if m!=self.m or env!=self.env or fixed!=self.fixed or not np.array_equal(np.asarray(state.q)[list(self.held)],self.values):raise ValueError('Prepared held-mass contract changed')


def mechanical_blocks(m,env,state,fixed,prepared=None,before_contact=None,guide_derivative='finite'):
    if not applicable(m,env,state,fixed):raise ValueError('Held tangent scope is not satisfied')
    if guide_derivative not in ('finite','local'):raise ValueError('Explicit guide derivative')
    mm=m.mechanical;q=np.asarray(state.q);v=np.asarray(state.v)
    prepared=Prepared(m,env,state,fixed) if prepared is None else prepared;prepared.check(m,env,state,fixed)
    active=prepared.system.active;K=np.zeros((mm.size,mm.size));C=np.zeros_like(K)
    base=env.base if type(env) is rolling.Environment else env
    _,_,_,points,maps=w.kinematics(mm,q);eta=base.dissipation.strain_viscosity
    def add(B,k,c):
        nonlocal K,C
        K-=B.T@k@B;C-=B.T@c@B
    for i in range(mm.cells):
        h,_,_=w.reference_element(mm,q[6],i)
        edge=points[i+1]-points[i];B=maps[i+1]-maps[i];length=np.linalg.norm(edge)
        k,c=load_tangent(edge,B@v,mm.ea/h,mm.ea*(length/h-1),eta/h,active=length>h,clip='tension')
        add(B,k,c)
    for spring in base.springs:
        pa,ja=e.point(mm,q,spring.a);pb,jb=e.point(mm,q,spring.b);B=jb-ja;edge=pb-pa
        if spring.rest==0 and spring.mode=='both':k=spring.stiffness*np.eye(3);c=spring.damping*np.eye(3)
        else:
            extension=np.linalg.norm(edge)-spring.rest
            on=spring.mode=='both' or (extension>0 if spring.mode=='tension' else extension<0)
            k,c=load_tangent(edge,B@v,spring.stiffness,spring.stiffness*extension,spring.damping,active=on,clip=spring.mode)
        add(B,k,c)
    if type(env) is rolling.Environment and guide_derivative=='local':
        from scripts import n09_rolling_tangent as local
        if before_contact is not None:before_contact()
        extraK,extraC=local.evaluate(m,env,state,fixed);K+=extraK;C+=extraC
    elif type(env) is rolling.Environment:
        # Differentiate only the inexpensive local force port; the cable
        # tangent and constant consistent-mass solve remain analytic/exact.
        def port(qv,vv):
            if before_contact is not None:before_contact()
            return rolling.evaluate(mm,qv,vv,env.guide,env.order)[0]
        for i in active:
            h=1e-7*max(1.,abs(q[i]));dq=np.zeros(mm.size);dq[i]=h
            K[:,i]+=(port(q+dq,v)-port(q-dq,v))/(2*h)
            h=1e-7*max(1.,abs(v[i]));dv=np.zeros(mm.size);dv[i]=h
            C[:,i]+=(port(q,v+dv)-port(q,v-dv))/(2*h)
    gear=m.electrical.gear
    # The output rotor is held; motor phase and damping remain physical.
    K[-2,-2]-=gear.mesh_stiffness/gear.ratio**2
    C[-2,-2]-=gear.mesh_damping/gear.ratio**2+gear.circuit.viscous
    return active,prepared.inverse@K[np.ix_(active,active)],prepared.inverse@C[np.ix_(active,active)]
