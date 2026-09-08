"""Restartable two-span ALE cable; straight taut feed, NOT wound storage."""
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
from . import stage12a3_ale_cable as a


def sources():
    root=Path(__file__).resolve().parent
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob('*.py'))}


def encode(value): return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)


@dataclass(frozen=True)
class Joined:
    material: a.Material
    dt: float
    cuts: tuple
    left: a.State
    right: a.State
    tick: int = 0
    initial_mass: float = 0.
    initial_momentum: float = 0.
    initial_energy: float = 0.
    momentum_input: float = 0.
    energy_input: float = 0.
    numerical_defect: float = 0.
    maximum_mass_error: float = 0.
    maximum_momentum_error: float = 0.
    maximum_join_gap: float = 0.
    maximum_interface_power_mismatch: float = 0.

    def __post_init__(self):
        object.__setattr__(self,'dt',a.finite(self.dt,'dt',positive=True))
        object.__setattr__(self,'cuts',tuple(a.finite(v,'scheduled cut') for v in self.cuts))
        if type(self.tick) is not int or not 0<=self.tick<len(self.cuts): raise a.EnergyError('invalid tick')
        if self.left.b!=self.right.a or self.cuts[self.tick]!=self.left.b: raise a.EnergyError('material interface mismatch')
        if any(not self.left.a<x<self.right.b for x in self.cuts): raise a.EnergyError('cut exhausts a finite span')
        for name in ('initial_mass','initial_momentum','initial_energy','momentum_input','energy_input','numerical_defect','maximum_mass_error','maximum_momentum_error','maximum_join_gap','maximum_interface_power_mismatch'):
            object.__setattr__(self,name,a.finite(getattr(self,name),name))
        if abs(self.left.positions[-1]-self.right.left_position)>1e-9: raise a.EnergyError('physical interface gap')

    @classmethod
    def start(cls,material,dt,cuts,left,right):
        li=left.inventory(material); ri=right.inventory(material)
        return cls(material,dt,cuts,left,right,initial_mass=li['mass']+ri['mass'],
                   initial_momentum=li['momentum']+ri['momentum'],initial_energy=li['energy']+ri['energy'])

    def advance(self):
        if self.tick+1>=len(self.cuts): raise a.EnergyError('schedule complete')
        cut=self.cuts[self.tick+1]; l=self.left; r=self.right; m=self.material
        outer_l=(l.stretches[0],-l.velocities[0]); outer_r=(r.stretches[-1],-r.velocities[-1])
        new_l,ll=a.step(m,l,dt=self.dt,new_a=l.a,new_b=cut,left_boundary=outer_l,
            right_boundary=(r.stretches[0],r.velocities[0]))
        new_r,rr=a.step(m,r,dt=self.dt,new_a=cut,new_b=r.b,
            left_boundary=(l.stretches[-1],l.velocities[-1]),right_boundary=outer_r)
        # Independent exterior flux audit: the internal interface must cancel.
        fl=a.face(m,outer_l,(l.stretches[0],l.velocities[0]),0)
        fr=a.face(m,(r.stretches[-1],r.velocities[-1]),outer_r,0)
        ep=self.dt*(fl['energy_flux']-fr['energy_flux'])
        mp=self.dt*(fl['momentum_flux']-fr['momentum_flux'])
        mismatch=abs(ll['energy_input']+rr['energy_input']-ep)/self.dt
        li=new_l.inventory(m); ri=new_r.inventory(m)
        momentum_input=self.momentum_input+mp
        return replace(self,left=new_l,right=new_r,tick=self.tick+1,momentum_input=momentum_input,
            energy_input=self.energy_input+ep,numerical_defect=self.numerical_defect+ll['numerical_energy_defect']+rr['numerical_energy_defect'],
            maximum_mass_error=max(self.maximum_mass_error,abs(li['mass']+ri['mass']-self.initial_mass)),
            maximum_momentum_error=max(self.maximum_momentum_error,abs(li['momentum']+ri['momentum']-self.initial_momentum-momentum_input)),
            maximum_join_gap=max(self.maximum_join_gap,abs(new_l.positions[-1]-new_r.left_position)),
            maximum_interface_power_mismatch=max(self.maximum_interface_power_mismatch,mismatch))

    def snapshot(self):
        payload={'version':1,'sources':sources(),'run':asdict(self)}
        return {'payload':payload,'sha256':hashlib.sha256(encode(payload).encode()).hexdigest()}

    @classmethod
    def restore(cls,snapshot):
        try:
            if set(snapshot)!={'payload','sha256'}: raise ValueError()
            p=snapshot['payload']
            if set(p)!={'version','sources','run'} or type(p['version']) is not int or p['version']!=1: raise ValueError()
            if hashlib.sha256(encode(p).encode()).hexdigest()!=snapshot['sha256'] or p['sources']!=sources(): raise ValueError()
            fields=dict(p['run']); fields['material']=a.Material(**fields['material'])
            fields['left']=a.State(**fields['left']); fields['right']=a.State(**fields['right'])
            return cls(**fields)
        except (KeyError,TypeError,ValueError,OverflowError) as exc:
            raise a.EnergyError('invalid, corrupted or source-incompatible joined snapshot') from exc
