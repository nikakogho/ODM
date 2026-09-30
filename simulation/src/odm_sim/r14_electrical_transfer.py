"""Common-stage electrical/mesh/winding transfer, fixed housing and 1D fixture.

Motor inertia is owned here; the transfer drive rotor owns gear output inertia
only. Isolation means a physical phase snubber AND open battery contactor, not
an asserted model of the bought inverter's response to losing a command.
"""
from dataclasses import dataclass, replace, asdict
import hashlib
import json
import math
from . import r14_transfer_1d as t
from .r30_winding_inputs import models
from .stage12a2_energy_ports import finite


@dataclass(frozen=True)
class Model:
    transfer: t.Parameters
    gear: object
    current_limit: float = 60.
    current_gain: float = .5

    def __post_init__(self):
        finite(self.current_limit,'current limit',positive=True)
        finite(self.current_gain,'current gain',positive=True)
        if self.transfer.drive_output_referred_inertia != self.gear.output_inertia:
            raise ValueError('Transfer must own gear output inertia only')
        c=self.gear.circuit;dt=self.transfer.dt
        electrical=min(c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance+self.current_gain),c.bus_capacity*c.battery_resistance)/2
        frequency=math.sqrt(self.gear.mesh_stiffness*(1/(self.gear.ratio**2*c.inertia)+1/self.gear.output_inertia))
        if dt>electrical or dt*frequency>.1: raise ValueError('Unresolved joined electrical/mesh timescale')


def from_inputs(document,**controller):
    p,g,_=models(document)
    return Model(replace(p,drive_output_referred_inertia=g.output_inertia),g,**controller)


@dataclass(frozen=True)
class State:
    mechanical: t.State
    # i, motor omega, mesh deflection, bus, OCV, seven heat integrals, housing impulse
    electrical: tuple
    bms_open: bool = False
    maximum_energy_residual: float = 0.


def initial(m): return State(t.initial(m.transfer),(0.,0.,0.,50.,50.)+(0.,)*8)


def validate(m,s):
    t.validate(m.transfer,s.mechanical)
    if type(s.bms_open) is not bool or not isinstance(s.electrical,tuple) or len(s.electrical)!=13:
        raise ValueError('Complete joined electrical state required')
    for n,v in enumerate(s.electrical): finite(v,'electrical state',nonnegative=5<=n<12)
    finite(s.maximum_energy_residual,'energy residual',nonnegative=True)
    c=m.gear.circuit
    if not c.empty_voltage<=s.electrical[4]<=c.full_voltage or not 0<s.electrical[3]<c.maximum_bus_voltage:
        raise ValueError('Physical voltage domain exceeded')


def accounted(m,s):
    p=m.transfer;g=m.gear;c=g.circuit;a=s.mechanical;i,w,d,v,ocv=s.electrical[:5]
    return (t.energy(p,a)+sum(getattr(a,k) for k in ('cable_heat','receiver_heat','tail_heat','clutch_heat','brake_heat','transported_energy'))
            +.5*c.inductance*i*i+.5*c.inertia*w*w+.5*g.mesh_stiffness*d*d+.5*c.bus_capacity*v*v
            +.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2)+sum(s.electrical[5:12]))


def electrical_port(m,electrical,*,isolated,bms_open,duty_override=None,mesh_law=None,dump_override=None,permit_overvoltage_trial=False,unpowered_diode=None):
    """Stage force/RHS callback with step-frozen switching, reusable by joins.

    Caller owns a common-stage integrator and must obey the model timestep
    bound. Returned force is on the gear output, not automatically on a drum.
    """
    g=m.gear;c=g.circuit
    if mesh_law is not None and not callable(mesh_law):raise ValueError('Explicit passive mesh callback required')
    if type(isolated) is not bool or type(bms_open) is not bool:raise ValueError('Boolean electrical switches required')
    if dump_override is not None and type(dump_override) is not bool:raise ValueError('Explicit dump branch required')
    if type(permit_overvoltage_trial) is not bool:raise ValueError('Explicit event-trial permission required')
    if unpowered_diode is not None:
        if not isinstance(unpowered_diode,tuple) or len(unpowered_diode)!=3 or type(unpowered_diode[2]) is not int or unpowered_diode[2] not in (-1,0,1):raise ValueError('Explicit diode voltage resistance and branch required')
        finite(unpowered_diode[0],'diode forward voltage',nonnegative=True);finite(unpowered_diode[1],'diode resistance',positive=True)
        if duty_override is not None:raise ValueError('No powered duty override during gate loss')
    if not isinstance(electrical,tuple) or len(electrical)!=13:raise ValueError('Complete electrical state required')
    for n,value in enumerate(electrical):finite(value,'electrical port state',nonnegative=5<=n<12)
    if not c.empty_voltage<=electrical[4]<=c.full_voltage or not 0<electrical[3]<c.maximum_bus_voltage:
        raise ValueError('Physical voltage domain exceeded')
    if duty_override is not None:
        finite(duty_override,'duty')
        if not -1<=duty_override<=1: raise ValueError('Duty outside inverter range')
    ib=(electrical[4]-electrical[3])/c.battery_resistance if not isolated and not bms_open else 0.
    opened=(bms_open or ib>c.discharge_limit or ib < -c.charge_limit
            or (electrical[4]>=c.full_voltage and ib<0)
            or (electrical[4]<=c.empty_voltage and ib>0))
    connected=not isolated and not opened
    dump=electrical[3]>=c.dump_voltage if dump_override is None else dump_override

    def port(e,speed,radius,request):
        i,wm,delta,v,ocv=e[:5]
        if not math.isfinite(v) or v<=0 or (v>=c.maximum_bus_voltage and not permit_overvoltage_trial): raise ValueError('RK stage outside bus voltage domain')
        wo=speed/radius;rate=wm/g.ratio-wo
        torque=g.mesh_stiffness*delta+g.mesh_damping*rate
        mesh_heat=g.mesh_damping*rate*rate
        if mesh_law is not None:
            contact=mesh_law(delta,rate);torque=contact['torque'];mesh_heat=contact['loss']
            finite(torque,'mesh torque');finite(mesh_heat,'mesh loss',nonnegative=True)
        demand=max(-m.current_limit,min(m.current_limit,request*radius/(g.ratio*c.kt)))
        duty=max(-1.,min(1.,(c.kt*wm+(c.motor_resistance+c.esc_resistance)*demand+m.current_gain*(demand-i))/v)) if duty_override is None else duty_override
        ib=(ocv-v)/c.battery_resistance if connected else 0.
        resistance=c.snubber_resistance if isolated else c.esc_resistance
        drop=0.;diode_sign=0;blocked=False
        if not isolated and unpowered_diode is not None:
            drop,resistance,diode_sign=unpowered_diode;duty=-diode_sign;blocked=diode_sign==0
        di=((0. if isolated else duty*v)-(c.motor_resistance+resistance)*i-c.kt*wm-drop*diode_sign)/c.inductance
        if blocked or (diode_sign and i==0 and diode_sign*di<0):di=0.
        dw=(c.kt*i-torque/g.ratio-c.viscous*wm)/c.inertia
        dv=(ib-(0. if isolated else duty*i)-(v/c.dump_resistance if dump else 0.))/c.bus_capacity
        heats=(c.motor_resistance*i*i+c.viscous*wm*wm,
               0. if isolated or blocked else resistance*i*i+drop*max(0.,diode_sign*i),c.battery_resistance*ib*ib,
               v*v/c.dump_resistance if dump else 0.,c.snubber_resistance*i*i if isolated else 0.,
               mesh_heat,g.output_viscous*wo*wo)
        housing=-c.kt*i+c.viscous*wm+g.output_viscous*wo+torque*(1/g.ratio-1)
        return (torque-g.output_viscous*wo)/radius,(di,dw,rate,dv,-ib/c.chemical_capacity)+heats+(housing,)

    return port,opened


def step(m,s,*,duty_override=None):
    validate(m,s);p=m.transfer
    port,opened=electrical_port(m,s.electrical,isolated=s.mechanical.tick*p.dt>=p.drive_off_time,
                               bms_open=s.bms_open,duty_override=duty_override)

    a,e=t.driven_step(p,s.mechanical,s.electrical,port)
    result=State(a,e,opened,s.maximum_energy_residual)
    validate(m,result)
    error=abs(accounted(m,result)-accounted(m,initial(m)))
    return replace(result,maximum_energy_residual=max(s.maximum_energy_residual,error))


def snapshot(m,s):
    validate(m,s)
    payload=dict(schema_version=1,model=asdict(m),state=asdict(s))
    raw=json.dumps(payload,sort_keys=True,allow_nan=False)
    return dict(payload=payload,sha256=hashlib.sha256(raw.encode()).hexdigest())


def restore(m,document):
    payload=document['payload']
    raw=json.dumps(payload,sort_keys=True,allow_nan=False)
    if hashlib.sha256(raw.encode()).hexdigest()!=document['sha256'] or payload['schema_version']!=1 or payload['model']!=asdict(m):
        raise ValueError('Joined snapshot model/integrity mismatch')
    s=payload['state']
    result=State(t.State(**s['mechanical']),tuple(s['electrical']),s['bms_open'],s['maximum_energy_residual'])
    validate(m,result)
    return result
