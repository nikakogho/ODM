"""Structured Jacobian of the same fixed-material free-pose equations.

Analytic cable branches plus cheap environment derivatives. Inertia derivatives
only involve body attitudes and incident/rotor velocities when material is held.
The physical ODE is never replaced by this derivative-only decomposition.
"""
from dataclasses import replace
import numpy as np
from experiments import variational_compiled as compiled,variational_ports as ports
from scripts import n04_model as a,n09_free_pose_cable_tangent as cable,n09_rolling_guide as rolling,physical_increment_jacobian as numerical


class Derivative:
    def __init__(self,m,env,state,fixed,capacities):
        if not cable.applicable(m,env,state,fixed) or not state.isolated:raise ValueError('Isolated fixed-material derivative scope')
        self.m=m;self.env=env;self.fixed=fixed;mm=m.mechanical
        base=env.base if type(env) is rolling.Environment else env
        no_visc=replace(base,dissipation=replace(base.dissipation,strain_viscosity=0.))
        self.other=replace(env,base=no_visc) if type(env) is rolling.Environment else no_visc
        self.system=ports.Sticking(mm,np.array(state.q),np.array(state.v),brake=True,clutch=state.mode=='both',fixed=fixed)
        self.active=self.system.active;self.n=len(self.active)
        # Zero EA is used ONLY to evaluate the inertial/gravity remainder of
        # the solver Jacobian. It is never a physical Model or RHS parameter.
        self.inertial_parameters=compiled.parameters(mm)._replace(ea=0.)
        self.origin,self.physical,self.finish=a.d.interval(m,state,environment=env,fixed=fixed,isolated=True,
            clutch_capacity=capacities[0],brake_capacity=capacities[1],_event_probe=True)
        self.position_dependencies=set(range(3,6))
        self.velocity_dependencies=set(range(6))|set(range(7,10))|{mm.size-2,mm.size-1}
        if mm.person_mass:
            self.position_dependencies.update(range(mm.size-5,mm.size-2));self.velocity_dependencies.update(range(mm.size-5,mm.size-2))
        if mm.guide_axial_inertia:self.velocity_dependencies.add(mm.guide_index)

    def inertia(self,q,v):
        acceleration,M=compiled.evaluate_raw(self.inertial_parameters,q,v,np.zeros(self.m.mechanical.size))
        return (M@acceleration)[self.active],M[np.ix_(self.active,self.active)]

    def force(self,q,v,current):
        f=self.other(q,v)[0];g=self.m.electrical.gear;c=g.circuit
        mesh=g.mesh_stiffness*(q[-2]/g.ratio-q[-1])+g.mesh_damping*(v[-2]/g.ratio-v[-1])
        f[-2]+=c.kt*current-mesh/g.ratio-c.viscous*v[-2];f[-1]+=mesh-g.output_viscous*v[-1]
        return f[self.active]

    def evaluate(self,t,z,origin,step=1e-6,before_call=None,before_rate=None):
        if not np.array_equal(origin,self.origin):raise ValueError('Exact interval origin required')
        d=self.finish(origin+z,t,check=False);q=np.asarray(d.q);v=np.asarray(d.v);n=self.n;active=self.active
        def inertial(q,v):
            if before_call is not None:before_call(t)
            return self.inertia(q,v)
        def force(q,v):
            if before_rate is not None:before_rate(t)
            return self.force(q,v,d.circuit[0])
        def rates(time,x):
            if before_rate is not None:before_rate(time)
            return self.physical(origin+x,_rates_only=True)
        J=numerical.evaluate(rates,t,z,origin,step)
        F,K,C=cable.blocks(self.m,self.env,q,v);K=K[np.ix_(active,active)].copy();C=C[np.ix_(active,active)].copy()
        I,M=inertial(q,v);acceleration=np.linalg.solve(M,I+force(q,v)+F[active])
        for j,index in enumerate(active):
            h=step*max(1.,abs(q[index]));delta=np.zeros_like(q);delta[index]=h
            K[:,j]+=(force(q+delta,v)-force(q-delta,v))/(2*h)
            if index in self.position_dependencies:
                ip,mp=inertial(q+delta,v);im,mm=inertial(q-delta,v)
                K[:,j]+=(ip-im-(mp-mm)@acceleration)/(2*h)
            h=step*max(1.,abs(v[index]));delta[index]=h
            C[:,j]+=(force(q,v+delta)-force(q,v-delta))/(2*h)
            if index in self.velocity_dependencies:
                ip,_=inertial(q,v+delta);im,_=inertial(q,v-delta)
                C[:,j]+=(ip-im)/(2*h)
        J[n:2*n,:n]=np.linalg.solve(M,K);J[n:2*n,n:2*n]=np.linalg.solve(M,C)
        current=np.zeros(n);current[list(active).index(self.m.mechanical.size-2)]=self.m.electrical.gear.circuit.kt
        J[n:2*n,2*n]=np.linalg.solve(M,current)
        return J
