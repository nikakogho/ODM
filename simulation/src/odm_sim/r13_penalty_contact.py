"""Independent fixed-material cylinder contact reference, experimental only.

Finite-EA tension springs plus an explicit, conservative contact potential.
Contact stiffness is per reference length, not inferred from solver impedance.
Friction impulses solve a convex fixed-normal subproblem; no physical damping
is inserted into the elastic cable or normal contact.
"""
import numpy as np
from numba import njit


@njit(cache=False)
def evaluate(points, reference, ea, line_stiffness, contact_radius):
    count=len(reference); force=np.zeros_like(points); normals=np.zeros((count,3))
    weights=np.zeros(count); normal_force=np.zeros(count); axial_energy=0.; contact_energy=0.
    for i in range(count):
        delta=points[i+1]-points[i]; length=np.sqrt(np.dot(delta,delta))
        if length<=1e-14: raise ValueError('collapsed cable interval')
        extension=max(0.,length-reference[i]); tension=ea/reference[i]*extension
        f=tension*delta/length; force[i]+=f; force[i+1]-=f
        axial_energy+=.5*ea/reference[i]*extension**2
        denominator=delta[0]**2+delta[1]**2
        t=0.5 if denominator<1e-28 else min(1.,max(0.,-(points[i,0]*delta[0]+points[i,1]*delta[1])/denominator))
        closest=points[i]+t*delta; radius=np.sqrt(closest[0]**2+closest[1]**2)
        weights[i]=t
        if radius<1e-12: raise ValueError('contact axis singularity')
        normals[i,0]=closest[0]/radius; normals[i,1]=closest[1]/radius
        penetration=max(0.,contact_radius-radius); stiffness=line_stiffness*reference[i]
        normal_force[i]=stiffness*penetration; contact_energy+=.5*stiffness*penetration**2
        f=normal_force[i]*normals[i]; force[i]+=(1-t)*f; force[i+1]+=t*f
    return force,axial_energy,contact_energy,normals,weights,normal_force


@njit(cache=False)
def stick_candidate(velocity,mass,normals,weights,normal_force,mu,dt):
    """Exact tridiagonal all-stick candidate for cylinder-side normals.

    It is used only if every friction disk admits the resulting impulse.
    Otherwise the general projected solver retains the full problem.
    """
    count=len(weights); diagonal=np.ones((count,2)); upper=np.zeros((count,2)); rhs=np.zeros((count,2))
    impulse=np.zeros_like(normals)
    for i in range(count):
        if abs(normals[i,2])>1e-14: return False,impulse
        if normal_force[i]*mu*dt<=0: continue
        t=weights[i]; diagonal[i,:]=(1-t)**2/mass[i]+t*t/mass[i+1]
        c0=(1-t)*velocity[i,0]+t*velocity[i+1,0]; c1=(1-t)*velocity[i,1]+t*velocity[i+1,1]
        rhs[i,0]=c0*normals[i,1]-c1*normals[i,0]
        rhs[i,1]=-((1-t)*velocity[i,2]+t*velocity[i+1,2])
        if i+1<count and normal_force[i+1]*mu*dt>0:
            coupling=t*(1-weights[i+1])/mass[i+1]
            upper[i,0]=coupling*(normals[i,0]*normals[i+1,0]+normals[i,1]*normals[i+1,1]); upper[i,1]=coupling
    for j in range(2):
        for i in range(1,count):
            if diagonal[i-1,j]<=0: return False,impulse
            factor=upper[i-1,j]/diagonal[i-1,j]
            diagonal[i,j]-=factor*upper[i-1,j]; rhs[i,j]-=factor*rhs[i-1,j]
        for i in range(count-1,-1,-1):
            if diagonal[i,j]<=0: return False,impulse
            if i+1<count: rhs[i,j]-=upper[i,j]*rhs[i+1,j]
            rhs[i,j]/=diagonal[i,j]
    for i in range(count):
        if np.sqrt(rhs[i,0]**2+rhs[i,1]**2)>mu*normal_force[i]*dt: return False,impulse
        impulse[i,0]=-normals[i,1]*rhs[i,0]; impulse[i,1]=normals[i,0]*rhs[i,0]; impulse[i,2]=rhs[i,1]
    return True,impulse


@njit(cache=False)
def friction(velocity,mass,normals,weights,normal_force,mu,dt,max_iterations=500,tolerance=1e-12,warm=None):
    result=velocity.copy(); impulse=np.zeros_like(normals); residual=np.inf
    initial=.5*np.sum(mass[:,None]*velocity**2)
    accepted,trial=stick_candidate(velocity,mass,normals,weights,normal_force,mu,dt)
    if accepted:
        for i in range(len(weights)):
            result[i]+=(1-weights[i])/mass[i]*trial[i]; result[i+1]+=weights[i]/mass[i+1]*trial[i]
        residual=0.
        for i in range(len(weights)):
            if normal_force[i]*mu*dt<=0: continue
            velocity_at=(1-weights[i])*result[i]+weights[i]*result[i+1]
            tangent=velocity_at-np.dot(velocity_at,normals[i])*normals[i]
            residual=max(residual,np.sqrt(np.dot(tangent,tangent)))
        if residual<tolerance and .5*np.sum(mass[:,None]*result**2)<=initial+1e-14:
            return result,trial,initial-.5*np.sum(mass[:,None]*result**2),residual,0
        result=velocity.copy()
    if warm is not None:
        candidate=np.zeros_like(normals); warm_velocity=velocity.copy()
        for i in range(len(weights)):
            bound=mu*normal_force[i]*dt
            if bound<=0: continue
            n=normals[i]; value=warm[i]-np.dot(warm[i],n)/np.dot(n,n)*n
            norm=np.sqrt(np.dot(value,value))
            if norm>bound: value*=bound/norm
            candidate[i]=value
            warm_velocity[i]+=(1-weights[i])/mass[i]*value; warm_velocity[i+1]+=weights[i]/mass[i+1]*value
        # A numerical guess is never allowed to add kinetic energy. Reject
        # stale/misaligned guesses and start at the feasible zero impulse.
        if .5*np.sum(mass[:,None]*warm_velocity**2)<=initial:
            result=warm_velocity; impulse=candidate
    for iteration in range(max_iterations):
        residual=0.
        for i in range(len(weights)):
            bound=mu*normal_force[i]*dt
            if bound<=0: continue
            t=weights[i]; n0=normals[i,0]; n1=normals[i,1]; n2=normals[i,2]
            c0=(1-t)*result[i,0]+t*result[i+1,0]
            c1=(1-t)*result[i,1]+t*result[i+1,1]
            c2=(1-t)*result[i,2]+t*result[i+1,2]
            vn=c0*n0+c1*n1+c2*n2
            mobility=(1-t)**2/mass[i]+t*t/mass[i+1]
            # Projected coordinate step below 2/mobility remains dissipative.
            p0=impulse[i,0]-1.8*(c0-vn*n0)/mobility
            p1=impulse[i,1]-1.8*(c1-vn*n1)/mobility
            p2=impulse[i,2]-1.8*(c2-vn*n2)/mobility
            normal_part=(p0*n0+p1*n1+p2*n2)/(n0*n0+n1*n1+n2*n2)
            p0-=normal_part*n0; p1-=normal_part*n1; p2-=normal_part*n2
            norm=np.sqrt(p0*p0+p1*p1+p2*p2)
            if norm>bound:
                scale=bound/norm; p0*=scale; p1*=scale; p2*=scale
            d0=p0-impulse[i,0]; d1=p1-impulse[i,1]; d2=p2-impulse[i,2]
            impulse[i,0]=p0; impulse[i,1]=p1; impulse[i,2]=p2
            a=(1-t)/mass[i]; b=t/mass[i+1]
            result[i,0]+=a*d0; result[i,1]+=a*d1; result[i,2]+=a*d2
            result[i+1,0]+=b*d0; result[i+1,1]+=b*d1; result[i+1,2]+=b*d2
            residual=max(residual,np.sqrt(d0*d0+d1*d1+d2*d2)*mobility)
        if residual<tolerance: break
    final=.5*np.sum(mass[:,None]*result**2)
    return result,impulse,initial-final,residual,iteration+1


@njit(cache=False)
def step(points,velocity,reference,mass,ea,line_stiffness,contact_radius,mu,external,dt):
    f,_,_,normals,weights,normal_force=evaluate(points,reference,ea,line_stiffness,contact_radius)
    damped,impulse1,heat1,residual1,it1=friction(velocity,mass,normals,weights,normal_force,mu,.5*dt)
    middle=damped+.5*dt*(f+external)/mass[:,None]
    position=points+dt*middle
    f,_,_,normals,weights,normal_force=evaluate(position,reference,ea,line_stiffness,contact_radius)
    kicked=middle+.5*dt*(f+external)/mass[:,None]
    final,impulse2,heat2,residual2,it2=friction(kicked,mass,normals,weights,normal_force,mu,.5*dt)
    return position,final,heat1+heat2,max(residual1,residual2),max(it1,it2)


@njit(cache=False)
def step_warm(points,velocity,warm_forces,reference,mass,ea,line_stiffness,contact_radius,mu,external,dt):
    """Same physical split, with two explicit restart-owned numerical guesses."""
    f,_,_,normals,weights,normal_force=evaluate(points,reference,ea,line_stiffness,contact_radius)
    damped,impulse1,heat1,residual1,it1=friction(velocity,mass,normals,weights,normal_force,mu,.5*dt,10000,1e-12,warm_forces[0]*(.5*dt))
    middle=damped+.5*dt*(f+external)/mass[:,None]; position=points+dt*middle
    f,_,_,normals,weights,normal_force=evaluate(position,reference,ea,line_stiffness,contact_radius)
    kicked=middle+.5*dt*(f+external)/mass[:,None]
    final,impulse2,heat2,residual2,it2=friction(kicked,mass,normals,weights,normal_force,mu,.5*dt,10000,1e-12,warm_forces[1]*(.5*dt))
    warm=np.empty_like(warm_forces); warm[0]=impulse1/(.5*dt); warm[1]=impulse2/(.5*dt)
    return position,final,warm,heat1+heat2,max(residual1,residual2),max(it1,it2)
