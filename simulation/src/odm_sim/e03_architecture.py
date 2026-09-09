"""Comparable quasistatic drive/storage screens, not dynamic qualification."""
import math


def positive(v,name,zero=False):
    if type(v) not in (int,float) or not math.isfinite(v) or (v<0 if zero else v<=0): raise ValueError(name)
    return v


def drum(core,flange,width,diameter,pitch_factor,length,density,empty_inertia):
    for name,v in locals().copy().items(): positive(v,name,zero=name in ('length','empty_inertia'))
    pitch=diameter*pitch_factor; turns=math.floor(width/pitch); layers=math.floor((flange-core)/diameter)
    if turns<1 or layers<1: raise ValueError('No full layer fits')
    radii=[core+(i+.5)*diameter for i in range(layers)]
    capacities=[turns*math.hypot(2*math.pi*r,pitch) for r in radii]
    capacity=sum(capacities)
    if length>capacity+1e-10: raise ValueError('Overfilled drum')
    remaining=length; inertia=empty_inertia; active=radii[0]
    for radius,cap in zip(radii,capacities):
        used=min(remaining,cap)
        if used>0: active=radius
        inertia+=used*density*radius**2; remaining-=used
    return dict(capacity_m=capacity,radius_m=active,inertia_kg_m2=inertia,rope_mass_kg=length*density,
                turns_per_layer=turns,layers=layers)


def screen(config,architecture,stored_m,line_speed_m_s,tension_n,mu=None):
    if architecture not in ('winding_drum','traction_capstan'): raise ValueError('Unknown architecture')
    positive(line_speed_m_s,'speed',zero=True); positive(tension_n,'tension',zero=True)
    d=config['drive']; s=config['storage']; duty=config['duty']; m=config['motor']; b=config['battery']
    geometry=drum(s['core_radius_m'],s['flange_radius_m'],s['width_m'],s['diameter_m'],s['pitch_factor'],stored_m,s['line_density_kg_m'],s['empty_drum_inertia_kg_m2'])
    if architecture=='winding_drum':
        radius=geometry['radius_m']; inertia=geometry['inertia_kg_m2']; tail=0.; retention=s['termination_capacity_n']
    else:
        radius=d['capstan_radius_m']; inertia=d['capstan_inertia_kg_m2']; tail=d['tail_tension_n']
        friction=d['friction_coefficient'] if mu is None else positive(mu,'mu',zero=True)
        retention=tail*math.exp(friction*2*math.pi*d['wraps'])
    ratio=d['ratio']; eta=d['motoring_efficiency']; output_torque=max(0.,tension_n-tail)*radius
    current=output_torque/(ratio*eta*m['kt_nm_a'])+m['no_load_current_a'] if line_speed_m_s else 0.
    omega=line_speed_m_s/radius*ratio
    voltage=m['ke_v_s_rad']*omega+current*m['resistance_ohm']
    power=2*(voltage*current/b['esc_efficiency']+b['idle_power_w_each']) if line_speed_m_s else 0.
    discriminant=b['ocv_v']**2-4*b['resistance_ohm']*power
    feasible_bus=discriminant>=0
    bus=(b['ocv_v']+math.sqrt(discriminant))/2 if feasible_bus else 0.
    bus_current=power/bus if bus else math.inf
    payout_force=inertia*duty['payout_acceleration_m_s2']/radius**2+s['bearing_drag_n']
    gates=dict(retention=tension_n<=retention,output_torque=output_torque<=d['gearbox_output_limit_nm'],
               current=current<=m['phase_current_limit_a'],voltage=voltage<=b['modulation']*bus,
               bus=feasible_bus and bus_current<=b['discharge_limit_a'],
               holding=tension_n*radius<=d['load_side_brake_nm'])
    return dict(architecture=architecture,stored_m=stored_m,line_speed_m_s=line_speed_m_s,tension_n=tension_n,
                radius_m=radius,output_torque_nm=output_torque,phase_current_a=current,motor_rpm=omega*60/(2*math.pi),
                required_motor_voltage_v=voltage,bus_voltage_v=bus,bus_current_a=bus_current if feasible_bus else None,
                retention_capacity_n=retention,capacity_m=geometry['capacity_m'],rope_mass_kg=geometry['rope_mass_kg'],
                payout_force_at_declared_acceleration_n=payout_force,payout_target_passed=payout_force<=duty['payout_force_budget_n'],
                loaded_motion_gates=gates,loaded_motion_passed=all(gates.values()),
                holding_path='candidate load-side spring brake; explicitly replaces upstream-only holding topology')
