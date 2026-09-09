"""Explicit input adapter for the reduced supported model; no legacy edits.

Geometry is in metres, world +Y up. Body inertia uses specified radii of
gyration: I_i = mass*k_i**2, a declared mass-distribution approximation.
"""
from copy import deepcopy
from dataclasses import dataclass, fields, replace
import math
from . import stage12a2_energy_ports as energy
from .stage05_control import Scenario as LegacyDrive

p=energy.prior


class InputError(ValueError): pass


def number(v,name,minimum=0.,strict=True):
    if type(v) not in (float,int) or not math.isfinite(v) or (v<=minimum if strict else v<minimum):
        raise InputError(f'{name}: finite number {">" if strict else ">="} {minimum} required')
    return float(v)


def vec(v,name,positive=False):
    if not isinstance(v,(list,tuple)) or len(v)!=3: raise InputError(name+': three coordinates required')
    return tuple(number(x,name,0. if positive else -math.inf) for x in v)


@dataclass(frozen=True)
class EngineeringDrive(LegacyDrive):
    def __post_init__(self):
        # The old Stage 5 14S-only restriction remains unchanged in its class.
        for key in ('battery_series','battery_parallel'):
            if type(getattr(self,key)) is not int or getattr(self,key)<1: raise InputError('Positive integer cell counts required')
        for key in ('gearbox_ratio','belt_ratio','capstan_radius_m','output_inertia_kg_m2','battery_capacity_a_h','battery_resistance_ohm'):
            number(getattr(self,key),key)
        if not 0<self.gearbox_motoring_efficiency<=1 or not 0<self.gearbox_backdrive_efficiency<=1: raise InputError('Invalid gearbox efficiencies')
        if not self.esc_min_bus_voltage_v<=self.battery_empty_ocv_v<self.battery_full_ocv_v<=self.esc_max_bus_voltage_v: raise InputError('Pack outside declared ESC voltage envelope')
        if not self.battery_empty_ocv_v<self.regen_taper_start_v<self.regen_cutoff_v<=self.battery_full_ocv_v: raise InputError('Invalid regen thresholds')


DRIVE=('capstan_radius_m','gearbox_ratio','belt_ratio','gearbox_motoring_efficiency','gearbox_backdrive_efficiency',
       'output_inertia_kg_m2','brake_input_torque_n_m','limiter_input_setting_n_m','tail_tension_n',
       'capstan_wraps','capstan_mu','motor_kt_n_m_per_a','motor_ke_v_s_per_rad','motor_resistance_ohm',
       'motor_phase_current_limit_a','motor_brake_current_limit_a')
SCHEMA={
 'person':{'mass_kg','lower_fraction'}, 'equipment':{'mass_kg','lower_fraction'},
 'body':{'lower_radius_gyration_m','upper_radius_gyration_m','lower_com_to_joint_local_m','joint_to_upper_com_local_m'},
 'geometry':{'initial_com_world_m','left_eye_lower_local_m','right_eye_lower_local_m','left_receiver_world_m','right_receiver_world_m','wall_plane_z_m','wall_standoff_m'},
 'cable':{'ea_n','damping_n_s_per_m','termination_stiffness_n_per_m','termination_damping_n_s_per_m','available_length_each_m'},
 'drive':set(DRIVE)|{'motor_model','motor_kv_rpm_per_v'},
 'battery':{'series','parallel','cell_empty_v','cell_full_v','cell_resistance_ohm','cell_capacity_ah','pack_discharge_limit_a','pack_regen_limit_a','taper_cell_v','cutoff_cell_v','initial_soc'},
 'initialization':{'settle_duration_s','settle_dt_s'},
}


def export_reference(dynamic,state,eyes):
    a=dynamic.i22b.i21.a5b; b=a.body; d=a.drive; c=a.cable
    # Original allocation: 60/60 person and 18/22 equipment. Export current
    # inertias as gyration radii so nominal values are recovered exactly enough.
    return dict(schema_version=1,name='editable-supported-reference',provenance='provisional; exported from E01, not measured',
      person=dict(mass_kg=120.,lower_fraction=.5),equipment=dict(mass_kg=40.,lower_fraction=.45),
      body=dict(lower_radius_gyration_m=[math.sqrt(i/b.lower_mass_kg) for i in b.lower_inertia_local_kg_m2],
                upper_radius_gyration_m=[math.sqrt(i/b.upper_mass_kg) for i in b.upper_inertia_local_kg_m2],
                lower_com_to_joint_local_m=b.lower_com_to_joint_local_m,joint_to_upper_com_local_m=b.joint_to_upper_com_local_m),
      geometry=dict(initial_com_world_m=p.body._kinematics(b,state.body_state_26)['com'],left_eye_lower_local_m=eyes[0],right_eye_lower_local_m=eyes[1],
                    left_receiver_world_m=a.left_receiver_m,right_receiver_world_m=a.right_receiver_m,wall_plane_z_m=dynamic.i22b.wall_plane_z_m,wall_standoff_m=dynamic.i22b.wall_standoff_m),
      cable=dict(ea_n=c.base.axial_rigidity_ea_n,damping_n_s_per_m=c.base.reduced_axial_damping_n_s_per_m,
                 termination_stiffness_n_per_m=c.termination_stiffness_n_per_m,termination_damping_n_s_per_m=c.termination_damping_n_s_per_m,available_length_each_m=a.total_cable_length_m),
      drive=dict({k:getattr(d,k) for k in DRIVE},motor_model='Flipsky 63100',motor_kv_rpm_per_v=140.),
      battery=dict(series=d.battery_series,parallel=d.battery_parallel,cell_empty_v=d.battery_empty_ocv_v/d.battery_series,
                   cell_full_v=d.battery_full_ocv_v/d.battery_series,cell_resistance_ohm=d.battery_resistance_ohm*d.battery_parallel/d.battery_series,
                   cell_capacity_ah=d.battery_capacity_a_h,pack_discharge_limit_a=d.battery_discharge_limit_a,pack_regen_limit_a=d.battery_regen_limit_a,
                   taper_cell_v=d.regen_taper_start_v/d.battery_series,cutoff_cell_v=d.regen_cutoff_v/d.battery_series,initial_soc=state.battery_soc),
      initialization=dict(settle_duration_s=4.,settle_dt_s=.001))


def validate(config):
    if not isinstance(config,dict) or set(config)!=set(SCHEMA)|{'schema_version','name','provenance'}: raise InputError('Unknown or missing top-level inputs')
    if type(config['schema_version']) is not int or config['schema_version']!=1: raise InputError('Expected schema 1')
    if any(not isinstance(config[k],str) or not config[k].strip() for k in ('name','provenance')): raise InputError('Name and provenance required')
    for section,keys in SCHEMA.items():
        if not isinstance(config[section],dict) or set(config[section])!=keys: raise InputError(section+': unknown or missing fields')
    for section in ('person','equipment'):
        number(config[section]['mass_kg'],section,strict=section=='person')
        f=number(config[section]['lower_fraction'],section,strict=False)
        if f>1: raise InputError('Allocation fraction exceeds one')
    for key,v in config['body'].items():
        values=vec(v,key,positive='gyration' in key)
        if 'gyration' in key:
            squared=[x*x for x in values]
            if 2*max(squared)>sum(squared)+1e-12: raise InputError('Principal inertias violate triangle inequality')
    for key,v in config['geometry'].items():
        if key.endswith('_m') and key not in ('wall_plane_z_m','wall_standoff_m'): vec(v,key)
        else: number(v,key,minimum=-math.inf if key=='wall_plane_z_m' else 0.)
    for key,v in config['cable'].items(): number(v,key,strict='damping' not in key)
    for key in DRIVE: number(config['drive'][key],key,strict=key not in ('tail_tension_n','capstan_mu'))
    d=config['drive']
    if d['motor_model']!='Flipsky 63100' or d['motor_kv_rpm_per_v']!=140: raise InputError('Purchased motor identity is fixed')
    b=config['battery']
    for key,v in b.items():
        if key in ('series','parallel'):
            if type(v) is not int or v<1: raise InputError('Integer positive cell count required')
        else: number(v,key,strict=key not in ('pack_regen_limit_a','initial_soc'))
    if b['initial_soc']>1: raise InputError('SOC exceeds one')
    if not b['cell_empty_v']<b['taper_cell_v']<b['cutoff_cell_v']<=b['cell_full_v']: raise InputError('Cell voltage ordering invalid')
    init=config['initialization']
    for key,v in init.items(): number(v,key)
    if not 1<=init['settle_duration_s']<=10 or not .0001<=init['settle_dt_s']<=.001: raise InputError('Initialization outside bounded supported solver range')
    if abs(round(init['settle_duration_s']/init['settle_dt_s'])*init['settle_dt_s']-init['settle_duration_s'])>1e-10: raise InputError('Settle interval must contain whole steps')
    return deepcopy(config)


def adapt(dynamic,initial,eyes,config):
    """Rebuild body, drive, battery, cable and geometry; do not reuse old motion."""
    c=validate(config); state=deepcopy(initial); a=dynamic.i22b.i21.a5b; old=a.body
    lower=sum(c[s]['mass_kg']*c[s]['lower_fraction'] for s in ('person','equipment'))
    total=sum(c[s]['mass_kg'] for s in ('person','equipment')); upper=total-lower
    if min(lower,upper)<=0: raise InputError('Both dynamic body segments need positive mass')
    g=c['geometry']; bd=c['body']; bb=c['battery']; n=bb['series']; parallel=bb['parallel']
    newbody=replace(old,lower_mass_kg=lower,upper_mass_kg=upper,
        lower_inertia_local_kg_m2=tuple(lower*k*k for k in bd['lower_radius_gyration_m']),upper_inertia_local_kg_m2=tuple(upper*k*k for k in bd['upper_radius_gyration_m']),
        lower_com_to_joint_local_m=tuple(bd['lower_com_to_joint_local_m']),joint_to_upper_com_local_m=tuple(bd['joint_to_upper_com_local_m']),
        initial_com_m=tuple(g['initial_com_world_m']),left_anchor_world_m=tuple(g['left_receiver_world_m']),right_anchor_world_m=tuple(g['right_receiver_world_m']))
    args={f.name:getattr(a.drive,f.name) for f in fields(a.drive)}; args.update({k:c['drive'][k] for k in DRIVE})
    args.update(moving_mass_kg=total,battery_series=n,battery_parallel=parallel,battery_capacity_a_h=bb['cell_capacity_ah'],
                battery_empty_ocv_v=n*bb['cell_empty_v'],battery_full_ocv_v=n*bb['cell_full_v'],battery_resistance_ohm=n/parallel*bb['cell_resistance_ohm'],
                battery_discharge_limit_a=bb['pack_discharge_limit_a'],battery_regen_limit_a=bb['pack_regen_limit_a'],
                regen_taper_start_v=n*bb['taper_cell_v'],regen_cutoff_v=n*bb['cutoff_cell_v'],
                battery_thermal_capacitance_j_per_k=a.drive.battery_thermal_capacitance_j_per_k*n*parallel/(a.drive.battery_series*a.drive.battery_parallel))
    drive=EngineeringDrive(**args); cc=c['cable']
    base=replace(a.cable.base,axial_rigidity_ea_n=cc['ea_n'],reference_stiffness_n_per_m=cc['ea_n']/a.cable.base.reference_length_m,reduced_axial_damping_n_s_per_m=cc['damping_n_s_per_m'])
    cable=replace(a.cable,base=base,termination_stiffness_n_per_m=cc['termination_stiffness_n_per_m'],termination_damping_n_s_per_m=cc['termination_damping_n_s_per_m'])
    anew=replace(a,body=newbody,drive=drive,cable=cable,capstan_radius_m=drive.capstan_radius_m,total_cable_length_m=cc['available_length_each_m'],
                 left_receiver_m=tuple(g['left_receiver_world_m']),right_receiver_m=tuple(g['right_receiver_world_m']),
                 initial_com_m=tuple(g['initial_com_world_m']),output_equivalent_mass_kg=drive.output_inertia_kg_m2/drive.capstan_radius_m**2)
    changed=replace(dynamic,i22b=replace(dynamic.i22b,i21=replace(dynamic.i22b.i21,a5b=anew),wall_plane_z_m=g['wall_plane_z_m'],wall_standoff_m=g['wall_standoff_m']))
    kin=p.body._kinematics(old,state.body_state_26); ql,qu=kin['ql'],kin['qu']
    separation=p.body.add(p.body.rotate(ql,newbody.lower_com_to_joint_local_m),p.body.rotate(qu,newbody.joint_to_upper_com_local_m))
    pl=p.body.sub(tuple(g['initial_com_world_m']),p.body.scale(separation,upper/total)); pu=p.body.add(pl,separation); zero=(0.,0.,0.)
    state.body_state_26=p.body._pack(pl,ql,zero,zero,pu,qu,zero,zero)
    for side in p.SIDES:
        delta=p.body.sub(getattr(anew,side+'_receiver_m'),getattr(a,side+'_receiver_m'))
        projectile=state.projectiles[side]; projectile.p=p.body.add(projectile.p,delta); projectile.v=projectile.w=zero
        axis=state.axes[side]; axis.retrieved_m=0.; axis.omega_rad_per_s=axis.phase_command_a=axis.phase_current_a=0.
    state.battery_soc=bb['initial_soc']; state.bus_voltage_v=drive.ocv_v(state.battery_soc)
    neweyes=tuple(tuple(g[side+'_eye_lower_local_m']) for side in p.SIDES)
    physics=energy.PhysicsPorts(neweyes,'consistent')
    lines={side:physics.line_state(anew,side,state.body_state_26,state.projectiles[side]) for side in p.SIDES}
    vertical=sum(r['direction'][1] for r in lines.values())
    if vertical<=.1: raise InputError('Receiver geometry cannot support this upward-line reference')
    target=total*anew.gravity_m_per_s2/vertical
    for side,row in lines.items():
        paid=(row['chord']-target/cc['termination_stiffness_n_per_m'])/(1+target/cc['ea_n'])
        if not base.short_length_regularization_m<paid<=cc['available_length_each_m']: raise InputError('Required line length outside available/model range')
        r=state.projectiles[side]; r.paid_length_m=r.paid_length_at_clutch_m=paid; r.output_angle_rad=paid/drive.capstan_radius_m; r.output_omega_rad_per_s=0.
        r.last_tension_n=target; r.last_chord_m=row['chord']
    return changed,state,neweyes,dict(total_mass_kg=total,lower_mass_kg=lower,upper_mass_kg=upper,initial_target_each_n=target,
        pack_capacity_ah=drive.battery_pack_capacity_a_h,pack_full_voltage_v=drive.battery_full_ocv_v,pack_resistance_ohm=drive.battery_resistance_ohm,
        total_ratio=drive.total_ratio,brake_output_torque_n_m=drive.brake_output_torque_n_m,
        inertia_model='specified radii of gyration held fixed as segment mass changes; diagonal inertia only',
        old_motion_reused=False,input_sha256=p.digest(c))


def prepare(dynamic,initial,eyes,config):
    changed,state,neweyes,derived=adapt(dynamic,initial,eyes,config)
    init=config['initialization']
    state,settling=p.yoke._settle(changed,state,init['settle_duration_s'],init['settle_dt_s'],neweyes)
    audit=p.yoke._infinitesimal_audit(changed,state,.0001,neweyes)
    gates=dict(linear_acceleration=audit['maximum_initial_segment_linear_acceleration_m_per_s2']<=.05,
        angular_acceleration=audit['maximum_initial_segment_angular_acceleration_rad_per_s2']<=.05,
        speed=settling['final_com_speed_m_per_s']<=.005,angular_speed=settling['final_maximum_segment_angular_speed_rad_per_s']<=.01,
        joint_gap=audit['initial_joint_position_gap_m']<=1e-7)
    checkpoint=deepcopy(changed.checkpoint); checkpoint.update(absolute_time_s=state.time_s,runtime=p.yoke._serialize_runtime(state),
        engineering_input_sha256=derived['input_sha256'],status='E02_RECONSTRUCTED_SUPPORTED_INITIAL_STATE')
    changed=replace(changed,checkpoint=checkpoint)
    return changed,state,neweyes,dict(derived=derived,settling=settling,initial_audit=audit,initialization_gates=gates,ready=all(gates.values()))
