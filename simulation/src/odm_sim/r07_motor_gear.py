"""Power-conjugate motor plus compliant, backlash-capable geared two-rotor model.

Equivalent DC convention: Ke=Kt=60/(2 pi Kv). This is not a calibrated FOC
phase-current convention. Resistance and thermal values remain provisional.
"""
from dataclasses import dataclass
import math
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Model:
    kv: float = 140.
    resistance: float = .15
    motor_inertia: float = .0002
    output_inertia: float = .01
    ratio: float = 16.
    stiffness: float = 100.
    damping: float = .1
    backlash: float = .002
    motor_viscous: float = .0001
    motor_capacity: float = 700.
    gear_capacity: float = 400.
    motor_conductance: float = 6.
    gear_conductance: float = 3.
    ambient: float = 25.
    current_limit: float = 100.
    derate: float = 80.
    shutdown: float = 100.

    def __post_init__(self):
        if self.kv!=140: raise EnergyError('owned motor is 63100 140KV')
        for name in ('resistance','motor_inertia','output_inertia','ratio','stiffness','motor_capacity','gear_capacity','current_limit'):
            finite(getattr(self,name),name,positive=True)
        for name in ('damping','backlash','motor_viscous','motor_conductance','gear_conductance'):
            finite(getattr(self,name),name,nonnegative=True)
        for name in ('ambient','derate','shutdown'): finite(getattr(self,name),name)
        if not self.ambient<self.derate<self.shutdown: raise EnergyError('invalid thermal limits')

    @property
    def kt(self): return 60/(2*math.pi*self.kv)


def mesh(model,delta,rate):
    finite(delta,'relative angle'); finite(rate,'relative angular velocity')
    e=max(0.,abs(delta)-model.backlash/2)
    if e==0: return {'torque':0.,'energy':0.,'loss':0.}
    sign=math.copysign(1.,delta)
    elastic=sign*model.stiffness*e
    torque=sign*max(0.,model.stiffness*e+sign*model.damping*rate)
    return {'torque':torque,'energy':.5*model.stiffness*e*e,'loss':(torque-elastic)*rate}


def motor_port(model,requested,omega,temperature,voltage):
    for value in (requested,omega,temperature): finite(value,'motor input')
    finite(voltage,'available voltage',positive=True)
    limit=model.current_limit*max(0.,min(1.,(model.shutdown-temperature)/(model.shutdown-model.derate)))
    lower=max(-limit,(-voltage-model.kt*omega)/model.resistance)
    upper=min(limit,(voltage-model.kt*omega)/model.resistance)
    if lower>upper: raise EnergyError('back-EMF outside controllable envelope; needs R08 physical circuit')
    current=max(lower,min(upper,requested)); torque=model.kt*current
    terminal=model.kt*omega+model.resistance*current
    return {'current':current,'torque':torque,'voltage':terminal,'electrical_power':terminal*current,
            'mechanical_power':torque*omega,'copper':model.resistance*current*current}


def initial(model): return (0.,0.,0.,0.,model.ambient,model.ambient,0.,0.,0.)


def evaluate(model,state,request,load,voltage):
    if len(state)!=9: raise EnergyError('nine owned states required')
    for value in (*state,request,load): finite(value,'state or command')
    tm,to,wm,wo,temp_m,temp_g,_,_,_=state
    contact=mesh(model,tm/model.ratio-to,wm/model.ratio-wo)
    motor=motor_port(model,request,wm,temp_m,voltage)
    viscous=model.motor_viscous*wm
    cooling_m=model.motor_conductance*(temp_m-model.ambient)
    cooling_g=model.gear_conductance*(temp_g-model.ambient)
    rates=(wm,wo,(motor['torque']-contact['torque']/model.ratio-viscous)/model.motor_inertia,
           (contact['torque']-load)/model.output_inertia,
           (motor['copper']+viscous*wm-cooling_m)/model.motor_capacity,
           (contact['loss']-cooling_g)/model.gear_capacity,
           motor['electrical_power'],load*wo,cooling_m+cooling_g)
    mechanical=.5*model.motor_inertia*wm*wm+.5*model.output_inertia*wo*wo+contact['energy']
    thermal=model.motor_capacity*(temp_m-model.ambient)+model.gear_capacity*(temp_g-model.ambient)
    return rates,{'mechanical':mechanical,'thermal':thermal,'mesh':contact,'motor':motor}


def step(model,state,request,load,voltage,dt):
    finite(dt,'dt',positive=True)
    frequency=math.sqrt(model.stiffness*(1/(model.ratio**2*model.motor_inertia)+1/model.output_inertia))
    if dt*frequency>.2: raise EnergyError('unresolved gear elastic frequency')
    k1,_=evaluate(model,state,request,load,voltage)
    shifted=lambda rates,factor:tuple(a+dt*factor*b for a,b in zip(state,rates))
    k2,_=evaluate(model,shifted(k1,.5),request,load,voltage)
    k3,_=evaluate(model,shifted(k2,.5),request,load,voltage)
    k4,_=evaluate(model,shifted(k3,1),request,load,voltage)
    result=tuple(a+dt*(b+2*c+2*d+e)/6 for a,b,c,d,e in zip(state,k1,k2,k3,k4))
    evaluate(model,result,request,load,voltage)
    return result
