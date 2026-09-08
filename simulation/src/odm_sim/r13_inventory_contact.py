"""Ideal inventory impulse with a simultaneous retained-guide friction law.

Post-impact Coulomb admissibility is different from force-mode selection at
the pre-impact velocity. Finite motor/brake forces do not supply impulses.
This kernel does not localize, hold or release a time-evolving boundary.
"""
import numpy as np
from . import r13_common_assembly as common
from . import r13_coulomb_modes as modes
from . import r13_inventory_impact as prior
from .stage12a2_energy_ports import finite,EnergyError


def solve(matrix,constraint,velocity,boundary,incidence,normal_map,weights,mu_static,mu_kinetic,max_modes=30000):
    v=np.asarray(velocity,dtype=float); mass=np.asarray(matrix,dtype=float); c=np.asarray(constraint,dtype=float)
    j=np.asarray(incidence,dtype=float); na=np.asarray(normal_map,dtype=float); weights=np.asarray(weights,dtype=float)
    n=len(v); count=len(weights)
    finite(mu_static,'impulsive static friction',nonnegative=True); finite(mu_kinetic,'impulsive kinetic friction',nonnegative=True)
    if mu_kinetic>mu_static or j.shape!=(n,count) or na.shape!=(count,n) or count>16 or np.any(weights<=0): raise EnergyError('invalid impulsive guide contact dimensions/capacities')
    if any(not np.all(np.isfinite(x)) for x in (v,mass,c,j,na,weights)): raise EnergyError('nonfinite impulse system')
    if not isinstance(boundary,prior.Boundary) or boundary.coordinate>=n: raise EnergyError('invalid impulse boundary')
    if type(max_modes) is not int or max_modes<1: raise EnergyError('invalid impulsive mode budget')
    # Also validates mass and existing bilateral constraints.
    common.solve(mass,mass@v,c,c@v,np.zeros(n))
    outward=(-1. if boundary.side=='empty' else 1.)*v[boundary.coordinate]
    if outward<=0:
        return {'velocity':v.copy(),'active':False,'inventory_impulse':0.,'contact_impulses':np.zeros(count),
                'normal_impulses':np.zeros(count),'constraint_impulses':np.zeros(len(c)),
                'unresolved_impact_loss':0.,'constraint_work':0.,'force_residual':0.,'energy_residual':0.,'modes':()}
    stop=np.eye(n)[boundary.coordinate:boundary.coordinate+1]
    combined=np.vstack((c,stop)); target=np.r_[c@v,-boundary.restitution*v[boundary.coordinate]]
    base=common.solve(mass,mass@v,combined,target,np.zeros(n))
    static=mu_static*weights; kinetic=mu_kinetic*weights; n0=-na@v
    options=[(2,) if cap==0 else (0,1,-1) for cap in static]
    for tried,selected in enumerate(modes.ordered_modes(options),1):
        if tried>max_modes: raise EnergyError('impulsive mode budget exhausted; no physical verdict')
        candidate=modes.fixed_mode(base['mobility'],base['acceleration'],j,n0,na,static,kinetic,np.zeros(count),selected) if count else {'acceleration':base['acceleration'],'forces':np.zeros(0),'normal':np.zeros(0)}
        if candidate is None: continue
        after=candidate['acceleration']; slip=j.T@after; normal=na@(after-v)
        tolerance=1e-11*max(1.,float(np.max(abs(v))))
        if count and np.min(normal)<-1e-12: continue
        if any((mode in (-1,1) and mode*slip[k]<-tolerance) or (mode==0 and abs(slip[k])>tolerance) for k,mode in enumerate(selected)): continue
        solved=common.solve(mass,mass@v+j@candidate['forces'],combined,target,np.zeros(n))
        after=solved['acceleration']; impulse=solved['reactions']; normal=na@(after-v)
        if count and np.min(normal)<-1e-12: continue
        slip=j.T@after
        if any((mode in (-1,1) and mode*slip[k]<-tolerance) or (mode==0 and abs(slip[k])>tolerance) for k,mode in enumerate(selected)): continue
        if any((mode==0 and abs(candidate['forces'][k])>static[k]*max(0.,normal[k])+1e-11) or
               (mode in (-1,1) and abs(candidate['forces'][k]+mode*kinetic[k]*normal[k])>1e-11) for k,mode in enumerate(selected)): continue
        constraint_work=float(.5*(c@(v+after))@impulse[:-1])
        loss=float(.5*v@mass@v-.5*after@mass@after+constraint_work)
        if loss<-1e-11: continue
        residual=float(np.linalg.norm(mass@(after-v)-c.T@impulse[:-1]-stop[0]*impulse[-1]-j@candidate['forces']))
        if residual>1e-9*max(1.,float(np.linalg.norm(mass@v))): continue
        return {'velocity':after,'active':True,'inventory_impulse':float(impulse[-1]),'contact_impulses':candidate['forces'],
                'normal_impulses':normal,'constraint_impulses':impulse[:-1],'unresolved_impact_loss':max(0.,loss),
                'constraint_work':constraint_work,'force_residual':residual,'energy_residual':float(.5*after@mass@after-.5*v@mass@v+max(0.,loss)-constraint_work),
                'modes':selected,'modes_tested':tried,'maximum_post_slip':float(np.max(abs(j.T@after))) if count else 0.}
    raise EnergyError('no passive retained-guide inventory impulse')


def assembled(model,state,boundary,contact=None):
    """Use the current common body/rotor/material inertia, not a point-mass reel."""
    from . import r13_articulated_hybrid as runtime
    from . import r13_sliding_traction as sliding
    from dataclasses import replace
    config=model.contact if contact is None else contact
    if boundary.coordinate!=15: raise EnergyError('assembled inventory stop must act on stored material length')
    if config.order<model.material.arc_degree+1: raise EnergyError('underresolved impulsive contact field')
    raw=runtime.physical.assemble(model.material,state.material,state.lower,model.body,rotors=model.rotors,
                                  speeds=state.rotor_speeds,torques=(0.,)*len(model.rotors),receiver=model.receiver,pads=model.pads)
    lm,ls,r,_=runtime.world.local_view(model.material,state.material); n=len(ls.v); size=len(raw['velocity'])
    transform=runtime.world.velocity_transform(lm,r)
    sampled=replace(lm,cable=replace(lm.cable,quadrature_order=config.order))
    ports=sliding.ports(sampled,ls); j=np.zeros((size,len(ports))); na=np.zeros((len(ports),size))
    for k,p in enumerate(ports):
        j[:n,k]=transform.T@p['incidence']; na[k,:n]=p['normal_acceleration']@transform
    row=solve(raw['mass'],raw['constraint'],raw['velocity'],boundary,j,na,[p['length_weight'] for p in ports],config.mu_static,config.mu_kinetic)
    delta=row['velocity']-raw['velocity']
    fine=[float(p['normal_acceleration']@transform@delta[:n]) for p in sliding.ports(lm,ls)]
    if min(fine)<-1e-12: raise EnergyError('inventory impulse loses guide contact between force points')
    row['fine_normal_impulses']=fine; row['mass']=raw['mass']; row['before_velocity']=raw['velocity']
    return row
