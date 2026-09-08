"""Owned restartable ideal passive-guide runtime. Simulation only."""
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from . import stage12a3_guide_boundary as g
from .stage12a3_joined_cable import sources, encode


@dataclass(frozen=True)
class World:
    material: g.a.Material
    left: g.a.State
    right: g.a.State
    dt: float
    minimum_span: float = .001
    inlet: tuple = (1.,0.,0.)
    outlet: tuple = (0.,1.,0.)
    tick: int = 0
    status: str = 'RUNNING'
    event: str = ''
    initial_energy: float = 0.
    initial_mass: float = 0.
    external_work: float = 0.
    numerical_defect: float = 0.
    previous_feed_sign: int = 0
    reversals: int = 0
    maximum_mass_error: float = 0.
    maximum_energy_error: float = 0.
    maximum_momentum_step_error: float = 0.
    maximum_guide_power: float = 0.
    maximum_guide_gap: float = 0.

    def __post_init__(self):
        for name in ('dt','minimum_span'): object.__setattr__(self,name,g.a.finite(getattr(self,name),name,positive=True))
        object.__setattr__(self,'inlet',g.unit(self.inlet)); object.__setattr__(self,'outlet',g.unit(self.outlet))
        if type(self.tick) is not int or self.tick<0: raise g.a.EnergyError('invalid tick')
        if type(self.reversals) is not int or self.reversals<0: raise g.a.EnergyError('invalid reversal count')
        if type(self.previous_feed_sign) is not int or self.previous_feed_sign not in (-1,0,1): raise g.a.EnergyError('invalid feed sign')
        if self.status not in ('RUNNING','EXHAUSTION_GUARD') or self.event not in ('','FEED_SPAN_LIMIT','ACTIVE_SPAN_LIMIT'): raise g.a.EnergyError('invalid status/event')
        if (self.status=='RUNNING')!=(self.event==''): raise g.a.EnergyError('inconsistent status/event')
        if self.left.b!=self.right.a or min(self.left.b-self.left.a,self.right.b-self.right.a)<self.minimum_span: raise g.a.EnergyError('invalid finite domain')
        if max(abs(self.left.positions[-1]),abs(self.right.left_position))>1e-9: raise g.a.EnergyError('guide geometry mismatch')
        for name in ('initial_energy','initial_mass','external_work','numerical_defect','maximum_mass_error','maximum_energy_error','maximum_momentum_step_error','maximum_guide_power','maximum_guide_gap'):
            object.__setattr__(self,name,g.a.finite(getattr(self,name),name))

    @classmethod
    def start(cls,material,left,right,dt,**kwargs):
        li=left.inventory(material); ri=right.inventory(material)
        return cls(material,left,right,dt,initial_energy=li['energy']+ri['energy'],initial_mass=li['mass']+ri['mass'],**kwargs)

    @property
    def time(self): return self.tick*self.dt

    def advance(self):
        if self.status!='RUNNING': raise g.a.EnergyError('halted exhaustion guard requires a physical boundary model')
        common=g.a.face(self.material,(self.left.stretches[-1],self.left.velocities[-1]),(self.right.stretches[0],self.right.velocities[0]),0)
        feed=-common['velocity']/common['stretch']; cut=self.left.b+self.dt*feed
        if cut-self.left.a<self.minimum_span:
            return replace(self,status='EXHAUSTION_GUARD',event='FEED_SPAN_LIMIT')
        if self.right.b-cut<self.minimum_span:
            return replace(self,status='EXHAUSTION_GUARD',event='ACTIVE_SPAN_LIMIT')
        left,right,row=g.step(self.material,self.left,self.right,dt=self.dt,new_cut=cut,inlet_direction=self.inlet,outlet_direction=self.outlet)
        li=left.inventory(self.material); ri=right.inventory(self.material)
        sign=1 if feed>0 else -1 if feed<0 else 0
        reversal=int(bool(sign and self.previous_feed_sign and sign!=self.previous_feed_sign))
        work=self.external_work+row['external_work']; defect=self.numerical_defect+row['numerical_energy_defect']
        return replace(self,left=left,right=right,tick=self.tick+1,external_work=work,numerical_defect=defect,
            previous_feed_sign=sign or self.previous_feed_sign,reversals=self.reversals+reversal,
            maximum_mass_error=max(self.maximum_mass_error,abs(li['mass']+ri['mass']-self.initial_mass)),
            maximum_energy_error=max(self.maximum_energy_error,abs(self.initial_energy+work-li['energy']-ri['energy']-defect)),
            maximum_momentum_step_error=max(self.maximum_momentum_step_error,row['momentum_residual']),
            maximum_guide_power=max(self.maximum_guide_power,abs(row['required_guide_power'])),
            maximum_guide_gap=max(self.maximum_guide_gap,row['guide_position_error']))

    def snapshot(self):
        payload={'version':1,'sources':sources(),'world':asdict(self)}
        return {'payload':payload,'sha256':hashlib.sha256(encode(payload).encode()).hexdigest()}

    @classmethod
    def restore(cls,snapshot):
        try:
            if set(snapshot)!={'payload','sha256'}: raise ValueError()
            p=snapshot['payload']
            if set(p)!={'version','sources','world'} or type(p['version']) is not int or p['version']!=1 or p['sources']!=sources(): raise ValueError()
            if hashlib.sha256(encode(p).encode()).hexdigest()!=snapshot['sha256']: raise ValueError()
            fields=dict(p['world']); fields['material']=g.a.Material(**fields['material'])
            for name in ('left','right'): fields[name]=g.a.State(**fields[name])
            return cls(**fields)
        except (KeyError,TypeError,ValueError,OverflowError) as exc:
            raise g.a.EnergyError('invalid, corrupt or incompatible passive world snapshot') from exc
