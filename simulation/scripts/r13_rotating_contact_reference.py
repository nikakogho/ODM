"""Independent explicit split reference with a freely rotating fixed-axis guide.

Experimental only. The cylinder carrier is fixed; relative shaft inertia is
owned once. No motor, moving carrier, finite inventory or finite-width surface.
"""
import numpy as np
from numba import njit
from simulation.src.odm_sim import r13_penalty_contact as contact


@njit(cache=False)
def impulse(x,v,omega,mass,inertia,normals,weights,normal_force,mu,dt,tolerance=1e-12,max_iterations=20000):
    updated=v.copy(); spin=omega; impulses=np.zeros_like(normals)
    initial=.5*np.sum(mass[:,None]*v*v)+.5*inertia*omega**2
    for iteration in range(max_iterations):
        residual=0.
        for i in range(len(weights)):
            w=weights[i]; n=normals[i]; p=(1-w)*x[i]+w*x[i+1]; arm=np.array([-p[1],p[0],0.])
            mobility=(1-w)**2/mass[i]+w*w/mass[i+1]; lipschitz=mobility+np.dot(arm,arm)/inertia
            relative=(1-w)*updated[i]+w*updated[i+1]-spin*arm
            tangent=relative-np.dot(relative,n)*n
            proposed=impulses[i]-1.5/lipschitz*tangent
            proposed-=np.dot(proposed,n)*n
            bound=mu*normal_force[i]*dt; norm=np.sqrt(np.dot(proposed,proposed))
            if norm>bound: proposed*=bound/norm
            change=proposed-impulses[i]; impulses[i]=proposed
            updated[i]+=(1-w)*change/mass[i]; updated[i+1]+=w*change/mass[i+1]
            spin-=np.dot(arm,change)/inertia
        # Certificate on the final shared state, not stale coordinate residuals.
        for i in range(len(weights)):
            w=weights[i]; n=normals[i]; p=(1-w)*x[i]+w*x[i+1]; arm=np.array([-p[1],p[0],0.])
            mobility=(1-w)**2/mass[i]+w*w/mass[i+1]; lipschitz=mobility+np.dot(arm,arm)/inertia
            relative=(1-w)*updated[i]+w*updated[i+1]-spin*arm
            tangent=relative-np.dot(relative,n)*n
            proposed=impulses[i]-tangent/lipschitz; proposed-=np.dot(proposed,n)*n
            bound=mu*normal_force[i]*dt; norm=np.sqrt(np.dot(proposed,proposed))
            if norm>bound: proposed*=bound/norm
            residual=max(residual,np.sqrt(np.dot(proposed-impulses[i],proposed-impulses[i]))*lipschitz)
        if residual<tolerance: break
    final=.5*np.sum(mass[:,None]*updated*updated)+.5*inertia*spin**2
    return updated,spin,impulses,initial-final,residual,iteration+1


@njit(cache=False)
def step(x,v,angle,omega,rest,mass,inertia,ea,stiffness,radius,mu,external,torque,dt):
    first=contact.evaluate(x,rest,ea,stiffness,radius)
    v,omega,_,heat1,r1,it1=impulse(x,v,omega,mass,inertia,first[3],first[4],first[5],mu,.5*dt)
    half=v+.5*dt*(first[0]+external)/mass[:,None]; half_spin=omega+.5*dt*torque/inertia
    new=x+dt*half; new_angle=angle+dt*half_spin
    last=contact.evaluate(new,rest,ea,stiffness,radius)
    trial=half+.5*dt*(last[0]+external)/mass[:,None]; trial_spin=half_spin+.5*dt*torque/inertia
    final,spin,_,heat2,r2,it2=impulse(new,trial,trial_spin,mass,inertia,last[3],last[4],last[5],mu,.5*dt)
    return new,final,new_angle,spin,heat1+heat2,max(r1,r2),max(it1,it2)
