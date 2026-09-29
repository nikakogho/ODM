"""Held-material, fixed-attitude derivative with a disconnected free gear.

Reuses the checked held-cable/contact force blocks, then restores the actual
free output-gear coordinate and linear mesh cross terms. Physical RHS unchanged.
Not a backlash law, free-attitude approximation or brake holding qualification.
"""
from dataclasses import replace
import numpy as np
from scripts import n09_held_tangent as held,n09_rolling_guide as rolling


def surrogate(state,gear_angle=None):
    q=np.array(state.q);v=np.array(state.v);v[-1]=0.
    if gear_angle is not None:q[-1]=gear_angle
    return replace(state,q=tuple(q),v=tuple(v),mode='both')


def applicable(m,env,state,fixed):
    return state.mode=='brake' and state.isolated and type(env) is rolling.Environment and held.applicable(m,env,surrogate(state),fixed)


class Prepared:
    def __init__(self,m,env,state,fixed):
        if not applicable(m,env,state,fixed):raise ValueError('Isolated brake-only fixed-attitude scope required')
        self.m=m;self.env=env;self.fixed=fixed;self.gear_angle=state.q[-1]
        self.held=held.Prepared(m,env,surrogate(state),fixed)
        mm=m.mechanical;system=held.ports.Sticking(mm,np.array(state.q),np.array(state.v),brake=True,clutch=False,fixed=fixed)
        self.active=system.active;self.M=held.w.mass(mm,np.array(state.q))[np.ix_(self.active,self.active)];self.inverse=np.linalg.inv(self.M)
        self.smallM=held.w.mass(mm,np.array(state.q))[np.ix_(self.held.system.active,self.held.system.active)]
        self.indices=[list(self.active).index(i) for i in self.held.system.active]
        current=np.zeros(len(self.active));current[list(self.active).index(mm.size-2)]=m.electrical.gear.circuit.kt
        self.current_column=self.inverse@current

    def evaluate(self,m,env,state,fixed,dump_active,before_contact=None):
        if not applicable(m,env,state,fixed) or m!=self.m or env!=self.env or fixed!=self.fixed:raise ValueError('Brake-only derivative contract changed')
        # Gear phase is cyclic in the mass/environment and the present linear
        # mesh Hessian is phase-independent. The physical state is not changed.
        fake=surrogate(state,self.gear_angle)
        _,smallK,smallC=held.mechanical_blocks(m,env,fake,fixed,self.held,before_contact=before_contact,guide_derivative='local')
        n=len(self.active);K=np.zeros((n,n));C=np.zeros_like(K);ix=np.ix_(self.indices,self.indices)
        K[ix]=self.smallM@smallK;C[ix]=self.smallM@smallC
        g=m.electrical.gear;c=g.circuit;motor=list(self.active).index(m.mechanical.size-2);gear=list(self.active).index(m.mechanical.size-1)
        K[motor,gear]=K[gear,motor]=g.mesh_stiffness/g.ratio;K[gear,gear]=-g.mesh_stiffness
        C[motor,gear]=C[gear,motor]=g.mesh_damping/g.ratio;C[gear,gear]=-g.mesh_damping-g.output_viscous
        J=np.zeros((2*n+13,2*n+13));J[:n,n:2*n]=np.eye(n);J[n:2*n,:n]=self.inverse@K;J[n:2*n,n:2*n]=self.inverse@C;J[n:2*n,2*n]=self.current_column
        i,bus=state.circuit[:2];wm=state.v[-2];wg=state.v[-1];rate=wm/g.ratio-wg
        J[2*n,n+motor]=-c.kt/c.inductance;J[2*n,2*n]=-(c.motor_resistance+c.snubber_resistance)/c.inductance
        if dump_active:J[2*n+1,2*n+1]=-1/(c.dump_resistance*c.bus_capacity)
        J[2*n+3,2*n]=2*c.motor_resistance*i;J[2*n+3,n+motor]=2*c.viscous*wm
        if dump_active:J[2*n+6,2*n+1]=2*bus/c.dump_resistance
        J[2*n+7,2*n]=2*c.snubber_resistance*i;J[2*n+8,n+motor]=2*g.mesh_damping*rate/g.ratio
        J[2*n+8,n+gear]=-2*g.mesh_damping*rate;J[2*n+9,n+gear]=2*g.output_viscous*wg
        # One-way environment heat row omitted only from the Newton matrix,
        # as in the existing held-local block. Independent heat ledger remains.
        return J
