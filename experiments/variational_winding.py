"""Independent variational rotating-carrier/winding reference, not production.

Coordinates: carrier origin XYZ, rotation vector, deployed reference length,
free cable node XYZ, relative motor angle, relative gear angle. Dry inertia
excludes the explicitly modeled axial rotor inertias. The ideal fairlead span
has no mass; no friction, contact, electrical circuit or articulated body yet.
"""
from dataclasses import dataclass
import numpy as np
from scripts import n09_single_layer_storage as single_storage,n09_phased_carriage as carriage
from scripts import n09_swivel_body as swivel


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
    person_mass: float = 0.
    person_inertia: tuple = (10.,15.,10.)
    person_position: tuple = (0.,-.3,.15)
    mesh_offsets: tuple = ()
    mesh_fractions: tuple = ()
    mesh_domain: tuple = (0.,0.)
    guide_axial_inertia: float = 0.
    guide_axis: tuple = (0.,0.,1.)
    winding_pitch: float = 0.
    winding_start_axial: float = 0.
    winding_radial: tuple = (1.,0.,0.)
    winding_reference_length: float = 1.
    winding_reserve_turns: float = 0.
    carriage_mass: float = 0.
    carriage_center: tuple = (0.,0.,0.)
    carriage_slope: tuple = (0.,0.,0.)
    carriage_reference_length: float = 1.
    traverse_rotor_inertia: float = 0.
    traverse_rotor_ratio: float = 1.
    swivel_mass: float = 0.
    swivel_center: tuple = (0.,0.,0.)
    swivel_pivot: tuple = (0.,0.,0.)
    swivel_axis: tuple = (1.,0.,0.)
    swivel_inertia: tuple = (0.,0.,0.,0.,0.,0.,0.,0.,0.)

    def __post_init__(self):
        if type(self.cells) is not int or not 1<=self.cells<=256:raise ValueError('Bounded reference mesh required')
        for k,v in vars(self).items():
            if k=='cells' or k.startswith('mesh_'):continue
            if k=='swivel_inertia':
                if not isinstance(v,tuple) or len(v)!=9 or not np.all(np.isfinite(v)):raise ValueError('Finite flattened swivel tensor required')
                continue
            if isinstance(v,tuple):
                if len(v)!=3 or not np.all(np.isfinite(v)):raise ValueError('Spatial model input')
            elif k=='winding_start_axial':
                if type(v) not in (int,float) or not np.isfinite(v):raise ValueError('Finite winding start required')
            elif type(v) not in (int,float) or not np.isfinite(v) or (v<0 if k in ('lower_mass','joint_stiffness','person_mass','guide_axial_inertia','winding_pitch','winding_reserve_turns','carriage_mass','traverse_rotor_inertia','swivel_mass') else v<=0):raise ValueError('Finite model input in physical domain required')
        if min(self.dry_inertia)<=0 or self.packing>1 or abs(np.linalg.norm(self.axis)-1)>1e-12:raise ValueError('Inertia, packing or axis')
        for inertia in (self.dry_inertia,self.lower_inertia,self.person_inertia):
            if min(inertia)<=0 or 2*max(inertia)>sum(inertia):raise ValueError('Physical principal inertia required')
        if not all(isinstance(x,tuple) for x in (self.mesh_offsets,self.mesh_fractions,self.mesh_domain)):raise ValueError('Immutable material partition required')
        if self.mesh_offsets or self.mesh_fractions:
            from scripts.n09_mesh_contract import Partition
            if len(self.mesh_domain)!=2:raise ValueError('Explicit mesh length domain')
            p=Partition(self.mesh_offsets,self.mesh_fractions,*self.mesh_domain)
            if p.cells!=self.cells or p.maximum_length_m>=self.total_length:raise ValueError('Partition must match cells and usable inventory')
        elif self.mesh_domain!=(0.,0.):raise ValueError('Implicit uniform partition has no restricted domain')
        if abs(np.linalg.norm(self.guide_axis)-1)>1e-12:raise ValueError('Unit guide spin axis required')
        if self.winding_pitch:
            if self.winding_pitch<self.diameter or self.winding_reserve_turns<=0:raise ValueError('Separated single-layer turns and explicit reserve required')
            if abs(np.linalg.norm(self.winding_radial)-1)>1e-12 or abs(np.asarray(self.winding_radial)@self.axis)>1e-12:raise ValueError('Orthonormal winding frame required')
            rh=winding_radius(self,self.winding_reference_length);S=self.total_length-self.winding_reference_length
            expected=np.asarray(self.drum_center)+self.core_radius*np.asarray(self.winding_radial)+(self.winding_start_axial+self.winding_pitch*S/(2*np.pi*rh))*np.asarray(self.axis)
            if np.max(abs(np.asarray(self.outlet)-expected))>1e-10:raise ValueError('Single-layer takeoff must match actual helix geometry')
        elif self.winding_reserve_turns:raise ValueError('Reserve turns require a single-layer winding law')
        if self.carriage_mass>=self.dry_mass or (not self.carriage_mass and any(self.carriage_slope)):raise ValueError('Moving mass must have exactly one dry-inventory owner')
        if self.swivel_mass:
            I=np.asarray(self.swivel_inertia).reshape(3,3)
            if not self.guide_axial_inertia or self.swivel_mass>=self.dry_mass or (self.carriage_mass and self.swivel_mass>self.carriage_mass):raise ValueError('Swivel must be a subset of inventoried moving mass with an owned sheave spin')
            if abs(np.linalg.norm(self.swivel_axis)-1)>1e-12 or abs(np.asarray(self.swivel_axis)@self.guide_axis)>1e-12:raise ValueError('Unit swivel axis perpendicular to sheave spin required')
            if not np.allclose(I,I.T,atol=1e-14,rtol=0) or min(np.linalg.eigvalsh(I))<=0:raise ValueError('Positive symmetric residual swivel tensor required')
        elif any(self.swivel_inertia):raise ValueError('Swivel inertia without mass owner')

    @property
    def size(self):return 9+3*self.cells+(3 if self.lower_mass else 0)+(6 if self.person_mass else 0)+(1 if self.guide_axial_inertia else 0)+(1 if self.swivel_mass else 0)

    @property
    def guide_index(self):return 7+3*self.cells+(3 if self.lower_mass else 0) if self.guide_axial_inertia else -1

    @property
    def swivel_index(self):return self.guide_index+1 if self.swivel_mass else -1


def skew(v):
    v=np.asarray(v)*1.
    x,y,z=v
    result=np.zeros((3,3),dtype=v.dtype)
    result[0,1]=-z;result[0,2]=y;result[1,0]=z;result[1,2]=-x;result[2,0]=-y;result[2,1]=x
    return result


def winding_radius(m,length):
    if m.winding_pitch:return np.sqrt(m.core_radius**2+(m.winding_pitch/(2*np.pi))**2)+0.*length
    return np.sqrt(m.core_radius**2+m.diameter**2*(m.total_length-length)/(4*m.width*m.packing))


def radius_alpha(m):return 0. if m.winding_pitch else m.diameter**2/(4*m.width*m.packing)


def outlet_slope(m):
    if m.winding_pitch:return -m.winding_pitch/(2*np.pi*winding_radius(m,m.winding_reference_length))*np.asarray(m.axis)
    return np.zeros(3)


def outlet_local(m,length):
    return np.asarray(m.outlet,dtype=np.asarray(length*1.).dtype)+outlet_slope(m)*(length-m.winding_reference_length)


def rotation(v):
    """Rotation and spatial angular-velocity Jacobian, analytic for complex step."""
    v=np.asarray(v)*1.;k=skew(v);t2=v@v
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
    if m.person_mass and np.linalg.norm(q[m.size-5:m.size-2])>=np.pi:raise ValueError('Person rotation chart exceeded')
    if v is not None and (np.shape(v)!=(m.size,) or not np.all(np.isfinite(v))):raise ValueError('Full generalized velocity required')
    if len(m.mesh_offsets) and not m.mesh_domain[0]<=q[6]<=m.mesh_domain[1]:raise ValueError('Length outside declared partition domain')
    if m.winding_pitch:
        rh=winding_radius(m,q[6]);S=m.total_length-q[6];turns=np.floor((m.width-m.diameter)/m.winding_pitch)
        if not 2*np.pi*rh*m.winding_reserve_turns<=S<=2*np.pi*rh*turns:raise ValueError('Single-layer reserve/capacity boundary exceeded')


def reference_element(m,length,i):
    """Affine material cell: reference length, length derivative, left slope."""
    if len(m.mesh_offsets)==0:return length/m.cells,1./m.cells,i/m.cells
    hp=m.mesh_fractions[i+1]-m.mesh_fractions[i]
    return m.mesh_offsets[i+1]-m.mesh_offsets[i]+hp*length,hp,m.mesh_fractions[i]


def reference_knots(m,length):
    if len(m.mesh_offsets)==0:return np.linspace(0.,length,m.cells+1)
    return np.asarray(m.mesh_offsets)+length*np.asarray(m.mesh_fractions)


def kinematics(m,q):
    q=np.asarray(q)*1.;r,j=rotation(q[3:6]);omega=np.zeros((3,m.size),dtype=q.dtype);omega[:,3:6]=j
    origin=np.zeros_like(omega);origin[:,:3]=np.eye(3)
    outlet=q[:3]+r@outlet_local(m,q[6])
    endpoint=origin-skew(r@outlet_local(m,q[6]))@omega;endpoint[:,6]+=r@np.asarray(outlet_slope(m),dtype=q.dtype)
    points=np.zeros((m.cells+1,3),dtype=q.dtype);maps=np.zeros((m.cells+1,3,m.size),dtype=q.dtype)
    points[0]=outlet;maps[0]=endpoint
    for i in range(m.cells):
        start=7+3*i;points[i+1]=q[start:start+3];maps[i+1,:,start:start+3]=np.eye(3)
    return r,omega,origin,points,maps


def mass(m,q):
    q=np.asarray(q)*1.;r,omega,origin,points,maps=kinematics(m,q)
    length=q[6];stored=m.total_length-length;rope_mass=m.density*stored
    alpha=m.diameter**2/(4*m.width*m.packing);radius=np.sqrt(m.core_radius**2+alpha*stored)
    rope_axial=m.density*(m.core_radius**2*stored+.5*alpha*stored**2)
    transverse=rope_axial/2+rope_mass*m.width**2/12
    if m.winding_pitch:rope_mass=0.*stored;rope_axial=0.*stored;transverse=0.*stored;radius=winding_radius(m,length)
    axis=r@np.asarray(m.axis,dtype=q.dtype);center=origin-skew(r@np.asarray(m.drum_center,dtype=q.dtype))@omega
    inertia=r@np.diag(np.asarray(m.dry_inertia,dtype=q.dtype))@r.T+transverse*(np.eye(3)-np.outer(axis,axis))
    result=m.dry_mass*origin.T@origin+rope_mass*center.T@center+omega.T@inertia@omega
    if m.winding_pitch:result[:7,:7]+=single_storage.mass(q[:7],m.total_length,m.core_radius,m.winding_pitch,m.winding_start_axial,np.asarray(m.axis),np.asarray(m.winding_radial),np.asarray(m.drum_center),m.density)
    if m.carriage_mass:result[:7,:7]+=carriage.delta_mass(q[:7],np.asarray(m.carriage_center),np.asarray(m.carriage_slope),m.carriage_reference_length,m.carriage_mass)
    if m.swivel_mass:result+=swivel.delta_mass(m,q)
    if m.person_mass:
        pr,po,pc,pv=person_kinematics(m,q)
        result+=m.person_mass*pv.T@pv+po.T@(pr@np.diag(np.asarray(m.person_inertia,dtype=q.dtype))@pr.T)@po
    if m.lower_mass:
        lower_r,lower_omega,lower_center,lower_velocity=lower_kinematics(m,q,r,omega,origin)
        result+=m.lower_mass*lower_velocity.T@lower_velocity+lower_omega.T@(lower_r@np.diag(np.asarray(m.lower_inertia,dtype=q.dtype))@lower_r.T)@lower_omega
    port=axis@omega;port[6]+=1/radius;result+=(m.drum_axial_inertia+rope_axial)*np.outer(port,port)
    if m.traverse_rotor_inertia:
        port=axis@omega;port[6]+=m.traverse_rotor_ratio/radius;result+=m.traverse_rotor_inertia*np.outer(port,port)
    port=axis@omega;port[m.size-2]+=1.;result+=m.motor_axial_inertia*np.outer(port,port)
    port=axis@omega;port[m.size-1]+=1.;result+=m.gear_axial_inertia*np.outer(port,port)
    if m.guide_axial_inertia:
        port=(r@swivel.spin_axis(m,q))@omega;port[m.guide_index]+=1.
        result+=m.guide_axial_inertia*np.outer(port,port)
    for i in range(m.cells):
        h,hp,b=reference_element(m,length,i)
        gradient=(points[i+1]-points[i])/h
        for z in (.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)):
            mapping=(1-z)*maps[i]+z*maps[i+1];mapping[:,6]+=(1-b-z*hp)*gradient
            result+=m.density*h*.5*(mapping.T@mapping)
    result+=m.hook_mass*maps[-1].T@maps[-1]
    return result


def potential(m,q):
    q=np.asarray(q)*1.;r,_=rotation(q[3:6])
    points=np.zeros((m.cells+1,3),dtype=q.dtype);points[0]=q[:3]+r@outlet_local(m,q[6])
    for i in range(m.cells):points[i+1]=q[7+3*i:10+3*i]
    value=0.*q[6]
    for i in range(m.cells):
        h,_,_=reference_element(m,q[6],i)
        edge=points[i+1]-points[i]
        stretch=np.sqrt(edge@edge)/h
        if stretch.real>1:value+=.5*m.ea*h*(stretch-1)**2
    moment=m.dry_mass*q[:3]+m.density*(m.total_length-q[6])*(q[:3]+r@np.asarray(m.drum_center,dtype=q.dtype))+m.hook_mass*points[-1]
    if m.winding_pitch:
        moment-=m.density*(m.total_length-q[6])*(q[:3]+r@np.asarray(m.drum_center,dtype=q.dtype))
        value+=single_storage.potential(q[:7],m.total_length,m.core_radius,m.winding_pitch,m.winding_start_axial,np.asarray(m.axis),np.asarray(m.winding_radial),np.asarray(m.drum_center),m.density,np.asarray(m.gravity))
    if m.carriage_mass:value+=carriage.delta_potential(q[:7],np.asarray(m.carriage_center),np.asarray(m.carriage_slope),m.carriage_reference_length,m.carriage_mass,np.asarray(m.gravity))
    if m.swivel_mass:value+=swivel.delta_potential(m,q)
    if m.person_mass:moment+=m.person_mass*q[m.size-8:m.size-5]
    for i in range(m.cells):
        h,_,_=reference_element(m,q[6],i)
        moment+=m.density*h*(points[i]+points[i+1])/2
    if m.lower_mass:
        index=7+3*m.cells;lower_r,_=rotation(q[index:index+3])
        lower_center=q[:3]+r@np.asarray(m.upper_joint,dtype=q.dtype)-lower_r@np.asarray(m.lower_joint,dtype=q.dtype)
        moment+=m.lower_mass*lower_center
        value+=.5*m.joint_stiffness*(3-np.trace(r.T@lower_r))
    return value-np.asarray(m.gravity,dtype=q.dtype)@moment


def kinetic(m,q,v):
    """Linear-cost physical kinetic integral; independent of assembled matrix."""
    q=np.asarray(q)*1.;v=np.asarray(v,dtype=q.dtype);r,j=rotation(q[3:6]);omega=j@v[3:6]
    axis=r@np.asarray(m.axis,dtype=q.dtype);stored=m.total_length-q[6];mr=m.density*stored
    alpha=m.diameter**2/(4*m.width*m.packing);radius=np.sqrt(m.core_radius**2+alpha*stored)
    jr=m.density*(m.core_radius**2*stored+.5*alpha*stored**2)
    if m.winding_pitch:mr=0.*stored;jr=0.*stored;radius=winding_radius(m,q[6])
    local_omega=r.T@omega
    value=.5*m.dry_mass*(v[:3]@v[:3])+.5*np.sum(np.asarray(m.dry_inertia,dtype=q.dtype)*local_omega**2)
    if m.winding_pitch:value+=single_storage.kinetic(q[:7],v[:7],m.total_length,m.core_radius,m.winding_pitch,m.winding_start_axial,np.asarray(m.axis),np.asarray(m.winding_radial),np.asarray(m.drum_center),m.density)
    if m.carriage_mass:value+=carriage.delta_kinetic(q[:7],v[:7],np.asarray(m.carriage_center),np.asarray(m.carriage_slope),m.carriage_reference_length,m.carriage_mass)
    if m.swivel_mass:value+=swivel.delta_kinetic(m,q,v)
    if m.person_mass:
        index=m.size-8;pr,pj=rotation(q[index+3:index+6]);pomega=pr.T@pj@v[index+3:index+6]
        value+=.5*m.person_mass*(v[index:index+3]@v[index:index+3])+.5*np.sum(np.asarray(m.person_inertia,dtype=q.dtype)*pomega**2)
    center_v=v[:3]+np.cross(omega,r@np.asarray(m.drum_center,dtype=q.dtype))
    value+=.5*mr*(center_v@center_v)+.5*(jr/2+mr*m.width**2/12)*((omega@omega)-(omega@axis)**2)
    value+=.5*(m.drum_axial_inertia+jr)*(omega@axis+v[6]/radius)**2
    if m.traverse_rotor_inertia:value+=.5*m.traverse_rotor_inertia*(omega@axis+m.traverse_rotor_ratio*v[6]/radius)**2
    value+=.5*m.motor_axial_inertia*(omega@axis+v[-2])**2+.5*m.gear_axial_inertia*(omega@axis+v[-1])**2
    if m.guide_axial_inertia:value+=.5*m.guide_axial_inertia*(omega@(r@swivel.spin_axis(m,q))+v[m.guide_index])**2
    if m.lower_mass:
        index=7+3*m.cells;lr,lj=rotation(q[index:index+3]);lo=lj@v[index:index+3]
        lv=v[:3]+np.cross(omega,r@np.asarray(m.upper_joint,dtype=q.dtype))-np.cross(lo,lr@np.asarray(m.lower_joint,dtype=q.dtype))
        local=lr.T@lo;value+=.5*m.lower_mass*(lv@lv)+.5*np.sum(np.asarray(m.lower_inertia,dtype=q.dtype)*local**2)
    point=q[:3]+r@outlet_local(m,q[6])
    velocity=v[:3]+np.cross(omega,r@outlet_local(m,q[6]))+r@np.asarray(outlet_slope(m),dtype=q.dtype)*v[6]
    for i in range(m.cells):
        h,hp,b=reference_element(m,q[6],i)
        end=q[7+3*i:10+3*i];end_v=v[7+3*i:10+3*i];gradient=(end-point)/h
        for z in (.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)):
            material=(1-z)*velocity+z*end_v+(1-b-z*hp)*v[6]*gradient
            value+=.25*m.density*h*(material@material)
        point=end;velocity=end_v
    value+=.5*m.hook_mass*(velocity@velocity)
    return value


def person_kinematics(m,q):
    index=m.size-8;r,j=rotation(q[index+3:index+6]);omega=np.zeros((3,m.size),dtype=q.dtype);omega[:,index+3:index+6]=j
    velocity=np.zeros_like(omega);velocity[:,index:index+3]=np.eye(3)
    return r,omega,q[index:index+3],velocity


def lower_kinematics(m,q,r,omega,origin):
    index=7+3*m.cells;lower_r,lower_j=rotation(q[index:index+3])
    lower_omega=np.zeros_like(omega);lower_omega[:,index:index+3]=lower_j
    upper_arm=r@np.asarray(m.upper_joint,dtype=q.dtype);lower_arm=lower_r@np.asarray(m.lower_joint,dtype=q.dtype)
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
    if m.person_mass:
        index=m.size-8;_,pj=rotation(q[index+3:index+6]);momentum+=canonical[index:index+3]
        angular+=np.cross(q[index:index+3],canonical[index:index+3])+np.linalg.solve(pj.T,canonical[index+3:index+6])
    if m.lower_mass:
        index=7+3*m.cells;_,lower_j=rotation(q[index:index+3]);angular+=np.linalg.solve(lower_j.T,canonical[index:index+3])
    for i in range(m.cells):
        start=7+3*i;momentum+=canonical[start:start+3];angular+=np.cross(q[start:start+3],canonical[start:start+3])
    return dict(acceleration=acceleration,mass=matrix,energy=float(.5*v@matrix@v+potential(m,q)),
                momentum=momentum,angular_momentum=angular,total_mass=m.dry_mass+m.lower_mass+m.person_mass+m.hook_mass+m.density*m.total_length,
                energy_rate=float(v@matrix@acceleration+.5*v@mdot@v+du@v),power=float(f@v))


def initial(m,length=1.,stretch=1.):
    q=np.zeros(m.size);q[6]=length
    if m.person_mass:q[m.size-8:m.size-5]=m.person_position
    for i,knot in enumerate(reference_knots(m,length)[1:]):q[7+3*i:10+3*i]=outlet_local(m,length)+(knot*stretch,0.,0.)
    validate(m,q)
    return q,np.zeros(m.size)


def step(m,q,v,dt,force=None):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive timestep')
    def rhs(y):return np.concatenate((y[m.size:],evaluate(m,y[:m.size],y[m.size:],force)['acceleration']))
    y=np.concatenate((q,v));a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c)
    result=y+dt*(a+2*b+2*c+d)/6;validate(m,result[:m.size],result[m.size:])
    return result[:m.size],result[m.size:]
