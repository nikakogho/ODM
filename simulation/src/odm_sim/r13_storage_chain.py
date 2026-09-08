"""Closed helical-storage/feed/finite-arc/active-rope inertia reference.

Seventeen base coordinates retain the spatial reference layout and add stored
material length and storage-spool angle; higher-degree arc maps append internal
material controls. The storage exit point is a dynamic
mesh point constrained to the actual partial-turn helix. Its material slope
matches the wound strand, avoiding a hidden velocity jump during transfer.
This remains a low-order reference, not supported-runtime enablement.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from . import r13_spatial_ale as spatial
from . import r13_wound_geometry as winding
from . import r13_arc_material as arc_material
from . import r13_hermite_span as hermite
from .stage12a2_energy_ports import finite, EnergyError

SIZE=17


@dataclass(frozen=True)
class Model:
    cable: spatial.Model
    storage: winding.Helix
    storage_offset: tuple = (.15,-.15,0.)
    storage_core_inertia: float = .001
    arc_degree: int = 1
    span_cells: int = 1
    numerical_backend: str = 'reference'
    def __post_init__(self):
        if self.storage.density!=self.cable.density: raise EnergyError('one material density required')
        if len(self.storage_offset)!=3: raise EnergyError('storage mount needs three coordinates')
        for x in self.storage_offset: finite(x,'storage offset')
        finite(self.storage_core_inertia,'storage core inertia',positive=True)
        if type(self.arc_degree) is not int or self.arc_degree not in (1,2,4,8): raise EnergyError('arc degree must be 1, 2, 4 or 8')
        if type(self.span_cells) is not int or self.span_cells not in (1,2,4,8): raise EnergyError('span cells must be 1, 2, 4 or 8')
        if self.numerical_backend not in ('reference','compiled'): raise EnergyError('unknown material numerical backend')
        if self.numerical_backend=='compiled' and self.cable.elastic_quadrature!='resolved': raise EnergyError('compiled material requires resolved elastic quadrature')


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    time: float = 0.
    work: float = 0.
    constraint_work: float = 0.


def coordinate_count(model): return 16+model.arc_degree+12*(model.span_cells-1)


def internal_node_indices(model): return range(16+model.arc_degree,coordinate_count(model),6)


def arc_controls(model,q): return (q[12],*q[17:16+model.arc_degree],q[13])


def minimum_interval(model,q):
    controls=arc_controls(model,q)
    return min((q[12]-q[15])/model.span_cells,min(b-a for a,b in zip(controls,controls[1:]))/model.arc_degree,(model.cable.length-q[13])/model.span_cells)


def validate(model,state):
    size=coordinate_count(model)
    if len(state.q)!=size or len(state.v)!=size: raise EnergyError('storage-chain coordinate count disagrees with arc degree')
    for x in (*state.q,*state.v,state.time,state.work,state.constraint_work): finite(x,'storage-chain state')
    if state.time<0: raise EnergyError('negative storage-chain time')
    w=state.q[15]; winding.validate_length(model.storage,w)
    if not 0<w<state.q[12]<state.q[13]<model.cable.length: raise EnergyError('finite storage-chain span exhausted')
    if np.linalg.norm(state.q[9:12])>=math.pi-.1: raise EnergyError('rotation chart requires a resolved rebase')
    arc_material.validate(arc_controls(model,state.q))


def storage_point(model,q,frame=None):
    r,j=spatial.rotation(q[9:12]) if frame is None else frame
    c=np.cos(q[16]); s=np.sin(q[16]); rz=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
    p,t=winding.point(model.storage,q[15]); local=rz@p; tangent=r@rz@t
    offset=r@(np.asarray(model.storage_offset)+local); point=q[3:6]+offset
    geom=np.zeros((3,len(q)),dtype=q.dtype); geom[:,3:6]=np.eye(3); geom[:,9:12]=-spatial.skew(offset)@j
    geom[:,15]=tangent; geom[:,16]=r@np.cross((0.,0.,1.),local)
    slope=np.zeros((3,len(q)),dtype=q.dtype); slope[:,9:12]=-spatial.skew(tangent)@j
    u=q[15]/model.storage.arc_per_radian
    curvature=np.array((-model.storage.radius*np.cos(u),-model.storage.radius*np.sin(u),0.))/model.storage.arc_per_radian**2
    slope[:,15]=r@rz@curvature; slope[:,16]=r@rz@np.cross((0.,0.,1.),t)
    return point,geom,tangent,slope


def arc_point(model,q,u,frame=None):
    p,g,_,t,n=spatial.arc_point(model.cable,q[:15],u,frame)
    geom=np.zeros((3,len(q)),dtype=g.dtype); geom[:,:15]=g
    material=geom.copy(); row,indices=arc_parameters(model,q,u)
    for index,value in zip(indices,row['label_gradient']): material[:,index]-=row['stretch']*value*t
    return p,geom,material,t,n


def arc_parameters(model,q,u):
    indices=(12,*range(17,16+model.arc_degree),13)
    return arc_material.raw_evaluate(q[list(indices)],u,model.cable.radius*model.cable.wrap_angle,model.cable.ea),indices


def _feed_single(model,q,u,frame=None):
    frame=spatial.rotation(q[9:12]) if frame is None else frame
    _,_,t0,d0=storage_point(model,q,frame); p1,g1,_,t1,_=arc_point(model,q,0.,frame)
    row,indices=arc_parameters(model,q,0.); stretch=row['stretch']
    d1=np.zeros((3,len(q)),dtype=q.dtype); d1[:,9:12]=-stretch*spatial.skew(t1)@frame[1]
    for index,value in zip(indices,row['stretch_gradient']): d1[:,index]=value*t1
    t1=stretch*t1
    h=q[12]-q[15]; dh=np.zeros(len(q)); dh[12]=1.; dh[15]=-1.
    h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u; h01=-2*u**3+3*u*u; h11=u**3-u*u
    p0=q[:3]; g0=np.zeros((3,len(q)),dtype=q.dtype); g0[:,:3]=np.eye(3)
    point=h00*p0+h10*h*t0+h01*p1+h11*h*t1
    geom=h00*g0+h10*(h*d0+np.outer(t0,dh))+h01*g1+h11*(h*d1+np.outer(t1,dh))
    xu=(6*u*u-6*u)*p0+(3*u*u-4*u+1)*h*t0+(-6*u*u+6*u)*p1+(3*u*u-2*u)*h*t1
    material=geom.copy(); material[:,15]-=xu*(1-u)/h; material[:,12]-=xu*u/h
    return point,geom,material,xu/h


def _active_single(model,q,u,frame=None):
    frame=spatial.rotation(q[9:12]) if frame is None else frame
    p,g,_,t,_=arc_point(model,q,1.,frame); row,indices=arc_parameters(model,q,1.); stretch=row['stretch']
    derivative=np.zeros((3,len(q)),dtype=q.dtype); derivative[:,9:12]=-stretch*spatial.skew(t)@frame[1]
    for index,value in zip(indices,row['stretch_gradient']): derivative[:,index]=value*t
    t=stretch*t; h=model.cable.length-q[13]
    h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u; h01=-2*u**3+3*u*u; h11=u**3-u*u
    end=np.zeros((3,len(q)),dtype=q.dtype); end[:,6:9]=np.eye(3)
    point=(h00-h11)*p+(h01+h11)*q[6:9]+h10*h*t
    geom=(h00-h11)*g+(h01+h11)*end+h10*h*derivative; geom[:,13]-=h10*t
    xu=(3*u*u-4*u)*p+(-3*u*u+4*u)*q[6:9]+(3*u*u-4*u+1)*h*t
    material=geom.copy(); material[:,13]-=xu*(1-u)/h
    return point,geom,material,xu/h


def span_data(model,q,side,frame=None):
    frame=spatial.rotation(q[9:12]) if frame is None else frame
    cells=model.span_cells; n=len(q); p=np.zeros((cells+1,3),dtype=q.dtype); t=p.copy()
    g=np.zeros((cells+1,3,n),dtype=q.dtype); d=g.copy(); da=np.zeros(n); db=np.zeros(n)
    u=0. if side=='feed' else 1.
    point,geom,_,tangent,_=arc_point(model,q,u,frame); row,indices=arc_parameters(model,q,u)
    arc_tangent=row['stretch']*tangent; arc_derivative=np.zeros((3,n),dtype=q.dtype)
    arc_derivative[:,9:12]=-row['stretch']*spatial.skew(tangent)@frame[1]
    for index,value in zip(indices,row['stretch_gradient']): arc_derivative[:,index]=value*tangent
    if side=='feed':
        p[0]=q[:3]; g[0,:,:3]=np.eye(3); _,_,t[0],d[0]=storage_point(model,q,frame)
        p[-1]=point; g[-1]=geom; t[-1]=arc_tangent; d[-1]=arc_derivative
        a=q[15]; b=q[12]; da[15]=1.; db[12]=1.; offset=16+model.arc_degree
    elif side=='active':
        p[0]=point; g[0]=geom; t[0]=arc_tangent; d[0]=arc_derivative
        p[-1]=q[6:9]; g[-1,:,6:9]=np.eye(3); h=model.cable.length-q[13]
        t[-1]=(p[-1]-point)/h; d[-1]=(g[-1]-geom)/h; d[-1,:,13]+=t[-1]/h
        a=q[13]; b=model.cable.length; da[13]=1.; offset=16+model.arc_degree+6*(cells-1)
    else: raise EnergyError('unknown distributed span')
    for k in range(1,cells):
        index=offset+6*(k-1); p[k]=q[index:index+3]; t[k]=q[index+3:index+6]
        g[k,:,index:index+3]=np.eye(3); d[k,:,index+3:index+6]=np.eye(3)
    return p,t,g,d,a,b,da,db


def _distributed_point(model,q,u,side,frame):
    cell=min(model.span_cells-1,int(np.floor(np.real(u)*model.span_cells)))
    row=hermite.point(*span_data(model,q,side,frame),cell,u*model.span_cells-cell)
    return row['point'],row['geometric'],row['material'],row['tangent']


def feed_point(model,q,u,frame=None):
    return _feed_single(model,q,u,frame) if model.span_cells==1 else _distributed_point(model,q,u,'feed',frame)


def active_point(model,q,u,frame=None):
    return _active_single(model,q,u,frame) if model.span_cells==1 else _distributed_point(model,q,u,'active',frame)


def tangent_function(model,q,side,frame):
    """Exact Hermite tangent with stage geometry computed once, no state cache."""
    if side=='feed':
        _,_,t0,_=storage_point(model,q,frame); p1,_,_,t1,_=arc_point(model,q,0.,frame)
        t1=arc_parameters(model,q,0.)[0]['stretch']*t1; p0=q[:3]; h=q[12]-q[15]
        return lambda u: ((6*u*u-6*u)*p0+(3*u*u-4*u+1)*h*t0+(-6*u*u+6*u)*p1+(3*u*u-2*u)*h*t1)/h
    if side=='active':
        p,_,_,t,_=arc_point(model,q,1.,frame); t=arc_parameters(model,q,1.)[0]['stretch']*t; h=model.cable.length-q[13]
        return lambda u: ((3*u*u-4*u)*p+(-3*u*u+4*u)*q[6:9]+(3*u*u-4*u+1)*h*t)/h
    raise EnergyError('unknown Hermite span')


def integrals(model,q,*,fast=True,velocity=None):
    """Same material partition supplies both M(q) and potential energy."""
    q=np.asarray(q,dtype=np.result_type(np.asarray(q).dtype,float)); frame=spatial.rotation(q[9:12]); r,j=frame
    matrix=np.zeros((len(q),len(q)),dtype=q.dtype) if velocity is None else 0.
    if velocity is not None:
        velocity=np.asarray(velocity)
        if velocity.shape!=q.shape or not np.all(np.isfinite(velocity)): raise EnergyError('invalid scalar kinetic velocity')
    potential=0.; g=np.asarray(model.cable.gravity)
    nodes,weights=spatial.quadrature(model.cable.quadrature_order)
    for func,h in ((feed_point,q[12]-q[15]),(active_point,model.cable.length-q[13])):
        if model.span_cells>1 or model.numerical_backend=='compiled':
            if model.cable.elastic_quadrature!='resolved': raise EnergyError('distributed spans require resolved taut quadrature')
            method=hermite.integrals
            if model.numerical_backend=='compiled':
                from .r13_compiled_hermite import integrals as method
            mm,vv=method(*span_data(model,q,'feed' if func is feed_point else 'active',frame),model.cable.density,model.cable.ea,model.cable.gravity,model.cable.quadrature_order,velocity)
            matrix+=mm; potential+=vv
            continue
        for u,w in zip(nodes,weights):
            p,_,b,t=func(model,q,u,frame); strain=np.sqrt(t@t)-1
            if velocity is None: matrix+=model.cable.density*h*w*b.T@b
            else:
                speed=b@velocity; matrix+=.5*model.cable.density*h*w*(speed@speed)
            if model.cable.elastic_quadrature=='fixed' and np.real(strain)>0: potential+=.5*model.cable.ea*h*w*strain*strain
            potential-=model.cable.density*h*w*(g@p)
        if model.cable.elastic_quadrature=='resolved':
            tangent=tangent_function(model,q,'feed' if func is feed_point else 'active',frame) if fast else lambda u: func(model,q,u,frame)[3]
            potential+=spatial.taut.elastic_integral(tangent,model.cable.ea,h,nodes,weights)
    for u,w in zip(nodes,weights):
        p,_,b,_,_=arc_point(model,q,u,frame)
        row,_=arc_parameters(model,q,u); measure=row['measure']
        if velocity is None: matrix+=model.cable.density*measure*w*b.T@b
        else:
            speed=b@velocity; matrix+=.5*model.cable.density*measure*w*(speed@speed)
        if model.cable.elastic_quadrature=='fixed': potential+=w*row['elastic_density_du']
        potential-=model.cable.density*measure*w*(g@p)
    if model.cable.elastic_quadrature=='resolved':
        _,indices=arc_parameters(model,q,0.)
        potential+=arc_material.elastic_integral(q[list(indices)],model.cable.radius*model.cable.wrap_angle,model.cable.ea,nodes,weights)
    inertia=j.T@(r@np.diag(model.cable.carrier_inertia)@r.T)@j
    if velocity is None:
        matrix[3:6,3:6]+=model.cable.carrier_mass*np.eye(3)
        matrix[6:9,6:9]+=model.cable.right_mass*np.eye(3)
        matrix[9:12,9:12]+=inertia
    else:
        matrix+=.5*model.cable.carrier_mass*(velocity[3:6]@velocity[3:6])+.5*model.cable.right_mass*(velocity[6:9]@velocity[6:9])+.5*velocity[9:12]@inertia@velocity[9:12]
    potential-=model.cable.carrier_mass*(g@q[3:6])+model.cable.right_mass*(g@q[6:9])
    axis=r@np.array((0.,0.,1.))
    for index,inertia in ((14,model.cable.rotor_inertia),(16,model.storage_core_inertia)):
        spin=np.zeros(len(q),dtype=q.dtype); spin[9:12]=axis@j; spin[index]=1.
        if velocity is None: matrix+=inertia*np.outer(spin,spin)
        else: matrix+=.5*inertia*(spin@velocity)**2
    stored=winding.raw_kinetic_matrix(model.storage,q[15],q[16],model.storage_offset)
    transform=np.zeros((7,len(q)),dtype=q.dtype); transform[:3,3:6]=r.T; transform[3:6,9:12]=r.T@j; transform[6,16]=1.
    if velocity is None: matrix+=transform.T@stored@transform
    else:
        speed=transform@velocity; matrix+=.5*speed@stored@speed
    mass,first,_=winding.raw_moments(model.storage,q[15]); c=np.cos(q[16]); s=np.sin(q[16]); rz=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
    potential-=g@(mass*q[3:6]+r@(mass*np.asarray(model.storage_offset)+rz@first))
    return matrix,potential


def constraint(model,q):
    p,j,_,_=storage_point(model,q); jac=-j; jac[:,:3]+=np.eye(3)
    return q[:3]-p,jac


def evaluate(model,state,force=None,check_contact=True,*,derivatives='contracted'):
    validate(model,state); q=np.asarray(state.q,dtype=float); v=np.asarray(state.v,dtype=float)
    size=len(q); force=np.zeros(size) if force is None else np.asarray(force)
    if force.shape!=(size,) or not np.all(np.isfinite(force)): raise EnergyError('invalid storage-chain forces')
    matrix,potential=integrals(model,q); epsilon=1e-25; dv=np.zeros(size)
    if derivatives=='full':
        dm=np.zeros((size,size,size))
        for k in range(size):
            z=q.astype(complex); z[k]+=1j*epsilon; mm,vv=integrals(model,z); dm[:,:,k]=mm.imag/epsilon; dv[k]=np.imag(vv)/epsilon
        mrate=np.einsum('ijk,k->ij',dm,v); kinetic_gradient=.5*np.einsum('i,ijk,j->k',v,dm,v)
    elif derivatives=='contracted':
        kinetic_gradient=np.zeros(size)
        for k in range(size):
            z=q.astype(complex); z[k]+=1j*epsilon; kinetic,vv=integrals(model,z,velocity=v)
            kinetic_gradient[k]=np.imag(kinetic)/epsilon; dv[k]=np.imag(vv)/epsilon
        mrate=integrals(model,q.astype(complex)+1j*epsilon*v)[0].imag/epsilon
    else: raise EnergyError('unknown inertia derivative method')
    rhs=force-dv+kinetic_gradient-mrate@v
    free=np.linalg.solve(matrix,rhs)
    gap,jac=constraint(model,q); jacdot=constraint(model,q.astype(complex)+1j*epsilon*v)[1].imag/epsilon
    inverse_jac=np.linalg.solve(matrix,jac.T); reaction=np.linalg.solve(jac@inverse_jac,-jacdot@v-jac@free)
    acceleration=free+inverse_jac@reaction; constraint_power=float((jac@v)@reaction)
    p=matrix@v; _,j=spatial.rotation(q[9:12]); linear=p[:3]+p[3:6]+p[6:9]
    angular=np.cross(q[:3],p[:3])+np.cross(q[3:6],p[3:6])+np.cross(q[6:9],p[6:9])+np.linalg.solve(j.T,p[9:12])
    for index in internal_node_indices(model):
        linear+=p[index:index+3]
        angular+=np.cross(q[index:index+3],p[index:index+3])+np.cross(q[index+3:index+6],p[index+3:index+6])
    normal=[]
    for u in spatial.quadrature(model.cable.quadrature_order)[0]:
        row,indices=arc_parameters(model,q,u); stretch=row['stretch']; tension=row['tension']
        _,_,b,_,radial=arc_point(model,q,u); udot=row['material_parameter_velocity_gradient']@v[list(indices)]
        bdot=arc_point(model,q.astype(complex)+1j*epsilon*v,u+1j*epsilon*udot)[2].imag/epsilon
        normal.append(float(tension/model.cable.radius+model.cable.density/stretch*((b@acceleration+bdot@v-np.asarray(model.cable.gravity))@radial)))
    if check_contact and min(normal)<-1e-7: raise EnergyError('finite guide loses unilateral contact')
    return {'mass':matrix,'unconstrained_rhs':rhs,'constraint':jac,'constraint_target':-jacdot@v,
            'acceleration':acceleration,'energy':float(.5*v@matrix@v+potential),'power':float(force@v),
            'constraint_power':constraint_power,'constraint_gap':float(np.linalg.norm(gap)),
            'constraint_speed':float(np.linalg.norm(jac@v)),'constraint_acceleration':float(np.linalg.norm(jac@acceleration+jacdot@v)),
            'energy_rate':float(v@matrix@acceleration+.5*v@mrate@v+dv@v),'momenta':(linear,angular),
            'minimum_normal_per_length':min(normal),'material_mass':model.cable.density*model.cable.length}


def consistent_state(model,q,v=None):
    q=np.asarray(q,dtype=float).copy(); q[:3]=storage_point(model,q)[0]
    v=np.zeros(len(q)) if v is None else np.asarray(v,dtype=float).copy()
    v[:3]=storage_point(model,q)[1]@np.concatenate((np.zeros(3),v[3:]))
    result=State(tuple(map(float,q)),tuple(map(float,v))); validate(model,result)
    return result


def refine_arc(model,state,degree):
    """Explicit linear-map refinement for verification, never a restart repair."""
    validate(model,state)
    if model.arc_degree!=1 or model.span_cells!=1: raise EnergyError('single-span linear arc required for this exact refinement')
    refined=replace(model,arc_degree=degree)
    q=(*state.q,*(state.q[12]+(state.q[13]-state.q[12])*k/degree for k in range(1,degree)))
    v=(*state.v,*(state.v[12]+(state.v[13]-state.v[12])*k/degree for k in range(1,degree)))
    result=replace(state,q=q,v=v); validate(refined,result); return refined,result


def refine_spans(model,state,cells):
    """Explicit initial geometry refinement; never called by restart or stepping."""
    validate(model,state)
    if model.span_cells!=1: raise EnergyError('single-cell source required for exact span refinement')
    refined=replace(model,span_cells=cells); q=np.array(state.q); v=np.array(state.v); extra_q=[]; extra_v=[]
    for func in (feed_point,active_point):
        for k in range(1,cells):
            u=k/cells; point,geom,_,t=func(model,q,u); derivative=np.zeros((3,len(q)))
            for index in range(len(q)):
                z=q.astype(complex); z[index]+=1j*1e-25; derivative[:,index]=func(model,z,u)[3].imag/1e-25
            extra_q.extend((*point,*t)); extra_v.extend((*(geom@v),*(derivative@v)))
    result=replace(state,q=tuple(map(float,(*q,*extra_q))),v=tuple(map(float,(*v,*extra_v))))
    validate(refined,result); return refined,result


def step(model,state,dt,force=None):
    finite(dt,'storage-chain timestep',positive=True); validate(model,state)
    h=minimum_interval(model,state.q)
    if dt*math.sqrt(model.cable.ea/model.cable.density)>.05*h: raise EnergyError('unresolved storage-chain wave timestep')
    y=np.array((*state.q,*state.v,state.work,state.constraint_work))
    size=len(state.q)
    def rhs(z,f):
        s=State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),state.time+f*dt,float(z[-2]),float(z[-1]))
        row=evaluate(model,s,force)
        return np.concatenate((s.v,row['acceleration'],(row['power'],row['constraint_power'])))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    result=State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),state.time+dt,float(z[-2]),float(z[-1]))
    evaluate(model,result,force)
    return result
