"""Declared wear/heat/controller-error variants of the same service driver.

Separate process-local wrapper preserves the frozen nominal campaign sources.
No new physical solver. Initial hot energy is owned by the sink driver.
"""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from scripts import run_n10_sink_service as service


VARIANTS={
    'worn_6mm':dict(wear_m=.006096,fade_fraction=0.,loss_fraction=.06),
    'worn_7_6mm':dict(wear_m=.00762,fade_fraction=0.,loss_fraction=.06),
    'hot_half_capacity':dict(wear_m=0.,fade_fraction=.5,loss_fraction=.06),
    'hot_fifth_capacity':dict(wear_m=0.,fade_fraction=.8,loss_fraction=.06),
    'loss_uncompensated':dict(wear_m=0.,fade_fraction=0.,loss_fraction=0.),
    'loss_double_estimate':dict(wear_m=0.,fade_fraction=0.,loss_fraction=.12),
}
_active=False


def fixture(variant,original):
    if variant not in VARIANTS:raise ValueError('Declared robustness variant required')
    p=VARIANTS[variant];m,env,state,fixed,wear=original('healthy');core=service.core
    if p['wear_m']:
        spec,_=core.catalogue.parse(Path('simulation/configs/pfs47-catalogue-screen.json').read_bytes())
        brake,wear=core.worn.reference(spec,core.pneu.Parameters(flow_viscosity_Pa_s=1.85e-5),wear_m=p['wear_m'],
            friction_coefficient=.35,braking_radius_m=.079502,count=2)
        m=replace(m,pneumatic=brake)
        s=replace(core.d.initial(m,stretch=1+(m.mechanical.hook_mass+m.mechanical.density/2)*9.81/m.mechanical.ea),isolated=False)
    else:s=state.drive
    if p['fade_fraction']:
        energies=list(s.thermal_energy)
        temperature=m.thermal.derate_K[7]+p['fade_fraction']*(m.thermal.shutdown_K[7]-m.thermal.derate_K[7])
        energies[7]=(temperature-m.thermal.ambient_K)*m.thermal.capacity_J_K[7]
        s=replace(s,thermal_energy=tuple(energies))
    modes=core.h.select(m,s,(120.,None),known_zero=(0,1),environment=env,fixed=fixed)
    static=[i for i,mode in enumerate(modes) if mode==0]
    mode='both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'
    state=core.h.State(replace(s,mode=mode),modes)
    capacity=core.d.capacity_limits(m,s.thermal_energy,(120.,None),s.pneumatic_state)[1]
    check=dict(initial_modes=modes,initial_brake_capacity_Nm=capacity,
        admissible_initial_brake_hold=modes==(0,0),parameters=p,initial_thermal_offset_J=service.thermal_offset(m,state))
    return (m,env,state,fixed,wear),check


def run(output,*,variant,tolerance=1e-7,initial_only=False):
    global _active
    if _active:raise ValueError('Nested process-local driver override forbidden')
    if output.exists():raise ValueError('Fresh conditioned output required')
    original_fixture=service.fixture;original_sources=service.sources;original_force=service.timing.Schedule.force
    data,check=fixture(variant,original_fixture)
    own=lambda:{str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if initial_only or not check['admissible_initial_brake_hold']:
        result=dict(variant=variant,initial_check=check,mission_run=False,passed=False,
            outcome='initial_hold_available_not_mission_qualified' if check['admissible_initial_brake_hold'] else 'no_admissible_initial_brake_hold',
            model=service.asdict(data[0]),initial=service.asdict(data[2]),source_manifest={**original_sources(),**own()},hardware_safe=False)
        output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        print({k:v for k,v in result.items() if k not in ('model','initial','source_manifest')},flush=True);return result
    def modified_fixture(condition):
        if condition!='healthy':raise ValueError('Do not silently combine independent scenarios')
        return data
    def modified_force(schedule,state,**kw):
        return original_force(schedule,state,**kw,loss_fraction=VARIANTS[variant]['loss_fraction'])
    _active=True;service.fixture=modified_fixture;service.sources=lambda:{**original_sources(),**own()};service.timing.Schedule.force=modified_force
    try:
        result=service.run(output,condition='healthy',tolerance=tolerance)
        result.update(variant=variant,initial_check=check,mission_run=True)
        # Bind variant/controller history explicitly, including restart inputs.
        for name in result['checkpoints']:
            path=output/(name+'.json');cp=json.loads(path.read_bytes());cp['conditioned_variant']=variant;cp['conditioned_parameters']=VARIANTS[variant]
            path.write_text(service.core.restart.canonical(cp),encoding='utf-8')
        (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        return result
    finally:
        service.fixture=original_fixture;service.sources=original_sources;service.timing.Schedule.force=original_force;_active=False


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--variant',choices=VARIANTS,required=True);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);p.add_argument('--initial-only',action='store_true')
    a=p.parse_args();r=run(a.output,variant=a.variant,tolerance=a.tolerance,initial_only=a.initial_only)
    raise SystemExit(0 if a.initial_only or r['passed'] else 1)
