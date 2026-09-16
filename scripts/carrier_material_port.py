"""Open-system rotating carrier/wound inventory, before a free-cable join.

Coordinates: origin XYZ, rotation vector, deployed material length, relative
motor and gear angles. Uses the existing annular variational inventory model.
Explicit outgoing momentum/energy ports; no residual-driven force correction.
"""
import numpy as np
from experiments import variational_winding as reference

Model=reference.Model

def validate(m,q,v=None):
    if not isinstance(m,Model) or m.person_mass or m.lower_mass:raise ValueError('Single explicit carrier inventory; articulated person is a separate join')
    if np.shape(q)!=(9,) or not np.all(np.isfinite(q)) or not 0<q[6]<m.total_length or np.linalg.norm(q[3:6])>=np.pi:raise ValueError('Nine finite carrier coordinates within inventory and rotation chart')
    if v is not None and (np.shape(v)!=(9,) or not np.all(np.isfinite(v))):raise ValueError('Nine finite carrier rates')

def frames(m,q):
    q=np.asarray(q)*1.;r,j=reference.rotation(q[3:6]);omega=np.zeros((3,9),dtype=q.dtype);omega[:,3:6]=j;origin=np.zeros_like(omega);origin[:,:3]=np.eye(3)
    center=origin-reference.skew(r@np.asarray(m.drum_center))@omega;outlet=origin-reference.skew(r@np.asarray(m.outlet))@omega
    return r,omega,origin,center,outlet

def geometry(m,length):
    stored=m.total_length-length;alpha=m.diameter**2/(4*m.width*m.packing);radius=np.sqrt(m.core_radius**2+alpha*stored);rope_mass=m.density*stored;axial=m.density*(m.core_radius**2*stored+.5*alpha*stored**2)
    return radius,rope_mass,axial,axial/2+rope_mass*m.width**2/12

def mass(m,q):
    q=np.asarray(q)*1.;r,omega,origin,center,_=frames(m,q);radius,rope_mass,axial,transverse=geometry(m,q[6]);axis=r@np.asarray(m.axis)
    inertia=r@np.diag(m.dry_inertia)@r.T+transverse*(np.eye(3)-np.outer(axis,axis))
    matrix=m.dry_mass*origin.T@origin+rope_mass*center.T@center+omega.T@inertia@omega
    port=axis@omega;port[6]+=1/radius;matrix+=(m.drum_axial_inertia+axial)*np.outer(port,port)
    for index,inertia in ((7,m.motor_axial_inertia),(8,m.gear_axial_inertia)):
        port=axis@omega;port[index]+=1;matrix+=inertia*np.outer(port,port)
    return matrix

def potential(m,q):
    q=np.asarray(q)*1.;r,*_=frames(m,q);moment=m.dry_mass*q[:3]+m.density*(m.total_length-q[6])*(q[:3]+r@np.asarray(m.drum_center))
    return -np.asarray(m.gravity)@moment

def inventory(m,q,v):
    validate(m,q,v);matrix=mass(m,q);momentum=matrix@v;_,jac=reference.rotation(np.asarray(q)[3:6])
    return dict(energy=float(.5*v@matrix@v+potential(m,q)),momentum=momentum[:3],angular_momentum=np.cross(q[:3],momentum[:3])+np.linalg.solve(jac.T,momentum[3:6]),mass=matrix)

def port(m,q,v,gradient,traction,elastic_energy_per_length,drive=None):
    validate(m,q,v);g=np.asarray(gradient,dtype=float);t=np.asarray(traction,dtype=float);extra=np.zeros(9) if drive is None else np.asarray(drive,dtype=float)
    if g.shape!=(3,) or t.shape!=(3,) or extra.shape!=(9,) or not np.all(np.isfinite(np.r_[g,t,extra])) or np.linalg.norm(g)<=1e-12 or type(elastic_energy_per_length) not in (float,int) or not np.isfinite(elastic_energy_per_length) or elastic_energy_per_length<0:raise ValueError('Finite physical material boundary inputs')
    r,_,_,_,jac=frames(m,q);point=q[:3]+r@np.asarray(m.outlet);u=v[6];velocity=jac@v+u*g;rho=m.density
    force=jac.T@(t-rho*u*velocity)
    force[6]+=t@g-elastic_energy_per_length+rho*(.5*(velocity@velocity)-u*(velocity@g)+np.asarray(m.gravity)@point)
    force+=extra
    expected=float(t@velocity-u*elastic_energy_per_length-.5*rho*u*(velocity@velocity)+rho*u*(np.asarray(m.gravity)@point)+extra@v)
    return force,dict(position=point,material_velocity=velocity,mass_outflow=float(rho*u),boundary_energy_rate=expected,power_identity_error=float(force@v-expected))

def acceleration(m,q,v,force,active=None):
    validate(m,q,v);q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);force=np.asarray(force,dtype=float)
    if force.shape!=(9,) or not np.all(np.isfinite(force)):raise ValueError('Nine finite generalized forces')
    active=np.arange(9) if active is None else np.asarray(active)
    if active.ndim!=1 or not np.issubdtype(active.dtype,np.integer) or len(set(active))!=len(active) or len(active)==0 or np.any((active<0)|(active>=9)) or np.any(v[np.setdiff1d(np.arange(9),active)]!=0):raise ValueError('Explicit unique active coordinates; constrained rates must vanish')
    matrix=mass(m,q);dm=np.empty((9,9,9));du=np.empty(9);eps=1e-25
    for i in range(9):
        z=q.astype(complex);z[i]+=1j*eps;dm[:,:,i]=mass(m,z).imag/eps;du[i]=potential(m,z).imag/eps
    mdot=np.einsum('ijk,k->ij',dm,v);gradient=.5*np.einsum('i,ijk,j->k',v,dm,v);rhs=force-du+gradient-mdot@v;acc=np.zeros(9);acc[active]=np.linalg.solve(matrix[np.ix_(active,active)],rhs[active])
    return acc,dict(constraint_reaction=matrix@acc-rhs,energy_identity_error=float(v@matrix@acc+.5*v@mdot@v+du@v-v@force))
