"""Independent variational rotating-carrier/winding reference, not production.

Coordinates: carrier origin XYZ, rotation vector, deployed reference length,
free cable node XYZ, relative motor angle, relative gear angle. Dry inertia
excludes the explicitly modeled axial rotor inertias. The ideal fairlead span
has no mass; no friction, contact, electrical circuit or articulated body yet.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Model:
    cells: int = 2
    ea: float = 6000.
    density: float = .015
    hook_mass: float = .45
    dry_mass: float = 160.
    dry_inertia: tuple = (10.,15.,10.)
    total_length: float = 25.
    core_radius: float = .03
    width: float = .08
    diameter: float = .005
    packing: float = .8
    drum_axial_inertia: float = .0006
    motor_axial_inertia: float = .0002
    gear_axial_inertia: float = .0088
    drum_center: tuple = (0.,0.,0.)
    outlet: tuple = (.04,0.,0.)
    axis: tuple = (0.,0.,1.)
    gravity: tuple = (0.,0.,0.)
    lower_mass: float = 0.
    lower_inertia: tuple = (5.,5.,5.)
    upper_joint: tuple = (0.,-.4,0.)
    lower_joint: tuple = (0.,.4,0.)
    joint_stiffness: float = 0.

    def __post_init__(self):
        if type(self.cells) is not int or not 1<=self.cells<=64:raise ValueError('Bounded reference mesh required')
        for k,v in vars(self).items():
            if k=='cells':continue
            if isinstance(v,tuple):
                if len(v)!=3 or not np.all(np.isfinite(v)):raise ValueError('Spatial model input')
            elif type(v) not in (int,float) or not np.isfinite(v) or (v<0 if k in ('lower_mass','joint_stiffness') else v<=0):raise ValueError('Finite model input in physical domain required')
        if min(self.dry_inertia)<=0 or self.packing>1 or abs(np.linalg.norm(self.axis)-1)>1e-12:raise ValueError('Inertia, packing or axis')
        for inertia in (self.dry_inertia,self.lower_inertia):
            if min(inertia)<=0 or 2*max(inertia)>sum(inertia):raise ValueError('Physical principal inertia required')

    @property
    def size(self):return 9+3*self.cells+(3 if self.lower_mass else 0)


def skew(v):
    x,y,z=v
    return np.array(((0.,-z,y),(z,0.,-x),(-y,x,0.)),dtype=np.result_type(v,float))


def rotation(v):
    """Rotation and spatial angular-velocity Jacobian, analytic for complex step."""
    v=np.asarray(v);k=skew(v);t2=v@v
    if abs(t2)<1e-8:
        sinc=1-t2/6+t2*t2/120-t2**3/5040
        cosc=.5-t2/24+t2*t2/720-t2**3/40320
        third=1/6-t2/120+t2*t2/5040-t2**3/362880
    else:
        t=np.sqrt(t2);sinc=np.sin(t)/t;cosc=(1-np.cos(t))/t2;third=(t-np.sin(t))/(t2*t)
    return np.eye(3)+sinc*k+cosc*k@k,np.eye(3)+cosc*k+third*k@k


def validate(m,q,v=None):
    if np.shape(q)!=(m.size,) or not np.all(np.isfinite(q)) or not 0<q[6]<m.total_length:raise ValueError('Full finite state and inventory required')
    if np.linalg.norm(q[3:6])>=np.pi:raise ValueError('Reference rotation-vector chart exceeded')
    if m.lower_mass and np.linalg.norm(q[7+3*m.cells:10+3*m.cells])>=np.pi:raise ValueError('Lower rotation chart exceeded')
    if v is not None and (np.shape(v)!=(m.size,) or not np.all(np.isfinite(v))):raise ValueError('Full generalized velocity required')


def kinematics(m,q):
    dtype=np.result_type(q,float);r,j=rotation(q[3:6]);omega=np.zeros((3,m.size),dtype=dtype);omega[:,3:6]=j
    origin=np.zeros_like(omega);origin[:,:3]=np.eye(3)
    outlet=q[:3]+r@np.asarray(m.outlet)
    endpoint=origin-skew(r@np.asarray(m.outlet))@omega
    points=[outlet];maps=[endpoint]
    for i in range(m.cells):
        start=7+3*i;points.append(q[start:start+3]);h=np.zeros_like(omega);h[:,start:start+3]=np.eye(3);maps.append(h)
    return r,omega,origin,np.array(points),maps


def mass(m,q):
    q=np.asarray(q);r,omega,origin,points,maps=kinematics(m,q)
    length=q[6];stored=m.total_length-length;rope_mass=m.density*stored
    alpha=m.diameter**2/(4*m.width*m.packing);radius=np.sqrt(m.core_radius**2+alpha*stored)
    rope_axial=m.density*(m.core_radius**2*stored+.5*alpha*stored**2)
    transverse=rope_axial/2+rope_mass*m.width**2/12
    axis=r@np.asarray(m.axis);center=origin-skew(r@np.asarray(m.drum_center))@omega
    inertia=r@np.diag(m.dry_inertia)@r.T+transverse*(np.eye(3)-np.outer(axis,axis))
    result=m.dry_mass*origin.T@origin+rope_mass*center.T@center+omega.T@inertia@omega
    if m.lower_mass:
        lower_r,lower_omega,lower_center,lower_velocity=lower_kinematics(m,q,r,omega,origin)
        result+=m.lower_mass*lower_velocity.T@lower_velocity+lower_omega.T@(lower_r@np.diag(m.lower_inertia)@lower_r.T)@lower_omega
    for inertia,index,scale in ((m.drum_axial_inertia+rope_axial,6,1/radius),(m.motor_axial_inertia,m.size-2,1.),(m.gear_axial_inertia,m.size-1,1.)):
        port=axis@omega;port[index]+=scale;result+=inertia*np.outer(port,port)
    h=length/m.cells
    for i in range(m.cells):
        gradient=(points[i+1]-points[i])/h
        for z in (.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)):
            mapping=(1-z)*maps[i]+z*maps[i+1];mapping[:,6]+=(1-(i+z)/m.cells)*gradient
            result+=m.density*h*.5*(mapping.T@mapping)
    result+=m.hook_mass*maps[-1].T@maps[-1]
    return result


def potential(m,q):
    q=np.asarray(q);r,_,_,points,_=kinematics(m,q);h=q[6]/m.cells
    value=0.*q[6]
    for edge in np.diff(points,axis=0):
        stretch=np.sqrt(edge@edge)/h
        if stretch.real>1:value+=.5*m.ea*h*(stretch-1)**2
    moment=m.dry_mass*q[:3]+m.density*(m.total_length-q[6])*(q[:3]+r@np.asarray(m.drum_center))+m.hook_mass*points[-1]
    moment+=m.density*h*np.sum((points[:-1]+points[1:])/2,axis=0)
    if m.lower_mass:
        _,omega,origin,_,_=kinematics(m,q)
        lower_r,_,lower_center,_=lower_kinematics(m,q,r,omega,origin)
        moment+=m.lower_mass*lower_center
        value+=.5*m.joint_stiffness*(3-np.trace(r.T@lower_r))
    return value-np.asarray(m.gravity)@moment


def lower_kinematics(m,q,r,omega,origin):
    index=7+3*m.cells;lower_r,lower_j=rotation(q[index:index+3])
    lower_omega=np.zeros_like(omega);lower_omega[:,index:index+3]=lower_j
    upper_arm=r@np.asarray(m.upper_joint);lower_arm=lower_r@np.asarray(m.lower_joint)
    center=q[:3]+upper_arm-lower_arm
    velocity=origin-skew(upper_arm)@omega+skew(lower_arm)@lower_omega
    return lower_r,lower_omega,center,velocity


def derivatives(m,q):
    dm=np.empty((m.size,m.size,m.size));du=np.empty(m.size);eps=1e-25
    for i in range(m.size):
        z=np.asarray(q,dtype=complex);z[i]+=1j*eps
        dm[:,:,i]=mass(m,z).imag/eps;du[i]=potential(m,z).imag/eps
    return dm,du


def evaluate(m,q,v,force=None):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);validate(m,q,v)
    f=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    if f.shape!=v.shape or not np.all(np.isfinite(f)):raise ValueError('Finite generalized force required')
    matrix=mass(m,q);dm,du=derivatives(m,q);mdot=np.einsum('ijk,k->ij',dm,v)
    grad=.5*np.einsum('i,ijk,j->k',v,dm,v)
    acceleration=np.linalg.solve(matrix,f-du+grad-mdot@v)
    canonical=matrix@v;_,j=rotation(q[3:6])
    momentum=canonical[:3].copy();angular=np.cross(q[:3],canonical[:3])+np.linalg.solve(j.T,canonical[3:6])
    if m.lower_mass:
        index=7+3*m.cells;_,lower_j=rotation(q[index:index+3]);angular+=np.linalg.solve(lower_j.T,canonical[index:index+3])
    for i in range(m.cells):
        start=7+3*i;momentum+=canonical[start:start+3];angular+=np.cross(q[start:start+3],canonical[start:start+3])
    return dict(acceleration=acceleration,mass=matrix,energy=float(.5*v@matrix@v+potential(m,q)),
                momentum=momentum,angular_momentum=angular,total_mass=m.dry_mass+m.lower_mass+m.hook_mass+m.density*m.total_length,
                energy_rate=float(v@matrix@acceleration+.5*v@mdot@v+du@v),power=float(f@v))


def initial(m,length=1.,stretch=1.):
    q=np.zeros(m.size);q[6]=length
    for i in range(m.cells):q[7+3*i:10+3*i]=np.asarray(m.outlet)+(length*stretch*(i+1)/m.cells,0.,0.)
    return q,np.zeros(m.size)


def step(m,q,v,dt,force=None):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive timestep')
    def rhs(y):return np.concatenate((y[m.size:],evaluate(m,y[:m.size],y[m.size:],force)['acceleration']))
    y=np.concatenate((q,v));a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c)
    result=y+dt*(a+2*b+2*c+d)/6;validate(m,result[:m.size],result[m.size:])
    return result[:m.size],result[m.size:]
