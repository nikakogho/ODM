"""Open rotating annular inventory joined to a spatial ALE cable on one ODE.

No electrical system, clutch/brake, articulated person or resolved guide yet.
The numerical defect is calculated solely from cable-face work/transport, not
from an observed whole-system energy residual and never used in a force.
"""
from dataclasses import dataclass
import numpy as np
from scripts import carrier_material_port as carrier,ale_flux_reel as base,directional_drive_candidate as directional

@dataclass(frozen=True)
class Model:
    carrier:carrier.Model
    cells:int=8
    flange_radius:float=.1
    flux:str='scalar'
    fixed_hook:tuple|None=None

    def __post_init__(self):
        if not isinstance(self.carrier,carrier.Model) or self.carrier.person_mass or self.carrier.lower_mass:raise ValueError('Explicit single rotating carrier')
        if type(self.cells) is not int or not 2<=self.cells<=512 or self.flux not in ('scalar','directional'):raise ValueError('Bounded cells and explicit numerical flux')
        if self.fixed_hook is not None and (not isinstance(self.fixed_hook,tuple) or len(self.fixed_hook)!=3 or not np.all(np.isfinite(self.fixed_hook))):raise ValueError('Explicit finite ideal fixed-anchor position')
        mechanical(self)

def mechanical(m):
    c=m.carrier
    return base.Model(material=base.f.Material(c.ea,c.density),cells=m.cells,total_length=c.total_length,dry_mass=c.dry_mass,hook_mass=c.hook_mass,radius=c.core_radius,dry_inertia=c.drum_axial_inertia,winding=base.storage.Winding(c.diameter,c.width,c.packing,m.flange_radius),gravity=c.gravity)

def initial(m,length=1.,speed=.1,gradient=(1.02,0.,0.)):
    q=np.zeros(9);q[6]=length;v=np.zeros(9);v[6]=speed;r,_,_,_,jac=carrier.frames(m.carrier,q);point=q[:3]+r@np.asarray(m.carrier.outlet);velocity=jac@v+speed*np.asarray(gradient)
    hook=point+length*np.asarray(gradient)
    if m.fixed_hook is not None and not np.allclose(hook,m.fixed_hook,rtol=0.,atol=1e-12):raise ValueError('Initial cable geometry must reach the configured fixed anchor')
    return np.r_[q,v,hook,velocity if m.fixed_hook is None else np.zeros(3),np.tile(gradient,m.cells),np.tile(velocity,m.cells)]

def evaluate(m,state,*,drive=None,hook_force=(0.,0.,0.),active=None,gradient_parts=None):
    y=np.asarray(state,dtype=float);n=m.cells
    if y.shape!=(24+6*n,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite rotating carrier/cable state')
    q,v=y[:9],y[9:18];carrier.validate(m.carrier,q,v);hook=y[18:21];hook_v=y[21:24];g=y[24:24+3*n].reshape(n,3);cv=y[24+3*n:].reshape(n,3);force=np.asarray(hook_force,dtype=float)
    if force.shape!=(3,) or not np.all(np.isfinite(force)):raise ValueError('Finite hook force')
    if m.fixed_hook is not None and (not np.allclose(hook,m.fixed_hook,rtol=0.,atol=1e-10) or np.any(hook_v!=0.)):raise ValueError('Fixed anchor requires matching position and zero velocity')
    r,_,_,_,jac=carrier.frames(m.carrier,q);point=q[:3]+r@np.asarray(m.carrier.outlet);mount_v=jac@v;length,u=q[6],v[6];rho=m.carrier.density;h=length/n;hdot=u/n;gravity=np.asarray(m.carrier.gravity)
    auxiliary=np.r_[point,mount_v,length,u,hook,hook_v,g.ravel(),cv.ravel()];mech=mechanical(m)
    operator=base.evaluate if m.flux=='scalar' else directional.evaluate
    cd,cr=operator(mech,auxiliary,forces=(np.zeros(3),force),gradient_parts=gradient_parts);stress,potential,_=base.f.batch_law(mech.material,g,gradient_parts)
    anchor_reaction=np.zeros(3)
    if m.fixed_hook is not None:
        # Ideal zero-work world constraint, not a high-stiffness penalty spring.
        # Free cable flux already uses the stationary endpoint velocity. Its
        # terminal acceleration is canceled by the explicitly reported reaction.
        anchor_reaction=-m.carrier.hook_mass*cd[11:14];cd[11:14]=0.
    left=cr['endpoint_tractions'][0]+cr['outlet_numerical_force'];right=cr['endpoint_tractions'][1]
    generalized,port=carrier.port(m.carrier,q,v,g[0],left,float(potential[0]),drive);acc,ar=carrier.acceleration(m.carrier,q,v,generalized,active)
    dy=np.r_[v,acc,hook_v,cd[11:14],cd[14:]];inventory=carrier.inventory(m.carrier,q,v);dg=cd[14:14+3*n].reshape(n,3);dv=cd[14+3*n:].reshape(n,3)
    centers=point+h*(np.cumsum(g,axis=0)-.5*g);center_rates=mount_v+hdot*(np.cumsum(g,axis=0)-.5*g)+h*(np.cumsum(dg,axis=0)-.5*dg)
    free=float(h*np.sum(potential+.5*rho*np.sum(cv*cv,axis=1)));free_rate=float(hdot*np.sum(potential+.5*rho*np.sum(cv*cv,axis=1))+h*np.sum(stress*dg+rho*cv*dv))
    material_v=port['material_velocity'];boundary=float(.5*rho*u*(material_v@material_v)+u*potential[0]-left@material_v+right@hook_v)
    kinetic_defect=boundary+rho*h*float(np.sum(cv@gravity))-free_rate
    gravity_energy=-rho*h*float(sum(centers)@gravity);gravity_rate=-rho*hdot*float(sum(centers)@gravity)-rho*h*float(sum(center_rates)@gravity)
    gravity_defect=-rho*u*float(point@gravity)-rho*h*float(sum(cv)@gravity)-gravity_rate
    energy=inventory['energy']+free+gravity_energy+.5*m.carrier.hook_mass*(hook_v@hook_v)-m.carrier.hook_mass*(hook@gravity)
    momentum=inventory['momentum']+rho*h*sum(cv)+m.carrier.hook_mass*hook_v
    angular=inventory['angular_momentum']+rho*h*np.cross(centers,cv).sum(axis=0)+m.carrier.hook_mass*np.cross(hook,hook_v)
    external=0. if drive is None else float(np.asarray(drive)@v)
    return dy,dict(energy=float(energy),momentum=momentum,angular_momentum=angular,closure=hook-point-h*sum(g),total_mass=m.carrier.dry_mass+m.carrier.hook_mass+rho*m.carrier.total_length,numerical_energy_defect_rate=float(kinetic_defect+gravity_defect),kinetic_flux_defect=float(kinetic_defect),gravity_geometry_defect=float(gravity_defect),external_power=external+float(force@hook_v),carrier_power_identity_error=ar['energy_identity_error'],mount_position=point,material_velocity=material_v,anchor_reaction=anchor_reaction,scope='Rotating annular inventory and spatial ALE cable; optional ideal fixed anchor, ideal massless internal guide; no physical validation')
