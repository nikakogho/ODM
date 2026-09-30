"""Common-stage actual-current join to the rotating/articulated reference.

Static modes reject excessive reactions; dynamic stick/slip switching is not
implemented here. The old fixed-housing acceleration is never used to advance
a rotor. Rotor coordinates and housing response belong to the common mass.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import root
from . import variational_winding as w,variational_ports as ports
from simulation.src.odm_sim import r14_electrical_transfer as electrical
from simulation.src.odm_sim.stage12a2_energy_ports import finite
from scripts import n10_drive_loss as losses
from scripts import n10_mesh as mesh_law
from scripts import n10_thermal as thermal_law
from scripts import n10_pneumatic as pneumatic_law
from scripts import n10_valves as valve_law
from scripts import n10_dump as dump_law
from scripts import n10_inverter as inverter_law
from scripts import n10_internal_piston_port as piston_law,n10_piston_dynamics as piston_dynamics
from scripts import n10_caliper_bank as bank_law


@dataclass(frozen=True)
class Model:
    mechanical: w.Model
    electrical: electrical.Model
    numerical_backend: str = 'reference'
    drive_loss: losses.Parameters | None = None
    mesh_contact: mesh_law.Parameters | None = None
    thermal: thermal_law.Parameters | None = None
    pneumatic: pneumatic_law.Brake | None = None
    valves: valve_law.Parameters | None = None
    dump: dump_law.Parameters | None = None
    inverter: inverter_law.Parameters | None = None
    pneumatic_mount: piston_law.Pistons | None = None
    caliper_bank: bank_law.Parameters | None = None

    def __post_init__(self):
        if self.caliper_bank is not None and (not isinstance(self.caliper_bank,bank_law.Parameters) or self.pneumatic is not None or self.valves is not None):raise ValueError('Caliper bank replaces the aggregate pneumatic and valve owners')
        if self.drive_loss is not None and not isinstance(self.drive_loss,losses.Parameters):raise ValueError('Explicit drive loss parameters required')
        if self.mesh_contact is not None and not isinstance(self.mesh_contact,mesh_law.Parameters):raise ValueError('Explicit mesh contact parameters required')
        if self.thermal is not None and not isinstance(self.thermal,thermal_law.Parameters):raise ValueError('Explicit thermal parameters required')
        if self.pneumatic is not None and not isinstance(self.pneumatic,pneumatic_law.Brake):raise ValueError('Explicit pneumatic brake required')
        if self.pneumatic_mount is not None:
            p=self.pneumatic_mount
            if not isinstance(p,piston_law.Pistons):raise ValueError('Explicit owned piston mounts required')
            if self.caliper_bank is not None:
                b=self.caliper_bank;plant=b.supply.caliper
                if p.masses!=(plant.piston_mass,)*b.supply.count or p.axes!=b.piston_axes_local:raise ValueError('Each bank piston mass and axis must match its owner')
                if b.supply.regulator_area or b.relief is not None:raise ValueError('Moving bank is sealed-only; regulator flow and relief momentum are not owned')
            else:
                if self.pneumatic is None or len(p.masses)!=1:raise ValueError('Sealed aggregate mount requires exactly one owned pneumatic piston')
                plant=self.pneumatic.plant
                if p.masses[0]!=plant.piston_mass or p.axes[0]!=self.pneumatic.piston_axis_local:raise ValueError('Piston mass and axis must match their pneumatic owner')
            if plant.supply_area or plant.vent_area:raise ValueError('Moving pneumatic join is sealed-only until advected momentum is owned')
            piston_law.residual_inventory(p,self.mechanical.dry_mass,np.diag(self.mechanical.dry_inertia))
        if self.valves is not None and (not isinstance(self.valves,valve_law.Parameters) or self.pneumatic is None):raise ValueError('Valve model requires its pneumatic plant')
        if self.dump is not None and (not isinstance(self.dump,dump_law.Parameters) or self.dump.off_voltage_V>=self.electrical.gear.circuit.dump_voltage):raise ValueError('Explicit ordered dump hysteresis required')
        if self.dump is not None and self.dump.thermal_hysteresis_K is not None and (self.thermal is None or self.thermal.shutdown_K[3]<=self.dump.thermal_hysteresis_K):raise ValueError('Dump protection requires owned thermal model and positive recovery temperature')
        if self.inverter is not None and not isinstance(self.inverter,inverter_law.Parameters):raise ValueError('Explicit passive inverter parameters required')
        if self.drive_loss is not None and (self.drive_loss.traverse_coulomb_Nm or self.drive_loss.traverse_viscous_Nm_s) and not self.mechanical.traverse_rotor_inertia:raise ValueError('Traverse losses require an owned phased rotor')
        if self.numerical_backend not in ('reference','compiled'):raise ValueError('Known numerical backend required')
        if self.mechanical.motor_axial_inertia!=self.electrical.gear.circuit.inertia or self.mechanical.gear_axial_inertia!=self.electrical.gear.output_inertia:
            raise ValueError('Single physical motor and gear rotor inertias must match')

    @property
    def physical_brake(self):return self.pneumatic is not None or self.caliper_bank is not None


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    # current, bus voltage, OCV, seven separate physical heat integrals
    circuit: tuple
    time: float = 0.
    bms_open: bool = False
    isolated: bool = False
    mode: str = 'free'
    clutch_heat: float = 0.
    brake_heat: float = 0.
    environment_heat: float = 0.
    drive_loss_heat: tuple = (0.,0.)
    thermal_energy: tuple = ()
    thermal_export: tuple = ()
    pneumatic_state: tuple = ()
    pneumatic_control: pneumatic_law.Control | None = None
    valve_state: tuple = ()
    dump_state: dump_law.State | None = None
    inverter_state: inverter_law.State | None = None
    bank_state: tuple = ()
    bank_controls: tuple = ()
    bank_regulator_fault: str = 'healthy'
    bank_relief_fault: str = 'healthy'


class CapacityTransition(ValueError):
    def __init__(self,kind):
        self.kind=kind
        super().__init__('Static '+kind+' capacity exceeded; slip-mode join required')


def legacy(m,s,q=None,v=None,circuit=None):
    q=np.asarray(s.q) if q is None else q;v=np.asarray(s.v) if v is None else v
    c=s.circuit if circuit is None else circuit
    return (c[0],v[-2],q[-2]/m.electrical.gear.ratio-q[-1],c[1],c[2],*c[3:],0.)


def initial(m,*,mode='free',**kwargs):
    q,v=w.initial(m.mechanical,**kwargs)
    thermal=() if m.thermal is None else (0.,)*len(thermal_law.NAMES)
    result=State(tuple(map(float,q)),tuple(map(float,v)),(0.,50.,50.)+(0.,)*7,mode=mode,thermal_energy=thermal,thermal_export=thermal)
    if m.pneumatic is not None:
        from dataclasses import replace
        result=replace(result,pneumatic_state=tuple(map(float,pneumatic_law.initial(pneumatic_plant(m,q),m.pneumatic.initial_charge_Pa))),pneumatic_control=pneumatic_law.Control())
    if m.valves is not None:result=replace(result,valve_state=(0.,1.,0.))
    if m.dump is not None:
        from dataclasses import replace
        result=replace(result,dump_state=dump_law.State())
    if m.inverter is not None:
        from dataclasses import replace
        result=replace(result,inverter_state=inverter_law.State())
    if m.caliper_bank is not None:
        from dataclasses import replace
        result=replace(result,bank_state=tuple(map(float,bank_law.initial(m.caliper_bank,bank_gravity(m,q)))),bank_controls=(pneumatic_law.Control(),)*m.caliper_bank.supply.count)
    validate(m,result);return result


def validate(m,s):
    if not isinstance(s,State) or s.mode not in ('free','clutch','brake','both'):raise ValueError('Explicit state/mode required')
    if type(s.bms_open) is not bool or type(s.isolated) is not bool or not isinstance(s.circuit,tuple) or len(s.circuit)!=10:raise ValueError('Complete circuit and topology state required')
    w.validate(m.mechanical,s.q,s.v);finite(s.time,'time',nonnegative=True)
    finite(s.clutch_heat,'clutch heat',nonnegative=True);finite(s.brake_heat,'brake heat',nonnegative=True)
    finite(s.environment_heat,'environment heat',nonnegative=True)
    if not isinstance(s.drive_loss_heat,tuple) or len(s.drive_loss_heat)!=2:raise ValueError('Separate gearbox and traverse heat required')
    for value in s.drive_loss_heat:finite(value,'drive loss heat',nonnegative=True)
    if m.drive_loss is None and any(s.drive_loss_heat):raise ValueError('Loss history requires its physical model')
    count=0 if m.thermal is None else len(thermal_law.NAMES)
    for values in (s.thermal_energy,s.thermal_export):
        if not isinstance(values,tuple) or len(values)!=count:raise ValueError('Exact thermal store/export ownership required')
        for value in values:finite(value,'thermal energy')
    if m.thermal is not None:thermal_law.temperatures(m.thermal,s.thermal_energy)
    if m.pneumatic is None:
        if s.pneumatic_state or s.pneumatic_control is not None:raise ValueError('Pneumatic state requires its physical owner')
    else:
        if not isinstance(s.pneumatic_state,tuple) or not isinstance(s.pneumatic_control,pneumatic_law.Control):raise ValueError('Complete pneumatic state/control required')
        pneumatic_law.gas(pneumatic_plant(m,s.q),s.pneumatic_state)
        if m.pneumatic_mount is not None and s.pneumatic_control.leakage_area:raise ValueError('Moving sealed reference forbids unowned leakage momentum')
    if not isinstance(s.valve_state,tuple):raise ValueError('Immutable owned valve state required')
    if m.caliper_bank is None:
        if s.bank_state or s.bank_controls or s.bank_regulator_fault!='healthy' or s.bank_relief_fault!='healthy':raise ValueError('Bank state requires its physical owner')
    else:
        if not isinstance(s.bank_state,tuple) or not isinstance(s.bank_controls,tuple) or s.bank_regulator_fault not in ('healthy','open','closed'):raise ValueError('Immutable complete bank states and fault required')
        bank_law.validate(m.caliper_bank,s.bank_state,s.bank_controls)
        if m.pneumatic_mount is not None and any(c.leakage_area for c in s.bank_controls):raise ValueError('Moving sealed bank forbids unowned leakage momentum')
        if s.bank_relief_fault not in ('healthy','open','closed') or (m.caliper_bank.relief is None and s.bank_relief_fault!='healthy'):raise ValueError('Explicit relief fault requires its physical owner')
    if m.valves is None:
        if s.valve_state:raise ValueError('Valve state requires its physical owner')
    else:valve_law.validate(s.valve_state)
    if (m.dump is None and s.dump_state is not None) or (m.dump is not None and not isinstance(s.dump_state,dump_law.State)):raise ValueError('Owned dump switch memory required')
    if m.dump is not None and m.dump.thermal_hysteresis_K is None and s.dump_state.thermal_tripped:raise ValueError('Thermal trip memory requires protection model')
    if (m.inverter is None and s.inverter_state is not None) or (m.inverter is not None and not isinstance(s.inverter_state,inverter_law.State)):raise ValueError('Owned inverter control/diode state required')
    for i,value in enumerate(s.circuit):finite(value,'circuit state',nonnegative=i>=3)
    c=m.electrical.gear.circuit
    bus_valid=0<s.circuit[1]<c.maximum_bus_voltage or (m.dump is not None and s.circuit[1]==c.maximum_bus_voltage)
    if not bus_valid or not c.empty_voltage<=s.circuit[2]<=c.full_voltage:raise ValueError('Circuit voltage domain')


def accounted(m,s):
    q=np.asarray(s.q);v=np.asarray(s.v);i,bus,ocv=s.circuit[:3];c=m.electrical.gear.circuit
    delta=q[-2]/m.electrical.gear.ratio-q[-1]
    if m.numerical_backend=='compiled':
        from . import variational_compiled as compiled
        mechanical=compiled.mechanical_energy(compiled.parameters(m.mechanical),q,v)
    else:mechanical=w.kinetic(m.mechanical,q,v)+w.potential(m.mechanical,q)
    pneumatic=0. if m.pneumatic is None else pneumatic_law.accounted(pneumatic_plant(m,q),s.pneumatic_state)
    if m.pneumatic_mount is not None and m.pneumatic is not None:
        x,pv=s.pneumatic_state[4:6]
        _,_,dK,dV=piston_law.correction(m.pneumatic_mount,q[3:6],v[:6],[x],[pv],m.mechanical.gravity)
        pneumatic+=dK+dV-.5*m.pneumatic.plant.piston_mass*pv*pv
    pilot_heat=0. if m.valves is None else s.valve_state[2]
    bank=0. if m.caliper_bank is None else bank_law.accounted(m.caliper_bank,s.bank_state,bank_rate_gravity(m,q))
    if m.pneumatic_mount is not None and m.caliper_bank is not None:
        x,pv,_=piston_dynamics.coordinates(m,s.bank_state)
        _,_,dK,dV=piston_law.correction(m.pneumatic_mount,q[3:6],v[:6],x,pv,m.mechanical.gravity)
        bank+=dK+dV-.5*np.asarray(m.pneumatic_mount.masses)@(pv*pv)
    return float(mechanical+pneumatic+pilot_heat+bank+mesh_law.evaluate(m.mesh_contact,m.electrical.gear,delta,0.)['energy']
                 +.5*c.inductance*i*i+.5*c.bus_capacity*bus*bus+.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2)+sum(s.circuit[3:])+s.clutch_heat+s.brake_heat+s.environment_heat+sum(s.drive_loss_heat))


def loss_ports(m,q,v):
    """Relative shaft torques and matching heat, including motor isolation.

    The material/shaft phase derivative is not the vertical-travel radius.
    Relative coordinates already own the opposite housing reaction.
    """
    f=np.zeros(m.mechanical.size)
    if m.drive_loss is None:return f,()
    g=m.electrical.gear;mm=m.mechanical
    mesh=mesh_port(m,q,v)['torque']
    phase=mm.traverse_rotor_ratio/float(w.winding_radius(mm,q[6]))
    row=losses.evaluate(m.drive_loss,float(mesh),float(v[-1]),float(phase*v[6]))
    f[-1]=row['gear_torque_Nm'];f[6]=phase*row['traverse_torque_Nm']
    return f,(row['gear_heat_W'],row['traverse_heat_W'])


def mesh_port(m,q,v):
    g=m.electrical.gear
    return mesh_law.evaluate(m.mesh_contact,g,q[-2]/g.ratio-q[-1],v[-2]/g.ratio-v[-1])


def thermal_balance(m,s):
    if m.thermal is None:return np.zeros(0)
    generated=(*s.circuit[3:],s.clutch_heat,s.brake_heat,s.environment_heat,*s.drive_loss_heat)
    return np.asarray(s.thermal_energy)+np.asarray(s.thermal_export)-thermal_law.allocate(generated)


def pneumatic_plant(m,q):
    from dataclasses import replace
    if m.pneumatic_mount is not None:return replace(m.pneumatic.plant,piston_gravity=0.)
    rotation,_=w.rotation(np.asarray(q)[3:6])
    gravity=float(np.asarray(m.mechanical.gravity)@rotation@np.asarray(m.pneumatic.piston_axis_local))
    return replace(m.pneumatic.plant,piston_gravity=gravity)


def supported_pneumatic(m,fixed):
    if m.caliper_bank is not None and m.pneumatic_mount is None and not set(range(6))<=set(fixed):raise ValueError('Finite-flow caliper bank currently requires fixed housing')
    if m.pneumatic is not None and m.pneumatic_mount is None and not set(range(6))<=set(fixed):raise ValueError('Pneumatic moving-mass join currently requires fixed housing')


def bank_gravity(m,q):
    R,_=w.rotation(np.asarray(q)[3:6]);return np.asarray(m.caliper_bank.piston_axes_local)@R.T@np.asarray(m.mechanical.gravity)


def bank_rate_gravity(m,q):
    return bank_gravity(m,q) if m.pneumatic_mount is None else np.zeros(m.caliper_bank.supply.count)


def capacity_limits(m,stored,caps,pneumatic=(),bank=()):
    if m.caliper_bank is not None:
        if caps[1] is not None:raise ValueError('Bank brake torque is physical; use brake_capacity=None')
        caps=(caps[0],bank_law.capacity(m.caliper_bank,bank))
    elif m.pneumatic is not None:
        if caps[1] is not None:raise ValueError('Pneumatic brake torque is physical; use brake_capacity=None and explicit valve control')
        if len(pneumatic)!=10:raise ValueError('Complete pneumatic capacity state required')
        pad=pneumatic_law.contacts(m.pneumatic.plant,*pneumatic[4:6])[0]
        caps=(caps[0],pad*m.pneumatic.friction_coefficient*m.pneumatic.braking_radius_m)
    elif caps[1] is None:raise ValueError('Explicit brake capacity required without pneumatic plant')
    if m.thermal is None:return tuple(caps)
    scale=thermal_law.scales(m.thermal,stored)
    return float(caps[0]*scale[6]),float(caps[1]*scale[7])


def activation_margin(m,s,caps,index):
    """Signed physical onset surface: positive unavailable, negative active.

    Unlike clipped torque, this crosses zero rather than remaining flat over
    free travel or thermal shutdown. No arbitrary torque cutoff is introduced.
    None means the command/configuration cannot regain capacity this interval.
    """
    margins=[]
    if index==1 and m.caliper_bank is not None:
        b=m.caliper_bank;p=b.supply.caliper
        if b.friction_coefficient==0:return None
        margins.append(min(max(s.bank_state[7+8*i],s.bank_state[7+8*i]+p.pad_damping*s.bank_state[8+8*i]/p.pad_stiffness)/p.stop_position for i in b.active_calipers))
    elif index==1 and m.pneumatic is not None:
        if m.pneumatic.friction_coefficient==0:return None
        p=m.pneumatic.plant;x,v=s.pneumatic_state[4:6]
        margins.append(max(x,x+p.pad_damping*v/p.pad_stiffness)/p.stop_position)
    elif caps[index]==0:return None
    if m.thermal is not None:
        node=6+index;p=m.thermal
        temperature=thermal_law.temperatures(p,s.thermal_energy)[node]
        margins.append((temperature-p.shutdown_K[node])/(p.shutdown_K[node]-p.derate_K[node]))
    return max(margins) if margins else None


def interval(m,s,*,request=0.,clutch_capacity=10.,brake_capacity=10.,isolated=None,friction=None,state_friction=None,environment=None,_event_probe=False,fixed=()):
    """One physical RHS/coordinate map shared by explicit and stiff solvers.

    Circuit switches and mechanical mode are frozen for this interval. A stiff
    caller MUST bracket their transitions; this factory is not a lifecycle.
    """
    validate(m,s);finite(request,'request')
    supported_pneumatic(m,fixed)
    finite(clutch_capacity,'clutch capacity',nonnegative=True)
    if not m.physical_brake:finite(brake_capacity,'brake capacity',nonnegative=True)
    elif brake_capacity is not None:raise ValueError('Pneumatic brake requires brake_capacity=None')
    isolated=s.isolated if isolated is None else isolated
    if type(isolated) is not bool:raise ValueError('Isolation boolean required')
    if friction is not None and state_friction is not None:raise ValueError('One friction owner required')
    old=tuple(map(float,legacy(m,s)))
    law=None if m.mesh_contact is None else lambda delta,rate:mesh_law.evaluate(m.mesh_contact,m.electrical.gear,delta,rate)
    dump_temperature=None if m.thermal is None else thermal_law.temperatures(m.thermal,s.thermal_energy)[3]
    dump_state=None if m.dump is None else dump_law.select(m.dump,s.dump_state,s.circuit[1],m.electrical.gear.circuit.dump_voltage,dump_temperature,None if m.thermal is None else m.thermal.shutdown_K[3])
    inverter_state=None if m.inverter is None else inverter_law.select(m.inverter,s.inverter_state,s.circuit[0],s.circuit[1],m.electrical.gear.circuit.kt*s.v[-2],isolated)
    diode=None if inverter_state is None or inverter_state.powered or isolated else (m.inverter.forward_drop_V,m.inverter.resistance_ohm,inverter_state.diode_sign)
    port,opened=electrical.electrical_port(m.electrical,old,isolated=isolated,bms_open=s.bms_open,mesh_law=law,
        dump_override=None if dump_state is None else dump_state.active,permit_overvoltage_trial=m.dump is not None and _event_probe,unpowered_diode=diode)
    locked=None
    if s.mode!='free' or fixed:locked=ports.Sticking(m.mechanical,np.asarray(s.q),np.asarray(s.v),clutch=s.mode in ('clutch','both'),brake=s.mode in ('brake','both'),fixed=fixed)
    z=np.asarray(s.q) if locked is None else locked.q;u=np.asarray(s.v) if locked is None else locked.v;n=len(z)
    heat_end=2*n+13+(2 if m.drive_loss is not None else 0)
    thermal_count=0 if m.thermal is None else len(thermal_law.NAMES)
    pneumatic_start=heat_end+2*thermal_count
    pneumatic_end=pneumatic_start+(10 if m.pneumatic is not None else 0)
    valve_end=pneumatic_end+(3 if m.valves is not None else 0)
    bank_start=valve_end
    plant=None if m.pneumatic is None else pneumatic_plant(m,s.q)
    def electrical_values(y,request_override=None):
        zz=y[:n];uu=y[n:2*n];circuit=y[2*n:2*n+10]
        q=zz if locked is None else locked.expand(zz);v=uu if locked is None else locked.mapping(zz)@uu
        r=float(ports.radius(m.mechanical,q[6]));e=legacy(m,s,q,v,circuit)
        demand=request if request_override is None else request_override
        finite(demand,'request')
        if m.thermal is not None:
            scale=min(thermal_law.scales(m.thermal,y[heat_end:heat_end+thermal_count])[:3])
            limit=m.electrical.current_limit*scale*m.electrical.gear.ratio*m.electrical.gear.circuit.kt/r
            demand=max(-limit,min(limit,demand))
        output,de=port(e,float(v[-1]*r),r,demand)
        if m.valves is not None:
            valve=valve_law.evaluate(m.valves,y[pneumatic_end:],s.pneumatic_control,float(circuit[1]))[1]
            de=list(de);de[3]-=valve['bus_current_A']/m.electrical.gear.circuit.bus_capacity
        if m.caliper_bank is not None:
            power=bank_law.pilot_power(m.caliper_bank,y[bank_start:],s.bank_controls,float(circuit[1]))
            de=list(de);de[3]-=power/(float(circuit[1])*m.electrical.gear.circuit.bus_capacity)
        return q,v,r,e,circuit,output,de
    def electrical_rates(y,request_override=None):
        # The exact same electrical port, without unrelated environment force
        # and heat evaluation. Used only for derivative assembly/verification.
        *_,de=electrical_values(y,request_override)
        return np.array((de[0],de[3],de[4],*de[5:12]))
    def rhs(y,request_override=None,*,_rates_only=False):
        zz=y[:n];uu=y[n:2*n]
        q,v,r,e,circuit,output,de=electrical_values(y,request_override)
        g=m.electrical.gear;c=g.circuit
        mesh=mesh_port(m,q,v)['torque']
        f=np.zeros(m.mechanical.size);f[-2]=c.kt*circuit[0]-mesh/g.ratio-c.viscous*v[-2];f[-1]=output*r
        loss_force,loss_heat=loss_ports(m,q,v);f+=loss_force
        heat=(0.,0.)
        environment_heat=0.
        if environment is not None:
            extra,environment_heat=environment(q,v)
            if np.shape(extra)!=(m.mechanical.size,) or not np.all(np.isfinite(extra)):raise ValueError('Environment force dimensions')
            finite(float(environment_heat),'environment heat rate',nonnegative=True)
            f+=extra
        if friction is not None or state_friction is not None:
            extra,heat=friction(q,v) if state_friction is None else state_friction(q,v,finish(y,0.,check=False))
            if np.shape(extra)!=(m.mechanical.size,) or not np.all(np.isfinite(extra)) or len(heat)!=2:raise ValueError('Friction force/heat dimensions')
            for value in heat:finite(float(value),'friction heat rate',nonnegative=True)
            f+=extra
        valve_rates=();fractions=None;gas_rates=None
        if m.valves is not None:
            valve_rates,valve=valve_law.evaluate(m.valves,y[pneumatic_end:],s.pneumatic_control,float(circuit[1]));fractions=valve['flow_fractions']
        if plant is not None:gas_rates=pneumatic_law.evaluate(plant,y[pneumatic_start:pneumatic_end],s.pneumatic_control,flow_fractions=fractions)[0]
        bank_rates=None
        if m.caliper_bank is not None:bank_rates=bank_law.evaluate(m.caliper_bank,y[bank_start:],s.bank_controls,float(circuit[1]),bank_rate_gravity(m,q),s.bank_regulator_fault,s.bank_relief_fault)[0]
        if m.pneumatic_mount is not None and not _rates_only:
            owned=y[pneumatic_start:pneumatic_end] if m.caliper_bank is None else y[bank_start:]
            owned_rates=gas_rates if m.caliper_bank is None else bank_rates
            condensed,_,_=piston_dynamics.reduced(m,q,v,f,owned,owned_rates)
            if locked is None:
                acc=np.linalg.solve(condensed.mass,condensed.load);full_acc=acc;reactions={}
            else:acc,full_acc,reactions=piston_dynamics.constrained(condensed,locked,zz,uu)
            owned_rates[piston_dynamics.coordinates(m,owned)[2]]=condensed.recover_acceleration(full_acc)
            limits=capacity_limits(m,y[heat_end:heat_end+thermal_count],(clutch_capacity,brake_capacity),y[pneumatic_start:pneumatic_end],y[bank_start:])
            for kind,value in reactions.items():
                if not _event_probe and abs(value)>limits[0 if kind=='clutch' else 1]+1e-10:raise CapacityTransition(kind)
        elif _rates_only:
            # Heat/electrical ports depend on state, not acceleration. Reuse
            # their exact expressions without an unnecessary mass solve.
            acc=np.zeros(n);reactions={}
        elif locked is None:
            reactions={}
            if m.numerical_backend=='reference':acc=w.evaluate(m.mechanical,q,v,f)['acceleration']
            else:
                from . import variational_compiled as compiled
                acc=compiled.evaluate_raw(compiled.parameters(m.mechanical),q,v,f)[0]
        else:
            acc,reactions=locked.response(zz,uu,f,m.numerical_backend)
            limits=capacity_limits(m,y[heat_end:heat_end+thermal_count],(clutch_capacity,brake_capacity),y[pneumatic_start:pneumatic_end],y[bank_start:])
            for kind,value in reactions.items():
                limit=limits[0] if kind=='clutch' else limits[1]
                if not _event_probe and abs(value)>limit+1e-10:raise CapacityTransition(kind)
        if not _rates_only:rhs.last_reactions=reactions
        # Mechanical omega and mesh phase derivatives in the legacy port are
        # diagnostic only. The common generalized coordinates own both.
        dc=np.array((de[0],de[3],de[4],*de[5:12]))
        result=np.concatenate((uu,acc,dc,heat,(environment_heat,),loss_heat))
        if m.thermal is not None:
            stored,cooling=thermal_law.rates(m.thermal,y[heat_end:heat_end+thermal_count],result[2*n+3:heat_end])
            result=np.concatenate((result,stored,cooling))
        if plant is not None:result=np.concatenate((result,gas_rates,valve_rates))
        if m.caliper_bank is not None:result=np.concatenate((result,bank_rates))
        return result
    y=np.concatenate((z,u,s.circuit,(s.clutch_heat,s.brake_heat,s.environment_heat),s.drive_loss_heat if m.drive_loss is not None else (),s.thermal_energy,s.thermal_export,s.pneumatic_state,s.valve_state,s.bank_state))
    def finish(final,elapsed,check=True):
        z=final[:n];u=final[n:2*n]
        q=z if locked is None else locked.expand(z);v=u if locked is None else locked.mapping(z)@u
        heats=final[2*n+10:heat_end]
        result=State(tuple(map(float,q)),tuple(map(float,v)),tuple(map(float,final[2*n:2*n+10])),float(s.time+elapsed),opened,isolated,s.mode,*map(float,heats[:3]),drive_loss_heat=tuple(map(float,heats[3:])) if m.drive_loss is not None else (0.,0.),thermal_energy=tuple(map(float,final[heat_end:heat_end+thermal_count])),thermal_export=tuple(map(float,final[heat_end+thermal_count:pneumatic_start])),pneumatic_state=tuple(map(float,final[pneumatic_start:pneumatic_end])),pneumatic_control=s.pneumatic_control,valve_state=tuple(map(float,final[pneumatic_end:valve_end])),bank_state=tuple(map(float,final[bank_start:])),bank_controls=s.bank_controls,bank_regulator_fault=s.bank_regulator_fault,bank_relief_fault=s.bank_relief_fault)
        if dump_state is not None:
            from dataclasses import replace
            result=replace(result,dump_state=dump_state)
        if inverter_state is not None:
            from dataclasses import replace
            result=replace(result,inverter_state=inverter_state)
        if check:
            validate(m,result)
            if dump_state is not None and m.dump.thermal_hysteresis_K is not None:
                temperature=thermal_law.temperatures(m.thermal,result.thermal_energy)[3]
                boundary=m.thermal.shutdown_K[3]-(m.dump.thermal_hysteresis_K if dump_state.thermal_tripped else 0.)
                margin=(temperature-boundary)*(1 if dump_state.thermal_tripped else -1)
                if margin < -64*np.finfo(float).eps*max(1.,boundary):raise ValueError('Dump thermal transition requires a localized event')
            if diode is not None:
                sign=diode[2]
                if sign and sign*result.circuit[0]<0:raise ValueError('Diode current reversal requires a localized event')
                gap=abs(m.electrical.gear.circuit.kt*result.v[-2])-result.circuit[1]-diode[0]
                if sign==0 and gap>64*np.finfo(float).eps*max(1.,result.circuit[1]):raise ValueError('Diode turn-on requires a localized event')
        return result
    rhs.coordinate_count=n
    rhs.bms_open=opened
    rhs.dump_state=dump_state
    rhs.inverter_state=inverter_state
    rhs.thermal_start=heat_end
    rhs.electrical_rates=electrical_rates
    rhs.ledger_indices=np.r_[np.arange(2*n+3,heat_end),np.arange(heat_end+thermal_count,pneumatic_start),np.arange(pneumatic_start+7,pneumatic_end),np.arange(pneumatic_end+2,valve_end),np.array([],dtype=int) if m.caliper_bank is None else bank_start+bank_law.ledgers(m.caliper_bank)]
    rhs.ledger_positive_indices=tuple(range(heat_end-(2*n+3)))+((len(rhs.ledger_indices)-1,) if m.valves is not None else ())+(tuple(len(rhs.ledger_indices)-len(bank_law.ledgers(m.caliper_bank))+i for i in bank_law.positive_ledgers(m.caliper_bank)) if m.caliper_bank is not None else ())
    rhs.ledger_rates=lambda y,request_override=None:rhs(y,request_override,_rates_only=True)[rhs.ledger_indices]
    rhs.derivative_scales=np.ones_like(y)
    if plant is not None:
        # Physical characteristic units, not looser integration tolerances.
        rhs.derivative_scales[pneumatic_start+np.array([0,2,6])]=.001 # kg
        rhs.derivative_scales[pneumatic_start+4]=.001 # m
        rhs.derivative_scales[pneumatic_start+5]=.1 # m/s
    if m.caliper_bank is not None:
        b=m.caliper_bank
        rhs.derivative_scales[bank_start+np.array([0,2]+[j for i in range(b.supply.count) for j in (5+8*i,9+8*i)])]=.001
        rhs.derivative_scales[bank_start+np.array([7+8*i for i in range(b.supply.count)])]=.001
        rhs.derivative_scales[bank_start+np.array([8+8*i for i in range(b.supply.count)])]=.1
        if b.relief is not None:rhs.derivative_scales[bank_start+b.valve_end+1]=.001
    def derivative_steps(actual,relative_step):
        steps=relative_step*np.maximum(rhs.derivative_scales,np.abs(actual))
        if plant is not None:
            fractions=None if m.valves is None else valve_law.evaluate(m.valves,actual[pneumatic_end:],s.pneumatic_control,float(actual[2*n+1]))[1]['flow_fractions']
            steps[pneumatic_start:pneumatic_end]=pneumatic_law.derivative_steps(plant,actual[pneumatic_start:pneumatic_end],s.pneumatic_control,steps[pneumatic_start:pneumatic_end],flow_fractions=fractions)
        return steps
    rhs.derivative_steps=derivative_steps
    return y,rhs,finish


def step(m,s,dt,*,request=0.,clutch_capacity=10.,brake_capacity=10.,isolated=None,method='rk4',friction=None,state_friction=None,environment=None,_event_probe=False,fixed=()):
    validate(m,s);finite(dt,'dt',positive=True)
    if method not in ('rk4','midpoint'):raise ValueError('Known integration method required')
    h=min(w.reference_element(m.mechanical,s.q[6],i)[0] for i in range(m.mechanical.cells))
    if dt>m.electrical.transfer.dt:raise ValueError('Electrical step cap exceeded')
    if method=='rk4' and dt>.05*h/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(s.v[6])):raise ValueError('Unresolved joined explicit step')
    y,rhs,finish=interval(m,s,request=request,clutch_capacity=clutch_capacity,brake_capacity=brake_capacity,
        isolated=isolated,friction=friction,state_friction=state_friction,environment=environment,_event_probe=_event_probe,fixed=fixed)
    if method=='rk4':
        a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);final=y+dt*(a+2*b+2*c+d)/6
    else:
        def residual(change):return change-dt*rhs(y+change/2)
        solution=root(residual,np.zeros_like(y),method='hybr',options=dict(xtol=1e-10,maxfev=400))
        error=float(np.max(np.abs(residual(solution.x))))
        if not solution.success or error>2e-9:raise RuntimeError(f'Joined implicit solve rejected: {solution.message}; residual={error}')
        final=y+solution.x
    return finish(final,dt)
