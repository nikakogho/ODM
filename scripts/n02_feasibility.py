"""Conditional architecture coordinates; not a launch trajectory or full mission."""
import argparse,hashlib,itertools,json,math
from dataclasses import dataclass,asdict
from pathlib import Path
from scripts import market_capacity_screen as market,disc_caliper_screen as brakes
from simulation.src.odm_sim.e03_architecture import drum
from simulation.src.odm_sim.r05_routing import Rotor,launch_screen

ROOT=Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Design:
    architecture:str='winding_drum'
    core_m:float=.03
    width_m:float=.12
    flange_m:float=.075
    traction_radius_m:float=.03
    disc_m:float=.2032
    calipers_per_drive:int=1
    gear_ratio:float=25.
    gear_mass_kg:float=4.5
    gear_torque_Nm:float=142.
    dry_spool_kg:float=.4
    rope_density_kg_m:float=.015
    tail_retrieve_N:float=40.
    tail_launch_N:float=0.
    guide_drag_N:float=2.
    launcher_work_J:float=500.
    launch_speed_m_s:float=15.
    launcher_mass_kg:float=.55
    projectile_mass_kg:float=.45
    dry_spool_spin_inertia_kg_m2:float=0.
    additional_output_inertia_kg_m2:float=0.


def inventory(d,caliper_mass):
    """Two installed drives. Allocations are named assumptions, not weighed parts."""
    disc=math.pi*(d.disc_m/2)**2*.0039624*7850
    return {'motors':2*1.4,'gearboxes':2*d.gear_mass_kg,'limiters':2*2.48,
        'calipers':2*d.calipers_per_drive*caliper_mass,'discs':2*disc,'spools_and_hubs':2*d.dry_spool_kg,
        'rope_20m_per_side':40*d.rope_density_kg_m,'battery':2.5,'esc_and_cooling':.8,
        'frame_and_guards':2.,'harness_and_connectors':2.,'launchers_and_projectiles':2*(d.launcher_mass_kg+d.projectile_mass_kg),
        'brake_release_supply':1.,'disconnects_and_bearings':1.5,'wiring_contactors_sensing_remote':1.2,
        'traction_and_tail_rollers':.8 if d.architecture=='traction_capstan' else 0.}


def phase_energy_screen(kinetic_J,potential_J,path_dissipation_J):
    """Two nonconcurrent requirements, never the sum of their energy peaks.

    The first is an explicitly requested equal projectile/line-speed state.
    The second is reaching the height after the declared constant path loss,
    with zero retained kinetic energy as an optimistic endpoint bound. Neither
    asserts a trajectory connecting them or simultaneous high-speed flight
    at every inventory slice in the surrounding design envelope.
    """
    if any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in (kinetic_J,potential_J,path_dissipation_J)):
        raise ValueError('Finite nonnegative phase energies required')
    return max(kinetic_J,potential_J+path_dissipation_J)


def assess(d,spec,*,person_kg=120.,angle_deg=0.,lines=1,acceleration=.5,wear_m=.003048,mu=.3,range_m=8.):
    if d.architecture not in ('winding_drum','traction_capstan'):raise ValueError('Architecture')
    for k,v in asdict(d).items():
        if k=='architecture':continue
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:raise ValueError('Finite nonnegative design: '+k)
    if type(d.calipers_per_drive) is not int or d.calipers_per_drive not in (1,2) or d.core_m<=0 or d.width_m<=0 or d.dry_spool_kg<=0:raise ValueError('Geometry and count')
    if not 0<=angle_deg<90 or lines not in (1,2) or person_kg<=0 or acceleration<0 or range_m<=0:raise ValueError('Scenario')
    masses=inventory(d,spec.mass_kg);equipment=sum(masses.values());total=person_kg+equipment
    h=range_m*math.cos(math.radians(angle_deg));horizontal=range_m*math.sin(math.radians(angle_deg))
    force=total*(9.81+acceleration)/(lines*math.cos(math.radians(angle_deg)))
    disc_inertia=.5*(masses['discs']/2)*(d.disc_m/2)**2
    # Winding spool approximated as a core-radius shell; full physical design is N03.
    empty=d.dry_spool_spin_inertia_kg_m2 or d.dry_spool_kg*d.core_m**2
    samples=[]
    for deployed in (0.,4.,8.,12.,16.):
        storage=drum(d.core_m,d.flange_m,d.width_m,.005,1.1,20.-deployed,d.rope_density_kg_m,empty)
        radius=storage['radius_m'] if d.architecture=='winding_drum' else d.traction_radius_m
        # The traction candidate still pays line from the same rotating store.
        # Refer that store through v=R_store*omega_store; zero tail preload
        # does NOT imply zero storage acceleration work.
        j=(storage['inertia_kg_m2']+disc_inertia if d.architecture=='winding_drum' else .00018+disc_inertia+storage['inertia_kg_m2']*(radius/storage['radius_m'])**2)+d.additional_output_inertia_kg_m2
        tail=0. if d.architecture=='winding_drum' else d.tail_retrieve_N
        torque=max(0.,force-tail)*radius;hold=force*radius
        kt=60/(2*math.pi*140);current=torque/(d.gear_ratio*.85*kt)
        omega=.5/radius*d.gear_ratio;voltage=.16*current+kt*omega
        limiter_low=torque/.9;limiter_high=min(149.,d.gear_torque_Nm/1.1)
        brake=brakes.assess(spec,disc_diameter_m=d.disc_m,total_pad_wear_m=wear_m,
            friction_coefficient=mu,required_torque_Nm=1.25*hold,count=d.calipers_per_drive)
        # Reuse only the rotor-speed screen. Its old additive energy expression
        # is not a launch trajectory or a valid sum of nonconcurrent demands.
        launch=launch_screen((Rotor('output-spool-and-disc',j,6500.),),(),'output-spool-and-disc',radius_m=radius,
            projectile_mass_kg=d.projectile_mass_kg,launcher_work_j=d.launcher_work_J,desired_line_speed_m_s=d.launch_speed_m_s,
            travel_m=range_m,guide_drag_n=d.guide_drag_N,tail_tension_n=d.tail_launch_N)
        grav=d.projectile_mass_kg*9.81*h
        # All paid line at projectile speed is a conservative kinetic envelope,
        # not a lower bound or a real predicted velocity profile.
        rope_kinetic=.5*d.rope_density_kg_m*deployed*d.launch_speed_m_s**2
        kinetic=.5*(d.projectile_mass_kg+j/radius**2)*d.launch_speed_m_s**2
        path_loss=(d.guide_drag_N+d.tail_launch_N)*range_m
        phase_screen=phase_energy_screen(kinetic,grav,path_loss)
        power=(lines*(voltage*current+tail*.5)+10.)/.97
        discriminant=42.**2-4*.105*power
        bus=(42.+math.sqrt(discriminant))/2 if discriminant>=0 else 0.
        samples.append(dict(deployed_m=deployed,radius_m=radius,output_inertia_kg_m2=j,
            torque_Nm=torque,holding_torque_Nm=hold,current_A=current,voltage_V=voltage,
            motor_rpm=omega*60/(2*math.pi),copper_W=.16*current**2,
            gear_loss_W=max(0.,force-tail)*.5*(1/.85-1),
            launch_phase_screen_J=phase_screen,launch_state_kinetic_J=kinetic,
            endpoint_projectile_potential_J=grav,declared_path_dissipation_J=path_loss,
            launch_kinetic_envelope_J=kinetic+rope_kinetic,
            electrical_power_W=power,bus_voltage_V=bus,bus_current_A=power/bus if bus else None,
            copper_16s_energy_J=.16*current**2*16,
            brake_ratio=brake['nominal_ratio'],limiter_interval_exists=limiter_low<=limiter_high,
            launch_speed_ok=launch['speed_screen_passed'],capacity_m=storage['capacity_m']))
    speed_min=math.sqrt(9.81*(h+math.hypot(h,horizontal)))
    retention=3500. if d.architecture=='winding_drum' else d.tail_retrieve_N*math.exp(mu*2*math.pi*6)
    gates=dict(mass_target=equipment<=40.,current=max(s['current_A'] for s in samples)<=100.,
        voltage=all(s['voltage_V']<=.95*s['bus_voltage_V'] for s in samples),
        bus_current=all(s['bus_current_A'] is not None and s['bus_current_A']<=90 for s in samples),motor_speed=max(s['motor_rpm'] for s in samples)<=8000.,
        gear=max(s['torque_Nm'] for s in samples)<=d.gear_torque_Nm,
        limiter=all(s['limiter_interval_exists'] for s in samples),brake=min(s['brake_ratio'] for s in samples)>=1,
        retention=force<=retention,launch_energy=max(s['launch_phase_screen_J'] for s in samples)<=d.launcher_work_J,
        ballistic_speed=d.launch_speed_m_s>=speed_min,launch_rotor_speed=all(s['launch_speed_ok'] for s in samples))
    return dict(design=asdict(d),equipment_mass_kg=equipment,mass_inventory_kg=masses,
        scenario=dict(person_kg=person_kg,angle_deg=angle_deg,lines=lines,acceleration=acceleration,range_m=range_m,wear_m=wear_m,mu=mu),
        line_force_N=force,minimum_vacuum_ballistic_speed_m_s=speed_min,
        checks=gates,conditional_candidate=all(gates.values()),
        conditional_except_provisional_mass_goal=all(v for k,v in gates.items() if k!='mass_target'),
        physical_feasibility_established=False,launch_feasible=None,samples=samples,
        launch_screen_scope='Separate phase requirements at five hypothetical equal projectile/line-speed inventory states; not evidence that those states occur in a flight or that a trajectory connects them. Screen rejection is not a universal impossibility result.',
        ideal_8m_vertical_energy_J=total*9.81*8,
        unresolved=['thermal duty and current convention','pack sag/regen/topology','rotor torque/speed and drag profiles during launch',
        'launcher force profile and efficiency','rope potential/aerodynamic/recoil work','disc dynamic energy and cyclic rating',
        'traction tail changeover and repeated storage','exact fit and release timing','complete price and supplier ratings'])


def campaign(output):
    if output.exists():raise ValueError('Fresh output required')
    spec_path=ROOT/'simulation/configs/pfs47-catalogue-screen.json';spec,_=brakes.parse(spec_path.read_bytes())
    files=[Path(__file__),Path(brakes.__file__),ROOT/'simulation/src/odm_sim/e03_architecture.py',ROOT/'simulation/src/odm_sim/r05_routing.py',spec_path,ROOT/'simulation/configs/n-programme-v1.json']
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};rows=[]
    for arch,core,width,count,disc,radius,work in itertools.product(('winding_drum','traction_capstan'),(.02,.03,.04),(.08,.12,.16),(1,2),(.1524,.2032),(.024,.025,.03,.04), (78.75,200.,500.)):
        d=Design(architecture=arch,core_m=core,width_m=width,calipers_per_drive=count,disc_m=disc,traction_radius_m=radius,launcher_work_J=work)
        try:row=assess(d,spec)
        except ValueError as e:
            if str(e)!='Overfilled drum':raise
            row=dict(design=asdict(d),conditional_candidate=False,checks={'capacity':False},reason=str(e))
        row['id']=f'D{len(rows):04}';rows.append(row)
    survivors=[r for r in rows if r['conditional_candidate']]
    over_mass=[r for r in rows if r.get('conditional_except_provisional_mass_goal') and not r['conditional_candidate']]
    output.mkdir(parents=True)
    report=dict(cases=len(rows),conditional_candidates=len(survivors),conditional_except_mass_goal=len(over_mass),hardware_ready=0,
        source_manifest=before,sources_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items()),
        by_architecture={a:sum(r['conditional_candidate'] for r in rows if r['design']['architecture']==a) for a in ('winding_drum','traction_capstan')},
        rejection_counts={k:sum(not r['checks'].get(k,True) for r in rows) for k in sorted({k for r in rows for k in r['checks']})},
        scope='Conditional algebraic design coordinates, including a hypothetical five-inventory speed envelope. Not universal launch bounds. Named mass allocations and missing prices/thermal/capture/structural data prevent physical feasibility claims.')
    for name,obj in [('summary',report),('cases',rows),('survivors',survivors),('over-mass-candidates',over_mass)]:
        (output/f'{name}.json').write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in report.items() if k!='source_manifest'})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();campaign(a.output)
