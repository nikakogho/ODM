"""One body-owned spinning grooved-guide port for the common runtime.

Axisymmetric cylinder with an open toroidal groove cutout, represented by its
exact meridional signed distance, including offset contact around corners.
Nonunique normals still reject. No no-slip constraint, ideal tension ratio, measured friction or
hardware-retention claim is inserted. Guide mass/transverse inertia belong to
the carrier inventory; its one axial spin coordinate belongs to the mass model.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w,variational_environment as e
from scripts.variational_dissipation import quadrature_rule
from scripts import n09_guide_profile as profile
from scripts import n09_swivel_body as swivel


@dataclass(frozen=True)
class Guide:
    center: tuple
    outer_radius: float = .0315
    groove_major_radius: float = .0335
    groove_minor_radius: float = .006
    half_width: float = .008
    stiffness: float = 1e8
    friction: float = .2
    speed_regularization: float = .001
    bearing_viscous: float = .00001
    bearing_coulomb: float = .001
    bearing_speed_regularization: float = .01
    swivel_viscous: float = 0.
    swivel_coulomb: float = 0.
    swivel_speed_regularization: float = .01

    def __post_init__(self):
        if not isinstance(self.center,tuple) or len(self.center)!=3 or not np.all(np.isfinite(self.center)):raise ValueError('Finite carrier-local guide center')
        for key,value in vars(self).items():
            if key=='center':continue
            if type(value) not in (int,float) or not np.isfinite(value) or (value<0 if key in ('friction','bearing_viscous','bearing_coulomb','swivel_viscous','swivel_coulomb') else value<=0):raise ValueError('Finite physical guide parameters')
        if not 0<self.groove_major_radius-self.groove_minor_radius<self.outer_radius<self.groove_major_radius or self.friction>2:raise ValueError('Open groove center must lie outside the rim with its bottom inside')
        if self.half_width<=np.sqrt(self.groove_minor_radius**2-(self.groove_major_radius-self.outer_radius)**2):raise ValueError('Groove opening must fit within finite rim width')


def surface(delta,axis,g,rope_radius):
    z=float(delta@axis);radial=delta-z*axis;rho=float(np.linalg.norm(radial))
    signed,n,k=profile.closest(rho,z,g.outer_radius,g.groove_major_radius,g.groove_minor_radius,g.half_width)
    depth=signed+rope_radius
    if depth<=0:return depth,np.zeros(3),k
    if rho<1e-12:
        if abs(n[0])>1e-12:raise ValueError('Guide-axis intersection has undefined radial normal')
        normal=n[1]*axis
    else:normal=n[0]*radial/rho+n[1]*axis
    return depth,normal,k


def evaluate_reference(m,q,v,g,order=16):
    if not isinstance(g,Guide) or not m.guide_axial_inertia:raise ValueError('One explicitly owned spinning guide required')
    if not m.swivel_mass and (g.swivel_viscous or g.swivel_coulomb):raise ValueError('Swivel friction requires an owned yaw state')
    if order not in (4,8,16,32):raise ValueError('Explicit contact quadrature')
    w.validate(m,q,v);q=np.asarray(q);v=np.asarray(v);force=np.zeros(m.size);heat=energy=0.
    reaction=np.zeros(3);moment=np.zeros(3);peak=0.;contact_torque=0.;active_samples=0
    r,j=w.rotation(q[3:6]);axis=r@swivel.spin_axis(m,q)
    moving_center=tuple(np.asarray(g.center)+np.asarray(m.carriage_slope)*(q[6]-m.carriage_reference_length))
    center,J=e.point(m,q,e.Point('upper',moving_center));J[:,6]+=r@np.asarray(m.carriage_slope)
    omega=np.zeros((3,m.size));omega[:,3:6]=j
    if m.swivel_mass:
        local,yaw=swivel.local_point(m,q,g.center)
        center,J=e.point(m,q,e.Point('upper',tuple(local)));J[:,6]+=r@np.asarray(m.carriage_slope);J[:,m.swivel_index]=r@yaw
        omega[:,m.swivel_index]=r@np.asarray(m.swivel_axis)
    spin=omega.copy();spin[:,m.guide_index]+=axis
    points,maps=w.kinematics(m,q)[3:];nodes,weights=quadrature_rule(order)
    for i in range(m.cells):
        h,hp,b=w.reference_element(m,q[6],i);gradient=(points[i+1]-points[i])/h
        for node,weight in zip(nodes,weights):
            z=(node+1)/2;measure=weight*h/2;p=(1-z)*points[i]+z*points[i+1]
            delta=p-center;depth,normal,patch=surface(delta,axis,g,m.diameter/2)
            if depth<=0:continue
            active_samples+=1;peak=max(peak,depth)
            spatial=(1-z)*maps[i]+z*maps[i+1];material=spatial.copy();material[:,6]+=(1-b-z*hp)*gradient
            rigid_surface=J-w.skew(delta)@omega;rotating_surface=J-w.skew(delta)@spin
            elastic=g.stiffness*depth*measure*normal;value=.5*g.stiffness*depth**2*measure
            force+=(spatial-rigid_surface).T@elastic;force[6]-=value*hp/h;energy+=value
            relative=material-rotating_surface;velocity=relative@v;tangential=velocity-normal*(normal@velocity)
            sliding=-g.friction*g.stiffness*depth*measure*tangential/np.sqrt(tangential@tangential+g.speed_regularization**2)
            port=relative.T@sliding;force+=port;heat-=float(sliding@velocity)
            reaction-=elastic+sliding;moment-=np.cross(delta,elastic+sliding);contact_torque+=port[m.guide_index]
    speed=v[m.guide_index];bearing=g.bearing_viscous*speed+g.bearing_coulomb*np.tanh(speed/g.bearing_speed_regularization)
    force[m.guide_index]-=bearing;bearing_heat=float(bearing*speed);heat+=bearing_heat
    yaw_bearing=yaw_heat=0.
    if m.swivel_mass:
        speed=v[m.swivel_index];yaw_bearing=g.swivel_viscous*speed+g.swivel_coulomb*np.tanh(speed/g.swivel_speed_regularization)
        force[m.swivel_index]-=yaw_bearing;yaw_heat=float(yaw_bearing*speed);heat+=yaw_heat
    return force,float(heat),float(energy),dict(owner_reaction_N=reaction,owner_moment_Nm=moment,
        contact_spin_torque_Nm=float(contact_torque),bearing_torque_Nm=float(bearing),bearing_heat_W=bearing_heat,
        penetration_m=peak,active_samples=active_samples,swivel_bearing_torque_Nm=float(yaw_bearing),swivel_bearing_heat_W=yaw_heat)


def evaluate(m,q,v,g,order=16):
    if not isinstance(g,Guide) or not m.guide_axial_inertia or order not in (4,8,16,32):raise ValueError('Complete owned guide and quadrature required')
    if not m.swivel_mass and (g.swivel_viscous or g.swivel_coulomb):raise ValueError('Swivel friction requires an owned yaw state')
    w.validate(m,q,v)
    from scripts.n09_rolling_guide_kernel import evaluate as fast
    return fast(m,q,v,g,order)


@dataclass(frozen=True)
class Environment:
    base: object
    guide: Guide
    order: int = 16

    def __post_init__(self):
        if not isinstance(self.guide,Guide) or self.order not in (4,8,16,32) or not self.base.mechanical.guide_axial_inertia:raise ValueError('Complete owned guide environment')
        if not self.base.mechanical.swivel_mass and (self.guide.swivel_viscous or self.guide.swivel_coulomb):raise ValueError('Swivel friction requires an owned yaw state')

    @property
    def mechanical(self):return self.base.mechanical

    def evaluate(self,q,v):
        f,h,u=self.base.evaluate(q,v);extra,heat,value,_=evaluate(self.mechanical,q,v,self.guide,self.order)
        return f+extra,h+heat,u+value

    def __call__(self,q,v):
        f,h,_=self.evaluate(q,v);return f,h

    def potential(self,q):return self.base.potential(q)+evaluate(self.mechanical,q,np.zeros(self.mechanical.size),self.guide,self.order)[2]
