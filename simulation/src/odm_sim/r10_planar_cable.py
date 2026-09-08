"""Planar nodal ALE cable with gravity and a passive distributed plane contact.

Upwind material transport is first order. Its energy discrepancy is numerical
error, not material damping. Fixed ends currently require zero cut speed.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Model:
    dimension: int = 2
    cells: int = 16
    ea: float = 100.
    rho: float = .2
    viscosity: float = .01
    hardening: float = 0.
    gravity: tuple = (0.,-9.80665)
    floor: float | None = None
    floor_axis: int = 1
    contact_stiffness: float = 1000.
    contact_damping: float = 2.
    pinned: tuple = (False,False)

    def __post_init__(self):
        if type(self.cells) is not int or not 2<=self.cells<=512: raise EnergyError('invalid cells')
        if self.dimension not in (2,3) or len(self.gravity)!=self.dimension: raise EnergyError('gravity dimension mismatch')
        if type(self.floor_axis) is not int or not 0<=self.floor_axis<self.dimension: raise EnergyError('invalid floor axis')
        for x in self.gravity: finite(x,'gravity')
        for name in ('ea','rho','contact_stiffness'): finite(getattr(self,name),name,positive=True)
        for name in ('viscosity','hardening','contact_damping'): finite(getattr(self,name),name,nonnegative=True)
        if self.floor is not None: finite(self.floor,'floor')
        if len(self.pinned)!=2 or any(type(x) is not bool for x in self.pinned): raise EnergyError('invalid endpoint constraints')


@dataclass(frozen=True)
class State:
    a: float
    b: float
    positions: tuple
    velocities: tuple
    time: float = 0.
    heat: float = 0.
    work: float = 0.
    transport_energy: float = 0.
    impulse: tuple = (0.,0.)
    angular_impulse: tuple = (0.,0.,0.)


def evaluate(model,state,wa=0.,wb=0.,end_forces=((0.,0.),(0.,0.))):
    n=model.cells; dim=model.dimension; p=np.asarray(state.positions,dtype=float); v=np.asarray(state.velocities,dtype=float)
    if p.shape!=(n+1,dim) or v.shape!=p.shape or not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)): raise EnergyError('invalid cable state')
    finite(state.a,'lower cut'); finite(state.b,'upper cut')
    if state.b<=state.a: raise EnergyError('material exhausted')
    if len(state.impulse)!=dim or len(state.angular_impulse)!=3: raise EnergyError('impulse dimension mismatch')
    for value in (wa,wb,state.time,state.heat,state.work,state.transport_energy,*state.impulse,*state.angular_impulse): finite(value,'state or feed')
    external=np.asarray(end_forces,dtype=float)
    if external.shape!=(2,dim) or not np.all(np.isfinite(external)): raise EnergyError('invalid force ports')
    if any(pin and (w!=0 or np.linalg.norm(v[j])>1e-12) for pin,w,j in zip(model.pinned,(wa,wb),(0,-1))):
        raise EnergyError('pinned endpoint requires zero cut and material velocity')
    h=(state.b-state.a)/n; weights=np.ones(n+1); weights[[0,-1]]=.5
    measure=h*weights; masses=model.rho*measure
    edges=np.diff(p,axis=0); lengths=np.linalg.norm(edges,axis=1)
    if np.min(lengths)<=1e-12: raise EnergyError('collapsed cable segment')
    unit=edges/lengths[:,None]; stretch=lengths/h; e=np.maximum(0.,stretch-1)
    rate=np.sum(np.diff(v,axis=0)*unit,axis=1)
    elastic=model.ea*e*(1+model.hardening*e)
    tensions=np.where(e>0,np.maximum(0.,elastic+model.viscosity*rate/h),0.)
    element_forces=tensions[:,None]*unit
    force=np.zeros_like(p); force[:-1]+=element_forces; force[1:]-=element_forces
    loss=float(np.sum((tensions-elastic)*rate))
    gravity=np.array(model.gravity); force+=masses[:,None]*gravity
    contact_force=np.zeros_like(p); contact_energy=np.zeros(n+1)
    if model.floor is not None:
        axis=model.floor_axis
        penetration=np.maximum(0.,model.floor-p[:,axis]); spring=model.contact_stiffness*penetration
        normal=np.where(penetration>0,np.maximum(0.,spring-model.contact_damping*v[:,axis]),0.)
        contact_force[:,axis]=measure*normal; force+=contact_force
        loss+=float(np.sum(measure*(normal-spring)*(-v[:,axis])))
        contact_energy=.5*model.contact_stiffness*penetration**2
    extra=model.additional_terms(state) if hasattr(model,'additional_terms') else None
    if extra is not None:
        force+=extra['force']; contact_force+=extra['external_force']; loss+=extra['loss']
    force[0]+=external[0]; force[-1]+=external[1]
    w=np.linspace(wa,wb,n+1); faces=np.concatenate(([wa],(w[:-1]+w[1:])/2,[wb]))
    donors=np.where(faces[1:-1,None]>=0,v[1:],v[:-1])
    flow=model.rho*faces[:,None]*np.vstack((v[0],donors,v[-1]))
    dm=model.rho*(wb-wa)/n*weights
    acceleration=(force+np.diff(flow,axis=0)-dm[:,None]*v)/masses[:,None]
    gradient=edges/h
    upwind=np.vstack((gradient[0],np.where(w[1:-1,None]>=0,gradient[1:],gradient[:-1]),gradient[-1]))
    position_rate=v+w[:,None]*upwind
    reaction=np.zeros_like(external)
    for pin,j,k in ((model.pinned[0],0,0),(model.pinned[1],-1,1)):
        if pin:
            reaction[k]=-masses[j]*acceleration[j]; acceleration[j]=0.; position_rate[j]=0.
    strain_energy=model.ea*(e*e/2+model.hardening*e**3/3)
    energy=float(np.sum(measure*(.5*model.rho*np.sum(v*v,axis=1)-model.rho*(p@gravity)+contact_energy))+h*np.sum(strain_energy))
    if extra is not None: energy+=extra['energy']
    boundary_ref=np.array((strain_energy[0],strain_energy[-1]))+model.rho*(.5*np.sum(v[[0,-1]]**2,axis=1)-p[[0,-1]]@gravity)+contact_energy[[0,-1]]
    transport=float(wb*boundary_ref[1]-wa*boundary_ref[0])
    work=float(np.sum((external+reaction)*v[[0,-1]]))
    if extra is not None: work+=extra.get('work',0.)
    impulse=np.sum(masses)*gravity+np.sum(contact_force,axis=0)+np.sum(external+reaction,axis=0)+flow[-1]-flow[0]
    def embed(values): return values if dim==3 else np.column_stack((values,np.zeros(len(values))))
    external_nodal=masses[:,None]*gravity+contact_force
    external_nodal[0]+=external[0]+reaction[0]; external_nodal[-1]+=external[1]+reaction[-1]
    angular=np.sum(np.cross(embed(p),embed(external_nodal)),axis=0)
    angular+=np.cross(embed(p[[-1]])[0],embed(flow[[-1]])[0])-np.cross(embed(p[[0]])[0],embed(flow[[0]])[0])
    return {'position_rate':position_rate,'acceleration':acceleration,'energy':energy,'loss':loss,'work':work,'transport':transport,
            'impulse_rate':impulse,'mass':float(np.sum(masses)),'momentum':np.sum(masses[:,None]*v,axis=0),
            'peak_tension':float(np.max(tensions)),'maximum_strain':float(np.max(e)),'contact_force':np.sum(contact_force,axis=0),
            'angular_momentum':np.sum(np.cross(embed(p),embed(masses[:,None]*v)),axis=0),'angular_impulse_rate':angular,
            'extra_dt_limit':extra.get('dt_limit',math.inf) if extra is not None else math.inf}


def _differential_step(model,state,dt,*,wa=0.,wb=0.,end_forces=((0.,0.),(0.,0.))):
    finite(dt,'dt',positive=True); row=evaluate(model,state,wa,wb,end_forces)
    n=model.cells; dim=model.dimension; size=dim*(n+1); h=min(state.b-state.a,state.b-state.a+(wb-wa)*dt)/n
    if h<=0: raise EnergyError('material domain exhausted')
    speed=math.sqrt(model.ea*(1+2*model.hardening*row['maximum_strain'])/model.rho)+max(abs(wa),abs(wb))
    limits=[h/speed,math.sqrt(model.rho/model.contact_stiffness)]
    if model.viscosity: limits.append(model.rho*h*h/(4*model.viscosity))
    if model.contact_damping: limits.append(model.rho/model.contact_damping)
    if dt>.15*min(limits): raise EnergyError('unresolved ALE cable/contact timestep')
    if dt>row['extra_dt_limit']: raise EnergyError('unresolved additional contact/bending timestep')
    y=np.concatenate((np.asarray(state.positions).ravel(),np.asarray(state.velocities).ravel(),
                      (state.heat,state.work,state.transport_energy,*state.impulse,*state.angular_impulse)))
    def derivative(value,fraction):
        temp=replace(state,a=state.a+wa*dt*fraction,b=state.b+wb*dt*fraction,
                     time=state.time+dt*fraction,
                     positions=tuple(map(tuple,value[:size].reshape(-1,dim))),velocities=tuple(map(tuple,value[size:2*size].reshape(-1,dim))))
        r=evaluate(model,temp,wa,wb,end_forces)
        return np.concatenate((r['position_rate'].ravel(),r['acceleration'].ravel(),(r['loss'],r['work'],r['transport'],*r['impulse_rate'],*r['angular_impulse_rate'])))
    k1=derivative(y,0); k2=derivative(y+dt*k1/2,.5); k3=derivative(y+dt*k2/2,.5); k4=derivative(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    result=replace(state,a=state.a+wa*dt,b=state.b+wb*dt,time=state.time+dt,
                   positions=tuple(tuple(map(float,x)) for x in z[:size].reshape(-1,dim)),velocities=tuple(tuple(map(float,x)) for x in z[size:2*size].reshape(-1,dim)),
                   heat=float(z[-(dim+6)]),work=float(z[-(dim+5)]),transport_energy=float(z[-(dim+4)]),impulse=tuple(map(float,z[-(dim+3):-3])),angular_impulse=tuple(map(float,z[-3:])))
    evaluate(model,result,wa,wb,end_forces)
    return result


def remap(model,state,a,b):
    """Conservative dual-cell momentum remap and piecewise-linear geometry.

    Boundary continuation is constant velocity/strain and linear geometry.
    Flux energy is integrated from the old represented fields, independently
    of the new kinetic/strain energy; their difference is never made into heat.
    """
    if any(model.pinned): raise EnergyError('moving-material pinned guide requires its dedicated interface')
    if b<=a: raise EnergyError('material exhausted')
    n=model.cells; old=np.linspace(state.a,state.b,n+1); new=np.linspace(a,b,n+1)
    old_dual=np.concatenate(([state.a],(old[:-1]+old[1:])/2,[state.b]))
    new_dual=np.concatenate(([a],(new[:-1]+new[1:])/2,[b]))
    lo=new_dual[:-1,None]; hi=new_dual[1:,None]
    overlap=np.maximum(0.,np.minimum(hi,old_dual[None,1:])-np.maximum(lo,old_dual[None,:-1]))
    left=np.maximum(0.,np.minimum(new_dual[1:],state.a)-new_dual[:-1])
    right=np.maximum(0.,new_dual[1:]-np.maximum(new_dual[:-1],state.b))
    p=np.asarray(state.positions); v=np.asarray(state.velocities)
    new_v=(overlap@v+left[:,None]*v[0]+right[:,None]*v[-1])/np.diff(new_dual)[:,None]
    new_p=np.column_stack([np.interp(new,old,p[:,j]) for j in range(model.dimension)])
    for mask,edge,index in ((new<state.a,(p[1]-p[0])/(old[1]-old[0]),0),(new>state.b,(p[-1]-p[-2])/(old[-1]-old[-2]),-1)):
        new_p[mask]=p[index]+(new[mask]-old[index])[:,None]*edge
    def constant_integral(bounds,values,lower,upper):
        lengths=np.maximum(0.,np.minimum(upper,bounds[1:])-np.maximum(lower,bounds[:-1]))
        return float(lengths@values+max(0.,min(upper,bounds[0])-lower)*values[0]+max(0.,upper-max(lower,bounds[-1]))*values[-1])
    def linear_primitive(x,values):
        sums=np.concatenate(([0.],np.cumsum(np.diff(old)*(values[:-1]+values[1:])/2)))
        k=max(0,min(n-1,int(np.searchsorted(old,x)-1))); dx=x-old[k]
        return float(sums[k]+values[k]*dx+.5*(values[k+1]-values[k])/(old[k+1]-old[k])*dx*dx)
    h=(state.b-state.a)/n; stretch=np.linalg.norm(np.diff(p,axis=0),axis=1)/h; e=np.maximum(0.,stretch-1)
    strain=model.ea*(e*e/2+model.hardening*e**3/3); kinetic=.5*model.rho*np.sum(v*v,axis=1)
    potential=-model.rho*(p@np.asarray(model.gravity))
    if model.floor is not None: potential+=.5*model.contact_stiffness*np.maximum(0.,model.floor-p[:,model.floor_axis])**2
    extra=model.additional_terms(state) if hasattr(model,'additional_terms') else None
    def field_energy(lower,upper):
        energy=constant_integral(old,strain,lower,upper)+constant_integral(old_dual,kinetic,lower,upper)+linear_primitive(upper,potential)-linear_primitive(lower,potential)
        if extra is not None: energy+=constant_integral(old_dual,extra['reference_energy'],lower,upper)
        return energy
    flux=field_energy(a,b)-field_energy(state.a,state.b)
    old_momentum=model.rho*np.sum(np.diff(old_dual)[:,None]*v,axis=0)
    new_momentum=model.rho*np.sum(np.diff(new_dual)[:,None]*new_v,axis=0)
    p3=p if model.dimension==3 else np.column_stack((p,np.zeros(n+1)))
    v3=v if model.dimension==3 else np.column_stack((v,np.zeros(n+1)))
    angular_density=model.rho*np.cross(p3,v3)
    angular_flux=np.array([constant_integral(old_dual,angular_density[:,j],a,b)-constant_integral(old_dual,angular_density[:,j],state.a,state.b) for j in range(3)])
    return replace(state,a=a,b=b,positions=tuple(tuple(map(float,x)) for x in new_p),velocities=tuple(tuple(map(float,x)) for x in new_v),
                   transport_energy=state.transport_energy+flux,impulse=tuple(map(float,np.asarray(state.impulse)+new_momentum-old_momentum)),
                   angular_impulse=tuple(map(float,np.asarray(state.angular_impulse)+angular_flux)))


def step(model,state,dt,*,wa=0.,wb=0.,end_forces=((0.,0.),(0.,0.))):
    """Owned scheme: physical half-step, conservative remap, physical half-step."""
    finite(dt,'dt',positive=True); finite(wa,'lower feed'); finite(wb,'upper feed')
    if wa==0 and wb==0: return _differential_step(model,state,dt,end_forces=end_forces)
    h=min(state.b-state.a,state.b-state.a+(wb-wa)*dt)/model.cells
    if h<=0 or dt*max(abs(wa),abs(wb))>.25*h: raise EnergyError('unresolved remap or exhausted inventory')
    half=_differential_step(model,state,dt/2,end_forces=end_forces)
    mapped=remap(model,half,state.a+wa*dt,state.b+wb*dt)
    return _differential_step(model,mapped,dt/2,end_forces=end_forces)
