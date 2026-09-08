"""Taut 1D elastic cable on a changing material domain; isolated benchmark.

Finite volumes evolve integrated stretch and momentum on an ALE grid. No
physical damping, slack branch, reel, body, or guide friction is present.
"""
from dataclasses import dataclass
import math
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Material:
    ea: float = 100.
    rho: float = .2

    def __post_init__(self):
        for key in ('ea','rho'): object.__setattr__(self,key,finite(getattr(self,key),key,positive=True))
        finite(self.c,'wave speed',positive=True)

    @property
    def c(self): return math.sqrt(self.ea/self.rho)


@dataclass(frozen=True)
class State:
    a: float
    b: float
    stretches: tuple
    velocities: tuple
    left_position: float

    def __post_init__(self):
        for key in ('a','b','left_position'): object.__setattr__(self,key,finite(getattr(self,key),key))
        if self.b<=self.a: raise EnergyError('material domain must have positive length')
        finite(self.b-self.a,'domain length',positive=True)
        object.__setattr__(self,'stretches',tuple(finite(v,'stretch',positive=True) for v in self.stretches))
        object.__setattr__(self,'velocities',tuple(finite(v,'velocity') for v in self.velocities))
        if len(self.stretches)<2 or len(self.velocities)!=len(self.stretches): raise EnergyError('state sizes differ or too small')
        if min(self.stretches)<1: raise EnergyError('taut-only solver cannot evolve slack')

    @property
    def ds(self): return (self.b-self.a)/len(self.stretches)

    @property
    def positions(self):
        values=[self.left_position]
        for stretch in self.stretches: values.append(values[-1]+stretch*self.ds)
        return tuple(values)

    def inventory(self,material):
        return {'mass':material.rho*(self.b-self.a),
                'momentum':material.rho*self.ds*sum(self.velocities),
                'energy':self.ds*sum(.5*material.rho*v*v+.5*material.ea*(l-1)**2 for l,v in zip(self.stretches,self.velocities))}


def face(material,left,right,w):
    """Exact linear characteristic upwinding at a face moving at ds/dt=w."""
    w=finite(w,'material face speed')
    states=[]
    for row in (left,right):
        if len(row)!=2: raise EnergyError('face needs stretch and velocity')
        l=finite(row[0],'boundary stretch',positive=True); v=finite(row[1],'boundary velocity')
        if l<1: raise EnergyError('taut-only boundary cannot be slack')
        states.append((l,v))
    c=material.c
    plus=states[0] if -w-c>=0 else states[1]
    minus=states[0] if -w+c>=0 else states[1]
    zp=plus[1]+c*(plus[0]-1); zm=minus[1]-c*(minus[0]-1)
    v=(zp+zm)/2; l=1+(zp-zm)/(2*c)
    if l<1: raise EnergyError('Riemann state becomes slack; outside benchmark scope')
    tension=material.ea*(l-1); energy=.5*material.rho*v*v+.5*material.ea*(l-1)**2
    return {'stretch_flux':-v-w*l,'momentum_flux':-tension-w*material.rho*v,
            'energy_flux':-tension*v-w*energy,'stretch':l,'velocity':v}


def step(material,state,*,dt,new_a,new_b,left_boundary,right_boundary):
    dt=finite(dt,'dt',positive=True); a=finite(new_a,'new lower cut'); b=finite(new_b,'new upper cut')
    if b<=a: raise EnergyError('material domain collapsed')
    n=len(state.stretches); h=state.ds; new_h=(b-a)/n
    wa=(a-state.a)/dt; wb=(b-state.b)/dt
    if dt*(material.c+max(abs(wa),abs(wb)))/min(h,new_h)>.8: raise EnergyError('ALE CFL exceeds 0.8')
    values=tuple(zip(state.stretches,state.velocities)); extended=(left_boundary,*values,right_boundary)
    faces=[face(material,extended[i],extended[i+1],wa+(wb-wa)*i/n) for i in range(n+1)]
    stretches=tuple((h*l+dt*(faces[i]['stretch_flux']-faces[i+1]['stretch_flux']))/new_h for i,l in enumerate(state.stretches))
    velocities=tuple((h*material.rho*v+dt*(faces[i]['momentum_flux']-faces[i+1]['momentum_flux']))/(new_h*material.rho) for i,v in enumerate(state.velocities))
    new=State(a,b,stretches,velocities,state.left_position-dt*faces[0]['stretch_flux'])
    old_inventory=state.inventory(material); new_inventory=new.inventory(material)
    energy_input=dt*(faces[0]['energy_flux']-faces[-1]['energy_flux'])
    # This defect is recorded, NEVER applied as heat or used to repair state.
    defect=old_inventory['energy']+energy_input-new_inventory['energy']
    return new,{'mass_input':material.rho*((b-a)-(state.b-state.a)),
                'momentum_input':dt*(faces[0]['momentum_flux']-faces[-1]['momentum_flux']),
                'energy_input':energy_input,'numerical_energy_defect':defect}


def exact(material,s,time,*,mean=.03,amplitude=.003,wavenumber=2*math.pi):
    phase=wavenumber*(s-material.c*time)
    return (1+mean+amplitude*math.sin(phase),-material.c*amplitude*math.sin(phase),
            (1+mean)*s-amplitude/wavenumber*math.cos(phase))


def wave_case(n=64,*,payout=2.,duration=.04,cfl=.4):
    if type(n) is not int or n<2: raise EnergyError('integer cell count >=2 required')
    duration=finite(duration,'duration',positive=True); payout=finite(payout,'payout')
    if not 0<finite(cfl,'CFL',positive=True)<=.8: raise EnergyError('invalid requested CFL')
    material=Material(); a=-.5; b=.5
    if 1+payout*duration<=0: raise EnergyError('payout exhausts domain')
    min_h=min(1,1+payout*duration)/n
    steps=math.ceil(duration*(material.c+abs(payout))/(cfl*min_h)); dt=duration/steps
    def average(lo,hi,t):
        k=2*math.pi; avg=(math.cos(k*(lo-material.c*t))-math.cos(k*(hi-material.c*t)))/(k*(hi-lo))
        return 1.03+.003*avg,-material.c*.003*avg
    pairs=[average(a+i/n,a+(i+1)/n,0) for i in range(n)]
    state=State(a,b,tuple(v[0] for v in pairs),tuple(v[1] for v in pairs),exact(material,a,0)[2])
    initial=state.inventory(material); mi=pi=ei=defect=0.; max_mass=max_momentum=0.; minimum_defect=0.; samples=[]
    for tick in range(steps):
        time=tick*dt
        state,ledger=step(material,state,dt=dt,new_a=a-payout*(tick+1)*dt,new_b=b,
            left_boundary=exact(material,state.a,time)[:2],right_boundary=exact(material,state.b,time)[:2])
        mi+=ledger['mass_input']; pi+=ledger['momentum_input']; ei+=ledger['energy_input']; defect+=ledger['numerical_energy_defect']
        minimum_defect=min(minimum_defect,ledger['numerical_energy_defect'])
        inv=state.inventory(material)
        max_mass=max(max_mass,abs(inv['mass']-initial['mass']-mi)); max_momentum=max(max_momentum,abs(inv['momentum']-initial['momentum']-pi))
        if tick%max(1,steps//100)==0 or tick==steps-1:
            samples.append({'time':(tick+1)*dt,'length':state.b-state.a,'energy':inv['energy'],'boundary_energy_input':ei,
                            'raw_energy_balance_error':initial['energy']+ei-inv['energy'],'numerical_defect':defect})
    pairs=[average(state.a+i*state.ds,state.a+(i+1)*state.ds,duration) for i in range(n)]
    expected_positions=[exact(material,state.a+i*state.ds,duration)[2] for i in range(n+1)]
    return {'cells':n,'payout':payout,'dt':dt,'steps':steps,'strain_l1_error':sum(abs(l-pair[0]) for l,pair in zip(state.stretches,pairs))/n,
            'velocity_l1_error':sum(abs(v-pair[1]) for v,pair in zip(state.velocities,pairs))/n,
            'maximum_position_error':max(abs(x-y) for x,y in zip(state.positions,expected_positions)),
            'maximum_mass_residual':max_mass,'maximum_momentum_residual':max_momentum,
            'numerical_energy_defect':defect,'minimum_step_energy_defect':minimum_defect,
            'final_stretches':state.stretches,'exact_stretches':[p[0] for p in pairs],
            'final_positions':state.positions,'exact_positions':expected_positions,'samples':samples,
            'timeline_enabled':False,'slack_supported':False,'finite_reel_coupled':False}
