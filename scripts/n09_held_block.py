"""Guarded physical-block Jacobian with one-way environment-heat row omitted.

The physical RHS and independent heat quadrature are unchanged. This is an
inexact Newton Jacobian, not a replacement ODE or removal of physical heat.
Only isolated, fixed-attitude, held-material guide cases are admitted.
"""
import numpy as np
from scripts import n09_held_tangent as tangent,n09_rolling_guide as rolling


def evaluate(m,env,state,fixed,prepared,dump_active,before_contact=None):
    if not state.isolated or type(env) is not rolling.Environment or not tangent.applicable(m,env,state,fixed):raise ValueError('Isolated held-guide block derivative scope')
    active,K,C=tangent.mechanical_blocks(m,env,state,fixed,prepared,before_contact=before_contact,guide_derivative='local')
    n=len(active);J=np.zeros((2*n+13,2*n+13));J[:n,n:2*n]=np.eye(n)
    J[n:2*n,:n]=K;J[n:2*n,n:2*n]=C;J[n:2*n,2*n]=prepared.current_column
    g=m.electrical.gear;c=g.circuit;motor=n+list(active).index(m.mechanical.size-2);i,bus=state.circuit[:2];wm=state.v[-2]
    J[2*n,motor]=-c.kt/c.inductance;J[2*n,2*n]=-(c.motor_resistance+c.snubber_resistance)/c.inductance
    if dump_active:J[2*n+1,2*n+1]=-1/(c.dump_resistance*c.bus_capacity)
    J[2*n+3,2*n]=2*c.motor_resistance*i;J[2*n+3,motor]=2*c.viscous*wm
    if dump_active:J[2*n+6,2*n+1]=2*bus/c.dump_resistance
    J[2*n+7,2*n]=2*c.snubber_resistance*i;J[2*n+8,motor]=2*g.mesh_damping*wm/g.ratio**2
    # Environment heat is accumulated but does not feed the physical state.
    # Its row is intentionally omitted ONLY from this Newton approximation.
    return J
