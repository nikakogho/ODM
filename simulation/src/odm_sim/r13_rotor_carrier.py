"""Relative rotor spin with full carrier inertia and joint-constraint coupling."""
from dataclasses import dataclass
import numpy as np
from . import stage08a_multibody_3d as b
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Rotor:
    inertia: float
    axis: tuple = (0.,0.,1.)
    segment: str = 'upper'
    def __post_init__(self):
        finite(self.inertia,'rotor axial inertia',positive=True)
        if self.segment not in ('lower','upper') or len(self.axis)!=3: raise EnergyError('invalid rotor mounting')
        for x in self.axis: finite(x,'rotor axis')
        if abs(np.linalg.norm(self.axis)-1)>1e-10: raise EnergyError('unit rotor axis required')


def response(locked,omega,axes,inertias,speeds,torques,external):
    """All vectors/tensors in world coordinates at this instantaneous state."""
    locked=np.asarray(locked); omega=np.asarray(omega); axes=np.asarray(axes)
    j=np.asarray(inertias); w=np.asarray(speeds); tau=np.asarray(torques); external=np.asarray(external)
    if locked.shape!=(3,3) or omega.shape!=(3,) or external.shape!=(3,) or axes.shape!=(3,len(j)) or w.shape!=j.shape or tau.shape!=j.shape:
        raise EnergyError('rotor/carrier dimensions')
    if any(not np.all(np.isfinite(a)) for a in (locked,omega,axes,j,w,tau,external)) or np.any(j<=0): raise EnergyError('invalid rotor/carrier values')
    if np.max(abs(locked-locked.T))>1e-12 or np.any(abs(np.linalg.norm(axes,axis=0)-1)>1e-10): raise EnergyError('invalid inertia symmetry or axes')
    effective=locked-(axes*j)@axes.T
    if np.min(np.linalg.eigvalsh(effective))<=1e-12: raise EnergyError('rotor inertia exceeds locked carrier inertia')
    inverse=np.linalg.inv(effective); momentum=locked@omega+axes@(j*w)
    alpha=inverse@(external-np.cross(omega,momentum)-axes@tau)
    spin_acceleration=tau/j-axes.T@alpha
    extra_energy=float(omega@(axes@(j*w))+.5*w@(j*w))
    return {'alpha':alpha,'spin_acceleration':spin_acceleration,'inverse_effective':inverse,
            'momentum':momentum,'energy':float(.5*omega@locked@omega)+extra_energy,'extra_energy':extra_energy}


def body_derivative(s,y,rotors,speeds,torques,*,lower_force_n=(0.,0.,0.),lower_torque_n_m=(0.,0.,0.),
                    upper_force_n=(0.,0.,0.),upper_torque_n_m=(0.,0.,0.),gravity_enabled=True):
    if len(rotors)!=len(speeds) or len(rotors)!=len(torques): raise EnergyError('one speed and torque per rotor')
    if not rotors:
        return b.body_derivative(s,y,lower_force_n=lower_force_n,lower_torque_n_m=lower_torque_n_m,
                                 upper_force_n=upper_force_n,upper_torque_n_m=upper_torque_n_m,
                                 gravity_enabled=gravity_enabled,air_drag_enabled=False),(),0.
    kin=b._kinematics(s,y); _,_,joint_torque,joint_loss=b._joint_rotation(s,kin['ql'],kin['qu'],kin['wl'],kin['wu'])
    frames={}; gravity=s.gravity_m_per_s2 if gravity_enabled else 0.
    for suffix,segment,mass,inertia,force,torque,sign in (
        ('l','lower',s.lower_mass_kg,s.lower_inertia_local_kg_m2,lower_force_n,lower_torque_n_m,-1),
        ('u','upper',s.upper_mass_kg,s.upper_inertia_local_kg_m2,upper_force_n,upper_torque_n_m,1)):
        ids=[i for i,r in enumerate(rotors) if r.segment==segment]
        axes=np.column_stack([b.rotate(kin['q'+suffix],rotors[i].axis) for i in ids]) if ids else np.zeros((3,0))
        row=response(b.diagonal_world(kin['q'+suffix],inertia),kin['w'+suffix],axes,[rotors[i].inertia for i in ids],
                     [speeds[i] for i in ids],[torques[i] for i in ids],np.asarray(torque)+sign*np.asarray(joint_torque))
        acceleration=np.asarray(force)/mass+np.array((0.,-gravity,0.))
        arm=np.asarray(kin['r'+suffix+'j']); omega=np.asarray(kin['w'+suffix])
        free=acceleration+np.cross(row['alpha'],arm)+np.cross(omega,np.cross(omega,arm))
        frames[suffix]={'ids':ids,'axes':axes,'row':row,'a':acceleration,'arm':arm,'free':free,'mass':mass}
    lower,upper=frames['l'],frames['u']; columns=[]
    for basis in np.eye(3):
        dl=basis/lower['mass']+np.cross(lower['row']['inverse_effective']@np.cross(lower['arm'],basis),lower['arm'])
        du=-basis/upper['mass']+np.cross(upper['row']['inverse_effective']@np.cross(upper['arm'],-basis),upper['arm'])
        columns.append(dl-du)
    gap=np.asarray(kin['pjl'])-kin['pju']; vgap=np.asarray(kin['vjl'])-kin['vju']
    frequency=s.baumgarte_frequency_rad_per_s
    target=-2*s.baumgarte_damping_ratio*frequency*vgap-frequency**2*gap
    joint_force=np.linalg.solve(np.column_stack(columns),target-lower['free']+upper['free'])
    spin_rates=np.zeros(len(rotors)); extra_energy=0.
    for suffix,sign in (('l',1),('u',-1)):
        f=frames[suffix]; delta=f['row']['inverse_effective']@np.cross(f['arm'],sign*joint_force)
        f['alpha']=f['row']['alpha']+delta; f['a']+=sign*joint_force/f['mass']
        spin_rates[f['ids']]=f['row']['spin_acceleration']-f['axes'].T@delta
        extra_energy+=f['row']['extra_energy']
    derivative=b._pack(kin['vl'],b.quat_derivative_world(kin['ql'],kin['wl']),tuple(lower['a']),tuple(lower['alpha']),
                       kin['vu'],b.quat_derivative_world(kin['qu'],kin['wu']),tuple(upper['a']),tuple(upper['alpha']))
    result=b.BodyKernelResult(derivative,tuple(map(float,joint_force)),float(np.linalg.norm(gap)),float(np.linalg.norm(vgap)),
                              joint_torque,joint_loss,float(joint_force@vgap))
    return result,tuple(map(float,spin_rates)),extra_energy
