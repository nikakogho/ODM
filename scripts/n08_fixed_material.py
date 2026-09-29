"""Decision-only extension of the resolved fixed-material cable reference.

Consistent linear-element inertia matches the locked-material variational limit.
It is not a payout, person/harness or motor simulator and cannot replace N09.
"""
import numpy as np
from numba import njit


def inertia(cells,length,density,added):
    if type(cells) is not int or not 1<=cells<=128:raise ValueError('Decision mesh 1..128 required')
    values=np.r_[length,density,added]
    if len(added)!=2 or not np.all(np.isfinite(values)) or min(values)<=0:raise ValueError('Positive material and endpoint masses required')
    unit=density*length/(6*cells);diagonal=np.full(cells+1,4*unit);diagonal[[0,-1]]=2*unit;diagonal[[0,-1]]+=added
    return diagonal,np.full(cells,unit)


def matrix(diagonal,off):return np.diag(diagonal)+np.diag(off,1)+np.diag(off,-1)


@njit(cache=True)
def solve_mass(diagonal,off,force,fixed_last):
    count=len(diagonal)-int(fixed_last);d=diagonal[:count].copy();b=force[:count].copy()
    for i in range(1,count):
        factor=off[i-1]/d[i-1];d[i]-=factor*off[i-1];b[i]-=factor*b[i-1]
    result=np.zeros_like(force);result[count-1]=b[count-1]/d[count-1]
    for i in range(count-2,-1,-1):result[i]=(b[i]-off[i]*result[i+1])/d[i]
    return result


@njit(cache=True)
def evaluate(change,origin,diagonal,off,h,ea,viscosity,gravity,external,fixed_last):
    nodes=len(diagonal);size=3*nodes;velocity=(origin[size:2*size]+change[size:2*size]).reshape(nodes,3)
    row_mass=diagonal.copy();row_mass[:-1]+=off;row_mass[1:]+=off
    force=row_mass[:,None]*gravity;force[0]+=external[0];force[-1]+=external[1]
    tension=np.zeros(nodes-1);elastic_energy=0.;heat=0.;end_force=np.zeros((2,3))
    for i in range(nodes-1):
        base=origin[3*i+3:3*i+6]-origin[3*i:3*i+3];delta=change[3*i+3:3*i+6]-change[3*i:3*i+3]
        edge=base+delta;ell=np.sqrt(edge@edge);original=np.sqrt(base@base)
        if ell<=1e-12:raise ValueError('Collapsed segment')
        strain=(original-h)/h+(2*(base@delta)+delta@delta)/(h*(ell+original))
        rate=((velocity[i+1]-velocity[i])@edge)/(ell*h)
        elastic=ea*max(0.,strain);total=max(0.,elastic+viscosity*rate) if strain>0 else 0.
        t=total*edge/ell;force[i]+=t;force[i+1]-=t;tension[i]=total
        elastic_energy+=.5*ea*h*max(0.,strain)**2;heat+=(total-elastic)*rate*h
        if i==0:end_force[0]=t
        if i==nodes-2:end_force[1]=-t
    acceleration=solve_mass(diagonal,off,force,fixed_last)
    out=np.zeros_like(change);out[:size]=velocity.ravel();out[size:2*size]=acceleration.ravel()
    if fixed_last:out[size-3:size]=0.
    out[-8]=(external[0]@velocity[0])+(external[1]@velocity[-1]);out[-7]=heat
    added=np.array([diagonal[0]-2*off[0],diagonal[-1]-2*off[-1]])
    port_force=np.empty((2,3));port_force[0]=added[0]*(acceleration[0]-gravity)-external[0];port_force[1]=added[1]*(acceleration[-1]-gravity)-external[1]
    if fixed_last:
        reaction=off[-1]*acceleration[-2]-force[-1]
        port_force[1]-=reaction
    out[-6:]=port_force.ravel()
    kinetic=.5*np.sum(diagonal[:,None]*velocity**2)+np.sum(off[:,None]*velocity[:-1]*velocity[1:])
    positions=(origin[:size]+change[:size]).reshape(nodes,3)
    energy=kinetic+elastic_energy-np.sum(row_mass*(positions@gravity))
    return out,energy,tension,port_force


def equilibrium(cells,length,ea,density,gravity,traction):
    h=length/cells;g=np.asarray(gravity);tau=np.asarray(traction)-density*((np.arange(cells)+.5)*h)[:,None]*g
    norm=np.linalg.norm(tau,axis=1)
    if min(norm)<=0:raise ValueError('Nonzero equilibrium traction required')
    positions=np.vstack((np.zeros(3),h*np.cumsum(tau/norm[:,None]+tau/ea,axis=0)))
    return positions,tau
