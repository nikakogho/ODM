"""Candidate force-only Newton matrix for supported, brake-held finite yaw.

Physical evolution stays in the full variational RHS. Only the Newton matrix
uses a force derivative and analytic yaw metric derivatives. No constant-mass
assumption is applied to yaw. Explicit opt-in investigation, not default.
"""
from contextlib import contextmanager
import numpy as np
from numba import njit
from experiments import variational_compiled as compiled,variational_winding as w,variational_ports as ports
from scripts import n09_swivel_body as swivel,n09_rolling_guide as rolling


@njit(cache=False)
def conservative(mm,q):
    force=np.zeros(mm.size);R,_=w.rotation(q[3:6]);gravity=np.asarray(mm.gravity)
    point=q[:3]+R@w.outlet_local(mm,q[6]);force[:3]=(mm.dry_mass+mm.density*(mm.total_length-q[6]))*gravity
    for i in range(mm.cells):
        start=7+3*i;end=q[start:start+3];h,_,_=w.reference_element(mm,q[6],i);edge=end-point;length=np.sqrt(edge@edge)
        load=np.zeros(3)
        if length>h:load=mm.ea*(length/h-1)*edge/length
        force[start:start+3]+=-load+.5*mm.density*h*gravity
        if i:force[start-3:start]+=load+.5*mm.density*h*gravity
        else:force[:3]+=load+.5*mm.density*h*gravity
        point=end
    force[7+3*(mm.cells-1):10+3*(mm.cells-1)]+=mm.hook_mass*gravity
    force[mm.size-8:mm.size-5]+=mm.person_mass*gravity
    _,arm=swivel.local_point(mm,q,mm.swivel_center)
    force[mm.swivel_index]=mm.swivel_mass*gravity@(R@arm)
    return force


class Prepared:
    def __init__(self,m,env,state,fixed):
        mm=m.mechanical
        expected=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
        if (not mm.swivel_mass or not mm.person_mass or mm.lower_mass or tuple(fixed)!=expected or
            state.mode!='brake' or not state.isolated or type(env) is not rolling.Environment):raise ValueError('Explicit supported, isolated, brake-held swivel required')
        self.m=m;self.env=env;self.fixed=fixed;self.mm=mm;self.params=compiled.parameters(mm)
        self.system=ports.Sticking(mm,np.array(state.q),np.array(state.v),brake=True,fixed=fixed)
        self.active=self.system.active;self.yaw=list(self.active).index(mm.swivel_index);self.vertical=list(self.active).index(1)
        self.held=np.array([i for i in range(mm.size) if i not in self.active]);self.values=np.array(state.q)[self.held]
        self.force_evaluations=0;self.jacobian_evaluations=0

    def force(self,q,v,current):
        self.force_evaluations+=1
        force=conservative(self.params,q)+self.env(q,v)[0]
        g=self.m.electrical.gear;c=g.circuit
        mesh=g.mesh_stiffness*(q[-2]/g.ratio-q[-1])+g.mesh_damping*(v[-2]/g.ratio-v[-1])
        force[-2]+=c.kt*current-mesh/g.ratio-c.viscous*v[-2];force[-1]+=mesh-g.output_viscous*v[-1]
        return force[self.active]

    def metric(self,q):
        mm=self.mm;M=compiled.mass(self.params,q)[np.ix_(self.active,self.active)]
        R,_=w.rotation(q[3:6]);_,yaw=swivel.local_point(mm,q,mm.swivel_center);axis=np.array(mm.swivel_axis)
        bprime=mm.swivel_mass*(R@np.cross(axis,yaw))[1];bsecond=-mm.swivel_mass*(R@yaw)[1]
        D=np.zeros_like(M);DD=np.zeros_like(M);D[self.vertical,self.yaw]=D[self.yaw,self.vertical]=bprime
        DD[self.vertical,self.yaw]=DD[self.yaw,self.vertical]=bsecond
        return M,D,DD

    def response(self,q,v,current):
        M,D,_=self.metric(q);u=v[self.active];G=-D@u*u[self.yaw];G[self.yaw]+=.5*u@D@u
        return np.linalg.solve(M,self.force(q,v,current)+G)

    def evaluate(self,state,dump_active,before_force=None):
        self.jacobian_evaluations+=1
        q=np.array(state.q);v=np.array(state.v);active=self.active;n=len(active)
        if not np.array_equal(q[self.held],self.values) or np.any(v[self.held]):raise ValueError('Held state changed')
        def force(q,v):
            if before_force:before_force()
            return self.force(q,v,state.circuit[0])
        M,D,DD=self.metric(q);u=v[active];f=force(q,v);G=-D@u*u[self.yaw];G[self.yaw]+=.5*u@D@u
        acc=np.linalg.solve(M,f+G);K=np.empty((n,n));C=np.empty((n,n))
        for j,index in enumerate(active):
            h=1e-7*max(1.,abs(q[index]));plus=q.copy();minus=q.copy();plus[index]+=h;minus[index]-=h
            K[:,j]=(force(plus,v)-force(minus,v))/(2*h)
            h=1e-6*max(1.,abs(v[index]));plus=v.copy();minus=v.copy();plus[index]+=h;minus[index]-=h
            C[:,j]=(force(q,plus)-force(q,minus))/(2*h)
        gy=-DD@u*u[self.yaw];gy[self.yaw]+=.5*u@DD@u;K[:,self.yaw]+=gy-D@acc
        ey=np.zeros(n);ey[self.yaw]=1.;du=D@u;C+=np.outer(ey,du)-np.outer(du,ey)-u[self.yaw]*D
        J=np.zeros((2*n+13,2*n+13));J[:n,n:2*n]=np.eye(n);J[n:2*n,:n]=np.linalg.solve(M,K);J[n:2*n,n:2*n]=np.linalg.solve(M,C)
        g=self.m.electrical.gear;c=g.circuit;motor=list(active).index(self.mm.size-2);gear=list(active).index(self.mm.size-1)
        column=np.zeros(n);column[motor]=c.kt;J[n:2*n,2*n]=np.linalg.solve(M,column)
        i,bus=state.circuit[:2];rate=v[-2]/g.ratio-v[-1]
        J[2*n,n+motor]=-c.kt/c.inductance;J[2*n,2*n]=-(c.motor_resistance+c.snubber_resistance)/c.inductance
        if dump_active:J[2*n+1,2*n+1]=-1/(c.dump_resistance*c.bus_capacity)
        J[2*n+3,2*n]=2*c.motor_resistance*i;J[2*n+3,n+motor]=2*c.viscous*v[-2]
        if dump_active:J[2*n+6,2*n+1]=2*bus/c.dump_resistance
        J[2*n+7,2*n]=2*c.snubber_resistance*i;J[2*n+8,n+motor]=2*g.mesh_damping*rate/g.ratio
        J[2*n+8,n+gear]=-2*g.mesh_damping*rate;J[2*n+9,n+gear]=2*g.output_viscous*v[-1]
        return J


@contextmanager
def installed(m,e,state,fixed):
    """Scoped diagnostic hook; unchanged actual RHS and heat integration."""
    from scripts import n05_stiff_interval as stiff
    prepared=Prepared(m,e,state.drive,fixed)
    origin,_,finish=stiff.a.d.interval(m,state.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
    old=stiff.jac.evaluate
    def derivative(rhs,t,z,actual_origin,relative_step):
        if not np.array_equal(actual_origin,origin):raise ValueError('Exact candidate interval origin required')
        d=finish(origin+z,t,check=False);return prepared.evaluate(d,d.circuit[1]>=m.electrical.gear.circuit.dump_voltage)
    stiff.jac.evaluate=derivative
    try:yield prepared
    finally:stiff.jac.evaluate=old
