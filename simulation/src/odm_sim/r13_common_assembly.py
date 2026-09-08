"""Common inertia/constraint primitives for material, articulated body and rotors.

All angular velocities/torques are world vectors. These operators do not
advance state or replace contact laws. They expose one simultaneous force
balance before guide friction is determined.
"""
from dataclasses import dataclass
import numpy as np
from . import r13_world_orientation as world
from .stage12a2_energy_ports import EnergyError, finite


def solve(matrix,rhs,constraint,target,velocity):
    matrix=np.asarray(matrix); rhs=np.asarray(rhs); c=np.asarray(constraint); target=np.asarray(target); v=np.asarray(velocity)
    n=len(v)
    if matrix.shape!=(n,n) or rhs.shape!=(n,) or c.ndim!=2 or c.shape[1]!=n or target.shape!=(len(c),):
        raise EnergyError('common assembly dimensions disagree')
    if any(not np.all(np.isfinite(x)) for x in (matrix,rhs,c,target,v)):
        raise EnergyError('nonfinite common assembly')
    if np.max(abs(matrix-matrix.T))>1e-10 or np.linalg.eigvalsh(matrix)[0]<=0:
        raise EnergyError('common inertia must be symmetric positive definite')
    inverse=np.linalg.inv(matrix); free=np.linalg.solve(matrix,rhs)
    if len(c):
        ic=inverse@c.T; gram=c@ic
        if np.linalg.matrix_rank(gram,tol=np.max(abs(gram))*1e-12)<len(c):
            raise EnergyError('dependent common constraints require explicit reduction')
        reaction=np.linalg.solve(gram,target-c@free)
        a=free+ic@reaction; mobility=inverse-ic@np.linalg.solve(gram,c@inverse)
    else:
        gram=np.zeros((0,0)); reaction=np.zeros(0); a=free; mobility=inverse
    return {'mass':matrix,'unconstrained_rhs':rhs,'constraint':c,'constraint_target':target,
            'velocity':v,'inverse':inverse,'gram':gram,'mobility':mobility,'acceleration':a,'reactions':reaction,
            'constraint_power':float((c@v)@reaction),'force_residual':float(np.linalg.norm(matrix@a-rhs-c.T@reaction)),
            'constraint_residual':float(np.linalg.norm(c@a-target))}


@dataclass(frozen=True)
class Rotor:
    inertia: float
    axis_local: tuple = (0.,0.,1.)
    def __post_init__(self):
        finite(self.inertia,'extra rotor inertia',positive=True)
        if len(self.axis_local)!=3: raise EnergyError('extra rotor axis dimension')
        for x in self.axis_local: finite(x,'extra rotor axis')
        if abs(np.linalg.norm(self.axis_local)-1)>1e-12: raise EnergyError('extra rotor axis must be unit')


def add_rotors(matrix,rhs,velocity,quaternion,rotors,speeds,torques,omega_index=9):
    """Base inertia EXCLUDES these explicit axial rotor inertias.

Relative rotor torque is one generalized force; the carrier reaction follows
from the inertia cross terms, not an additional duplicated housing torque.
"""
    n=len(velocity); count=len(rotors)
    if len(speeds)!=count or len(torques)!=count or not 0<=omega_index<=n-3:
        raise EnergyError('extra rotor ownership mismatch')
    for x in (*speeds,*torques): finite(x,'extra rotor value')
    result=np.zeros((n+count,n+count)); result[:n,:n]=matrix
    force=np.r_[rhs,np.zeros(count)]; v=np.r_[velocity,speeds]
    r=np.array(world.body.quat_matrix(quaternion)); omega=v[omega_index:omega_index+3]
    momentum=np.zeros(3); energy=0.
    for k,rotor in enumerate(rotors):
        axis=r@rotor.axis_local; incidence=np.zeros(n+count)
        incidence[omega_index:omega_index+3]=axis; incidence[n+k]=1.
        spin=float(incidence@v); result+=rotor.inertia*np.outer(incidence,incidence)
        h=rotor.inertia*spin*axis; momentum+=h; energy+=.5*rotor.inertia*spin*spin
        force[omega_index:omega_index+3]-=np.cross(omega,h); force[n+k]+=torques[k]
    return {'mass':result,'rhs':force,'velocity':v,'energy':float(energy),'angular_momentum':momentum}


def ball_joint(size,first_linear,first_angular,second_linear,second_angular,
               first_arm,second_arm,first_omega,second_omega,position_gap=None,velocity_gap=None,frequency=0.,damping_ratio=1.):
    """Constraint is first attachment minus second; reaction acts on first."""
    finite(frequency,'joint stabilization frequency',nonnegative=True); finite(damping_ratio,'joint damping ratio',nonnegative=True)
    indices=(first_linear,first_angular,second_linear,second_angular)
    if any(type(k) is not int or not 0<=k<=size-3 for k in indices) or len(set(i for k in indices for i in range(k,k+3)))!=12:
        raise EnergyError('joint velocity blocks overlap or exceed assembly')
    vectors=[np.asarray(x,dtype=float) for x in (first_arm,second_arm,first_omega,second_omega)]
    if any(x.shape!=(3,) or not np.all(np.isfinite(x)) for x in vectors): raise EnergyError('invalid joint geometry')
    a,b,wa,wb=vectors; c=np.zeros((3,size))
    c[:,first_linear:first_linear+3]=np.eye(3); c[:,first_angular:first_angular+3]=-world.chain.spatial.skew(a)
    c[:,second_linear:second_linear+3]=-np.eye(3); c[:,second_angular:second_angular+3]=world.chain.spatial.skew(b)
    target=-np.cross(wa,np.cross(wa,a))+np.cross(wb,np.cross(wb,b))
    if frequency:
        gap=np.asarray(position_gap); speed=np.asarray(velocity_gap)
        if gap.shape!=(3,) or speed.shape!=(3,) or not np.all(np.isfinite(np.r_[gap,speed])):
            raise EnergyError('stabilization requires explicit finite joint gaps')
        target-=frequency*frequency*gap+2*frequency*damping_ratio*speed
    return c,target


def material_with_rotors(model,state,rotors=(),speeds=(),torques=(),force=None,extra_constraint=None,extra_target=None):
    base=world.evaluate(model,state,force,check_contact=False)
    added=add_rotors(base['mass'],base['unconstrained_rhs'],state.v,state.q[9:13],rotors,speeds,torques)
    c=np.pad(base['constraint'],((0,0),(0,len(rotors)))); target=base['constraint_target']
    if extra_constraint is not None:
        ec=np.asarray(extra_constraint); et=np.asarray(extra_target)
        if ec.ndim!=2 or ec.shape[1]!=len(added['velocity']) or et.shape!=(len(ec),): raise EnergyError('extra constraint dimension')
        c=np.vstack((c,ec)); target=np.r_[target,et]
    result=solve(added['mass'],added['rhs'],c,target,added['velocity'])
    result.update(energy=base['energy']+added['energy'],base=base)
    result['momenta']=(base['momenta'][0],base['momenta'][1]+added['angular_momentum'])
    return result


def traction_response(model,state,configuration,rotors=(),speeds=(),torques=(),force=None,extra_constraint=None,extra_target=None):
    """Choose friction using pressure from the same assembled acceleration."""
    base=material_with_rotors(model,state,rotors,speeds,torques,force,extra_constraint,extra_target)
    base['extra_external_power']=float(np.dot(speeds,torques))
    return traction_from_assembly(model,state,configuration,base)


@dataclass(frozen=True)
class DryLink:
    """Scalar relative-velocity contact between two owned velocity coordinates.

    Torque capacities are explicit, not inferred from pressure or motor current.
    This is a friction link, not a disconnecting limiter latch.
    """
    first: int
    second: int
    static_capacity: float
    kinetic_capacity: float
    def __post_init__(self):
        if any(type(k) is not int or k<0 for k in (self.first,self.second)) or self.first==self.second:
            raise EnergyError('invalid dry link ownership')
        finite(self.static_capacity,'dry static capacity',nonnegative=True)
        finite(self.kinetic_capacity,'dry kinetic capacity',nonnegative=True)
        if self.kinetic_capacity>self.static_capacity: raise EnergyError('dry kinetic capacity exceeds static')


def dry_incidence(size,links):
    j=np.zeros((size,len(links)))
    for k,link in enumerate(links):
        if max(link.first,link.second)>=size: raise EnergyError('dry link exceeds owned velocity coordinates')
        j[link.first,k]=1.; j[link.second,k]=-1.
    return j


def traction_from_assembly(model,state,configuration,base,selected=None,known_zero=(),exclude=(),dry_links=()):
    """Evaluate guide contact against an already assembled unconstrained system."""
    from . import r13_coulomb_traction as contact
    lm,ls,r,_=world.local_view(model,state); n=len(state.v); size=len(base['velocity'])
    data=contact.kinematics(lm,ls,configuration)
    transform=world.velocity_transform(model,r)
    j=np.zeros((size,data['incidence'].shape[1])); j[:n]=transform.T@data['incidence']
    normal_a=np.zeros((j.shape[1],size)); normal_a[:,:n]=data['normal_acceleration']@transform
    if dry_links:
        j=np.column_stack((j,dry_incidence(size,dry_links)))
        normal_a=np.vstack((normal_a,np.zeros((len(dry_links),size))))
        data={**data,'normal_constant':np.r_[data['normal_constant'],np.ones(len(dry_links))],
              'static':np.r_[data['static'],[x.static_capacity for x in dry_links]],
              'kinetic':np.r_[data['kinetic'],[x.kinetic_capacity for x in dry_links]],
              'target':np.r_[data['target'],np.zeros(len(dry_links))]}
    relative=j.T@base['velocity']
    tolerance=64*np.finfo(float).eps*np.sum(abs(j),axis=0)*max(float(np.max(abs(base['velocity']))),1e-30)
    resolved=np.where(abs(relative)<=tolerance,0.,relative)
    if selected is None:
        if known_zero:
            p=base['mobility']; columns=j[:,list(known_zero)]
            remaining=p-p@columns@np.linalg.pinv(columns.T@p@columns,rcond=1e-12)@columns.T@p
            diagonal=np.diag(j.T@p@j); residual=np.diag(j.T@remaining@j)
            known_zero=tuple(k for k in range(j.shape[1]) if k in known_zero or (abs(residual[k])<1e-10*max(1e-30,diagonal[k]) and abs(relative[k])<1e-9))
        chosen=contact.modes.choose(base['mobility'],base['velocity'],base['acceleration'],j,data['normal_constant'],normal_a,data['static'],data['kinetic'],data['target'],known_zero=known_zero,exclude=exclude)
    else:
        from .r13_hybrid_traction import Transition
        chosen=contact.modes.fixed_mode(base['mobility'],base['acceleration'],j,data['normal_constant'],normal_a,data['static'],data['kinetic'],data['target'],selected)
        if chosen is None: raise Transition('capacity_or_normal_limit')
        reversed_contacts=tuple(k for k,mode in enumerate(selected) if mode in (-1,1) and mode*resolved[k]<0)
        if reversed_contacts: raise Transition('zero_slip',reversed_contacts)
        if any(abs(relative[k])>1e-8 for k,mode in enumerate(selected) if mode==0): raise EnergyError('unresolved assembled static velocity drift')
    heat=-sum(chosen['forces'][k]*resolved[k] for k,mode in enumerate(chosen['modes']) if mode in (-1,1))
    # Includes roundoff work in resolved-zero slip rows, never physical heat.
    static_power=float(chosen['forces']@relative)+heat
    generalized=j@chosen['forces']
    result=solve(base['mass'],base['unconstrained_rhs']+generalized,base['constraint'],base['constraint_target'],base['velocity'])
    normal=[]
    for p in contact.sliding.ports(lm,ls):
        normal.append(p['normal_constant']+p['normal_acceleration']@transform@result['acceleration'][:n])
    if min(normal)<-1e-7: raise EnergyError('assembled finite guide loses unilateral contact')
    reference=base['base']; delta=result['acceleration'][:n]-reference['acceleration']
    extra_matrix=base['mass'].copy(); extra_matrix[:n,:n]-=reference['mass']
    energy_rate=reference['energy_rate']+np.array(state.v)@reference['mass']@delta+base['velocity']@extra_matrix@result['acceleration']+base.get('extra_potential_rate',0.)
    result.update(energy=base['energy'],momenta=base['momenta'],energy_rate=float(energy_rate),
                  external_power=reference['power']+base.get('extra_external_power',0.),
                  friction_power_loss=float(heat),static_power=float(static_power),modes=tuple(chosen['modes']),contact_forces=chosen['forces'],
                  minimum_normal_per_length=float(min(normal)),contact_incidence=j,base=base)
    return result
