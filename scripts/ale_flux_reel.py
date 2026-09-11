"""Provisional translating carrier/annular reel/ALE flux cable join.

One shared ODE, changing stored/free mass, explicit ideal conservative outlet.
No orientation, guide contact, clutch, actual-current drive or physical heat.
Numerical energy defect is measured, never used to correct a force.
"""
from dataclasses import dataclass,field
import numpy as np
from scripts import spatial_material_flux as f,flux_storage_geometry as storage


@dataclass(frozen=True)
class Model:
    material:f.Material=field(default_factory=f.Material)
    cells:int=8
    total_length:float=25.
    dry_mass:float=40.
    hook_mass:float=.45
    radius:float=.05
    dry_inertia:float=.001
    winding:storage.Winding|None=None
    gravity:tuple=(0.,0.,0.)

    def __post_init__(self):
        if not isinstance(self.material,f.Material) or type(self.cells) is not int or not 2<=self.cells<=512:raise ValueError('Explicit bounded ALE cable model')
        if any(type(v) not in (int,float) or not np.isfinite(v) or v<=0 for v in (self.total_length,self.dry_mass,self.hook_mass,self.radius,self.dry_inertia)):raise ValueError('Positive physical reel/carrier parameters')
        if self.winding is not None:storage.inventory(self.winding,self.radius,self.total_length,0.,self.material.density,self.dry_inertia)
        if not isinstance(self.gravity,tuple) or len(self.gravity)!=3 or any(type(v) not in (int,float) or not np.isfinite(v) for v in self.gravity):raise ValueError('Finite spatial gravity')


def geometry(m,length):
    if m.winding is not None:return storage.inventory(m.winding,m.radius,m.total_length,float(length),m.material.density,m.dry_inertia)
    effective=m.dry_inertia/m.radius**2+m.material.density*(m.total_length-length)
    return dict(radius=m.radius,radius_derivative=0.,effective_mass=effective,effective_mass_derivative=-m.material.density)


def initial(m,length=1.,speed=.1,gradient=(1.01,0.,0.),velocity=(0.,0.,0.)):
    g=np.tile(gradient,(m.cells,1));v=np.tile(np.asarray(velocity)+speed*np.asarray(gradient),(m.cells,1))
    y=np.r_[np.zeros(3),velocity,length,speed,length*np.asarray(gradient),v[-1],g.ravel(),v.ravel()];evaluate(m,y);return y


def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.)),gradient_parts=None):
    y=np.asarray(y,dtype=float);n=m.cells
    if y.shape!=(14+6*n,) or not np.all(np.isfinite(y)) or not np.isfinite(drive_force):raise ValueError('Complete finite ALE reel state and drive force')
    body=y[:3];velocity=y[3:6];length,u=y[6:8];hook=y[8:11];hook_v=y[11:14];g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3)
    if not 0<length<m.total_length:raise ValueError('Free/stored material exhausted')
    forces=np.asarray(forces,dtype=float);gravity=np.asarray(m.gravity)
    if forces.shape!=(2,3) or not np.all(np.isfinite(forces)):raise ValueError('Two finite external force ports')
    stress,potential,wave=f.batch_law(m.material,g,gradient_parts);rho=m.material.density;h=length/n;hdot=u/n
    carrier=m.dry_mass+rho*(m.total_length-length);winding=geometry(m,length);rotor=winding['effective_mass'];radius=winding['radius'];rp=winding['radius_derivative']
    inlet_v=velocity+u*g[0];directions=g/np.linalg.norm(g,axis=1)[:,None]
    left_tension=max(0.,np.linalg.norm(stress[0])+rho*wave[0]*((v[0]-inlet_v)@directions[0]))*directions[0]
    # Transport trace stabilization is not radial rope tension or physical heat.
    outlet_numerical_force=rho*abs(u)*(v[0]-inlet_v)
    left=left_tension+outlet_numerical_force
    right=max(0.,np.linalg.norm(stress[-1])+rho*wave[-1]*((hook_v-v[-1])@directions[-1]))*directions[-1]
    flux,_=f.batch_faces(m.material,g,v,-u*(1-np.arange(1,n)/n),gradient_parts)
    faces=np.vstack((np.r_[-velocity,-left+rho*u*inlet_v],flux[:,:6],np.r_[-hook_v,-right]))
    dg=(faces[:-1,:3]-faces[1:,:3]-hdot*g)/h
    dv=(faces[:-1,3:6]-faces[1:,3:6]-rho*hdot*v)/(rho*h)+gravity
    acceleration=(left-rho*u*u*g[0]+forces[0])/carrier+gravity
    du=(drive_force+left@g[0]-potential[0]-.5*rho*u*u*(g[0]@g[0]-1)+rotor*rp/radius*u*u)/rotor
    hook_a=(-right+forces[1])/m.hook_mass+gravity
    dy=np.r_[velocity,acceleration,u,du,hook_v,hook_a,dg.ravel(),dv.ravel()]
    free_energy=float(h*sum(potential+.5*rho*np.sum(v*v,axis=1)))
    energy=free_energy+.5*carrier*(velocity@velocity)+.5*rotor*u*u+.5*m.hook_mass*(hook_v@hook_v)
    energy_rate=float(hdot*sum(potential+.5*rho*np.sum(v*v,axis=1))+h*np.sum(stress*dg+rho*v*dv)+carrier*(velocity@acceleration)-.5*rho*u*(velocity@velocity)+rotor*u*du+.5*winding['effective_mass_derivative']*u**3+m.hook_mass*(hook_v@hook_a))
    momentum=carrier*velocity+m.hook_mass*hook_v+rho*h*sum(v)
    centers=body+h*(np.cumsum(g,axis=0)-.5*g);center_rates=velocity+hdot*(np.cumsum(g,axis=0)-.5*g)+h*(np.cumsum(dg,axis=0)-.5*dg)
    gravity_energy=-carrier*(gravity@body)-m.hook_mass*(gravity@hook)-rho*h*(sum(centers)@gravity)
    gravity_rate=rho*u*(gravity@body)-carrier*(gravity@velocity)-m.hook_mass*(gravity@hook_v)-rho*hdot*(sum(centers)@gravity)-rho*h*(sum(center_rates)@gravity)
    energy+=gravity_energy;energy_rate+=gravity_rate;power=float(drive_force*u+forces[0]@velocity+forces[1]@hook_v)
    return dy,dict(energy=float(energy),momentum=momentum,total_mass=m.dry_mass+m.hook_mass+rho*m.total_length,closure=hook-body-h*sum(g),numerical_energy_defect_rate=float(power-energy_rate),gravity_geometry_defect_rate=float(-gravity@momentum-gravity_rate),external_power=power,inlet_velocity=inlet_v,endpoint_tractions=np.vstack((left_tension,right)),outlet_numerical_force=outlet_numerical_force,radius=radius,storage_model='constant-radius' if m.winding is None else 'equivalent-annulus',scope='Ideal outlet translating component; numerical defect and trace stabilization are not physical heat/contact, no full rotating/body/drive integration')
