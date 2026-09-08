"""Tension-only nonlinear 1D ALE cable; explicit numerical entropy ledger.

Slack means projected stretch below one, not a compressive material stress.
The 1D projection cannot represent foldover (nonpositive stretch).
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from . import stage12a3_ale_cable as prior
from .stage12a2_energy_ports import finite, EnergyError
from . import r04_termination as termination


@dataclass(frozen=True)
class Material:
    ea: float = 100.
    rho: float = .2
    hardening: float = 0.

    def __post_init__(self):
        finite(self.ea,'EA',positive=True); finite(self.rho,'density',positive=True)
        finite(self.hardening,'hardening',nonnegative=True)

    def law(self,stretch):
        finite(stretch,'stretch',positive=True); e=max(0.,stretch-1)
        return (self.ea*e*(1+self.hardening*e),
                self.ea*(e*e/2+self.hardening*e**3/3),
                math.sqrt(self.ea*(1+2*self.hardening*e)/self.rho) if e>0 else 0.)


@dataclass(frozen=True)
class State(prior.State):
    def __post_init__(self):
        for key in ('a','b','left_position'): finite(getattr(self,key),key)
        if self.b<=self.a: raise EnergyError('nonpositive material domain')
        if len(self.stretches)<2 or len(self.stretches)!=len(self.velocities): raise EnergyError('invalid cell state size')
        object.__setattr__(self,'stretches',tuple(finite(x,'stretch',positive=True) for x in self.stretches))
        object.__setattr__(self,'velocities',tuple(finite(x,'velocity') for x in self.velocities))

    def inventory(self,material):
        return {'mass':material.rho*(self.b-self.a),'momentum':material.rho*self.ds*sum(self.velocities),
                'energy':self.ds*sum(.5*material.rho*v*v+material.law(l)[1] for l,v in zip(self.stretches,self.velocities))}


def face(material,left,right,w):
    finite(w,'material boundary speed'); rows=[]
    for pair in (left,right):
        if len(pair)!=2: raise EnergyError('two primitive face values required')
        l,v=pair; finite(v,'face speed'); tension,stored,c=material.law(l)
        energy=stored+.5*material.rho*v*v
        rows.append(((l,material.rho*v,energy),(-v-w*l,-tension-w*material.rho*v,-tension*v-w*energy),c))
    speed=max(row[2] for row in rows)+abs(w)
    flux=tuple((a+b)/2-speed*(ur-ul)/2 for a,b,ul,ur in zip(rows[0][1],rows[1][1],rows[0][0],rows[1][0]))
    return {'stretch_flux':flux[0],'momentum_flux':flux[1],'energy_flux':flux[2],'speed':speed}


def step(material,state,*,dt,new_a,new_b,left_boundary,right_boundary):
    finite(dt,'dt',positive=True); finite(new_a,'cut'); finite(new_b,'cut')
    if new_b<=new_a: raise EnergyError('material domain exhausted')
    n=len(state.stretches); old_h=state.ds; h=(new_b-new_a)/n
    wa=(new_a-state.a)/dt; wb=(new_b-state.b)/dt
    values=(left_boundary,*tuple(zip(state.stretches,state.velocities)),right_boundary)
    faces=[face(material,values[i],values[i+1],wa+(wb-wa)*i/n) for i in range(n+1)]
    if dt*max(f['speed'] for f in faces)/min(h,old_h)>.5: raise EnergyError('nonlinear ALE CFL exceeds 0.5')
    stretches=tuple((old_h*l+dt*(faces[i]['stretch_flux']-faces[i+1]['stretch_flux']))/h for i,l in enumerate(state.stretches))
    velocities=tuple((old_h*material.rho*v+dt*(faces[i]['momentum_flux']-faces[i+1]['momentum_flux']))/(h*material.rho) for i,v in enumerate(state.velocities))
    new=State(new_a,new_b,stretches,velocities,state.left_position-dt*faces[0]['stretch_flux'])
    if dt*(max(material.law(l)[2] for l in stretches)+max(abs(wa),abs(wb)))/min(h,old_h)>.5:
        raise EnergyError('pickup activates unresolved wave speed; reduce timestep')
    energy_input=dt*(faces[0]['energy_flux']-faces[-1]['energy_flux'])
    return new,{'mass_input':material.rho*((new_b-new_a)-(state.b-state.a)),
                'momentum_input':dt*(faces[0]['momentum_flux']-faces[-1]['momentum_flux']),
                'energy_input':energy_input,
                'numerical_energy_defect':state.inventory(material)['energy']+energy_input-new.inventory(material)['energy'],
                'peak_tension':max(material.law(l)[0] for l in stretches),
                'slack_cells':sum(l<=1 for l in stretches)}


def _nodal_evaluate_scalar(model,state,hardening=0.):
    """R04 cable/connector ownership with the new unilateral material law."""
    material=Material(model.ea,model.density,hardening)
    if len(state.positions)!=model.cells or len(state.velocities)!=model.cells: raise EnergyError('node state size')
    p=(0.,*state.positions); v=(0.,*state.velocities); ds=model.length/model.cells
    masses=(model.density*ds,)*(model.cells-1)+(model.density*ds/2+model.connector_mass,)
    tensions=[]; stored=loss=0.
    for j in range(model.cells):
        stretch=(p[j+1]-p[j])/ds; rate=v[j+1]-v[j]
        elastic,energy,_=material.law(stretch)
        tension=max(0.,elastic+model.cable_viscosity*rate/ds) if stretch>1 else 0.
        tensions.append(tension); stored+=energy*ds
        loss+=(tension-elastic)*rate
    extension=max(0.,model.anchor-p[-1]) if state.retained else 0.
    elastic=model.stiffness*extension
    reaction=max(0.,elastic-model.damping*v[-1]) if extension>0 else 0.
    loss+=(reaction-elastic)*(-v[-1]); termination_energy=.5*model.stiffness*extension*extension
    forces=[(tensions[j+1] if j<model.cells-1 else reaction)-tensions[j] for j in range(model.cells)]
    acceleration=tuple(float(f/mass) for f,mass in zip(forces,masses))
    energy=stored+termination_energy+sum(.5*mass*speed*speed for mass,speed in zip(masses,state.velocities))
    return {'acceleration':acceleration,'energy':float(energy),'loss':loss,'reaction':reaction,
            'termination_energy':termination_energy,'peak_tension':max(tensions),'slack_cells':sum(p[j+1]-p[j]<=ds for j in range(model.cells))}


def nodal_evaluate(model,state,hardening=0.):
    if model.cells<32: return _nodal_evaluate_scalar(model,state,hardening)
    Material(model.ea,model.density,hardening)
    if len(state.positions)!=model.cells or len(state.velocities)!=model.cells: raise EnergyError('node state size')
    p=np.asarray((0.,*state.positions)); v=np.asarray((0.,*state.velocities)); ds=model.length/model.cells
    if not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)): raise EnergyError('nonfinite node')
    stretch=np.diff(p)/ds; rate=np.diff(v)
    if np.min(stretch)<=0: raise EnergyError('nonpositive projected stretch')
    e=np.maximum(0.,stretch-1); elastic=model.ea*e*(1+hardening*e)
    tension=np.where(stretch>1,np.maximum(0.,elastic+model.cable_viscosity*rate/ds),0.)
    stored=ds*model.ea*np.sum(e*e/2+hardening*e**3/3)
    extension=max(0.,model.anchor-float(p[-1])) if state.retained else 0.
    term_elastic=model.stiffness*extension
    reaction=max(0.,term_elastic-model.damping*float(v[-1])) if extension>0 else 0.
    term_energy=.5*model.stiffness*extension*extension
    masses=np.full(model.cells,model.density*ds); masses[-1]=model.density*ds/2+model.connector_mass
    forces=np.diff(np.append(tension,reaction))
    return {'acceleration':tuple(map(float,forces/masses)),
            'energy':float(stored+term_energy+.5*np.sum(masses*v[1:]**2)),
            'loss':float(np.sum((tension-elastic)*rate)+(reaction-term_elastic)*(-v[-1])),
            'reaction':reaction,'termination_energy':term_energy,'peak_tension':float(np.max(tension)),
            'slack_cells':int(np.sum(stretch<=1))}


def nodal_step(model,state,dt,hardening=0.):
    finite(dt,'dt',positive=True)
    first=nodal_evaluate(model,state,hardening)
    ds=model.length/model.cells
    stretches=[(b-a)/ds for a,b in zip((0.,*state.positions[:-1]),state.positions)]
    speed=math.sqrt(model.ea*(1+2*hardening*max(0.,max(stretches)-1))/model.density)
    end_mass=model.density*ds/2+model.connector_mass
    damping_limit=model.density*ds*ds/(4*model.cable_viscosity) if model.cable_viscosity else math.inf
    if dt>.2*min(ds/speed,math.sqrt(end_mass/model.stiffness),damping_limit):
        raise EnergyError('unresolved nonlinear nodal timestep')
    if state.retained and first['reaction']>=model.retention_force:
        state=replace(state,retained=False,release_time=state.time,
                      release_energy=state.release_energy+first['termination_energy'])
        first=nodal_evaluate(model,state,hardening)
    n=model.cells
    def derivative(p,v):
        row=nodal_evaluate(model,replace(state,positions=p,velocities=v),hardening)
        return (*v,*row['acceleration'],row['loss']),row
    y=(*state.positions,*state.velocities,state.heat)
    k1,_=derivative(state.positions,state.velocities)
    def shifted(k,f): return tuple(a+dt*f*b for a,b in zip(y,k))
    s2=shifted(k1,.5); k2,r2=derivative(s2[:n],s2[n:2*n])
    s3=shifted(k2,.5); k3,r3=derivative(s3[:n],s3[n:2*n])
    s4=shifted(k3,1); k4,r4=derivative(s4[:n],s4[n:2*n])
    if state.retained and max(r2['reaction'],r3['reaction'],r4['reaction'])>=model.retention_force:
        if dt<1e-10:
            released=replace(state,retained=False,release_time=state.time,
                             release_energy=state.release_energy+first['termination_energy'])
            return nodal_step(model,released,dt,hardening)
        return nodal_step(model,nodal_step(model,state,dt/2,hardening),dt/2,hardening)
    z=tuple(a+dt*(b+2*c+2*d+e)/6 for a,b,c,d,e in zip(y,k1,k2,k3,k4))
    result=replace(state,positions=z[:n],velocities=z[n:2*n],heat=z[-1],time=state.time+dt)
    nodal_evaluate(model,result,hardening)
    return result
