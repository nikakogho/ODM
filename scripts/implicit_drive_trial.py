"""Radau candidate for a fixed clutch/brake mode with actual current feedback.

Separate from the qualified hybrid orchestrator until its event tests pass.
"""
import numpy as np
from scipy.integrate import solve_ivp
from experiments import variational_electrical as d,variational_ports as ports,variational_compiled as compiled


def step(m,s,dt,*,request=0.,clutch_capacity=10.,brake_capacity=10.,isolated=None,friction=None,friction_trial=None,environment=None,tolerance=1e-9,maximum_evaluations=20000,_event_probe=False):
    d.validate(m,s);d.finite(dt,'dt',positive=True);d.finite(request,'request');d.finite(clutch_capacity,'clutch capacity',nonnegative=True);d.finite(brake_capacity,'brake capacity',nonnegative=True)
    if dt>m.electrical.transfer.dt or type(tolerance) not in (int,float) or not 0<tolerance<=1e-6:raise ValueError('Bounded electrical interval and tolerance required')
    if type(maximum_evaluations) is not int or maximum_evaluations<1:raise ValueError('Positive integer evaluation budget')
    isolated=s.isolated if isolated is None else isolated
    if type(isolated) is not bool:raise ValueError('Explicit isolation')
    old=tuple(map(float,d.legacy(m,s)));port,opened=d.electrical.electrical_port(m.electrical,old,isolated=isolated,bms_open=s.bms_open)
    locked=None if s.mode=='free' else ports.Sticking(m.mechanical,np.array(s.q),np.array(s.v),clutch=s.mode in ('clutch','both'),brake=s.mode in ('brake','both'))
    z=np.array(s.q) if locked is None else locked.q;u=np.array(s.v) if locked is None else locked.v;n=len(z);params=compiled.parameters(m.mechanical)
    calls=0
    def rhs(time,y,physical=False):
        nonlocal calls
        calls+=1
        if calls>maximum_evaluations:raise RuntimeError('Implicit interval evaluation budget exhausted')
        zz=np.ascontiguousarray(y[:n]);uu=np.ascontiguousarray(y[n:2*n]);circuit=y[2*n:2*n+10]
        q=zz if locked is None else locked.expand(zz);v=uu if locked is None else locked.mapping(zz)@uu
        radius=float(ports.radius(m.mechanical,q[6]));legacy=d.legacy(m,s,q,v,circuit);output,de=port(legacy,float(v[-1]*radius),radius,request);gear=m.electrical.gear;c=gear.circuit
        mesh=gear.mesh_stiffness*legacy[2]+gear.mesh_damping*(v[-2]/gear.ratio-v[-1]);force=np.zeros(m.mechanical.size);force[-2]=c.kt*circuit[0]-mesh/gear.ratio-c.viscous*v[-2];force[-1]=output*radius;heat=(0.,0.);environment_heat=0.
        if environment is not None:
            extra,environment_heat=environment(q,v)
            if np.shape(extra)!=(m.mechanical.size,) or not np.all(np.isfinite(extra)):raise ValueError('Complete environment force')
            d.finite(float(environment_heat),'environment heat',nonnegative=True);force+=extra
        if friction is not None:
            function=friction_trial if friction_trial is not None and not physical else friction
            extra,heat=function(q,v)
            if np.shape(extra)!=(m.mechanical.size,) or not np.all(np.isfinite(extra)) or len(heat)!=2:raise ValueError('Complete friction force and heat')
            for value in heat:d.finite(float(value),'friction heat',nonnegative=physical or friction_trial is None)
            force+=extra
        if locked is None:
            acc=compiled.evaluate_raw(params,q,v,force)[0] if m.numerical_backend=='compiled' else d.w.evaluate(m.mechanical,q,v,force)['acceleration']
        else:
            acc,reactions=locked.response(zz,uu,force,m.numerical_backend)
            for kind,value in reactions.items():
                if physical and not _event_probe and abs(value)>(clutch_capacity if kind=='clutch' else brake_capacity)+1e-10:raise d.CapacityTransition(kind)
        return np.concatenate((uu,acc,np.array((de[0],de[3],de[4],*de[5:12])),heat,(environment_heat,)))
    y=np.concatenate((z,u,s.circuit,(s.clutch_heat,s.brake_heat,s.environment_heat)))
    # Solve increments so the large chemical-energy state does not dominate
    # error scaling of small physical changes; q/v are restored inside rhs.
    solution=solve_ivp(lambda t,change:rhs(t,y+change),(0.,dt),np.zeros_like(y),method='Radau',rtol=tolerance,atol=tolerance,dense_output=True)
    if not solution.success:raise RuntimeError('Implicit drive solve failed: '+solution.message)
    for time in solution.t:rhs(time,y+solution.sol(time),physical=True)
    final=y+solution.y[:,-1];heat_start=2*n+3;integrals=[]
    for order in (3,6):
        nodes,weights=np.polynomial.legendre.leggauss(order);integral=np.zeros(len(y)-heat_start)
        for left,right in zip(solution.t[:-1],solution.t[1:]):
            for node,weight in zip(nodes,weights):
                time=(left+right)/2+node*(right-left)/2;rates=rhs(time,y+solution.sol(time),physical=True)[heat_start:]
                if np.min(rates)<0:raise RuntimeError('Negative physical heat rate')
                integral+=weight*(right-left)/2*rates
        integrals.append(integral)
    quadrature_error=float(np.max(abs(integrals[0]-integrals[1])))
    if quadrature_error>tolerance:raise RuntimeError('Physical heat quadrature unresolved')
    heat_correction=float(np.max(abs(final[heat_start:]-y[heat_start:]-integrals[1])))
    if heat_correction>10*tolerance:raise RuntimeError('Implicit heat state disagrees with physical quadrature')
    final[heat_start:]=y[heat_start:]+integrals[1]
    z=final[:n];u=final[n:2*n];q=z if locked is None else locked.expand(z);v=u if locked is None else locked.mapping(z)@u
    result=d.State(tuple(map(float,q)),tuple(map(float,v)),tuple(map(float,final[2*n:2*n+10])),s.time+dt,opened,isolated,s.mode,*map(float,final[-3:]));d.validate(m,result)
    return result,dict(evaluations=solution.nfev,total_evaluations=calls,jacobians=solution.njev,factorizations=solution.nlu,accepted_steps=len(solution.t)-1,heat_evaluations=9*(len(solution.t)-1),heat_quadrature_error=quadrature_error,heat_quadrature_correction=heat_correction)
