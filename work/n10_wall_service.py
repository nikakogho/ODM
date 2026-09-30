"""Fresh supported service with restricted air, finite vessel walls and relief.

Uses the common finite-bus bank and actual movement/guards, not the constant-
bus thermal screen. Still a fixed-housing 120 kg point-load bench with ideal
clutch, not the new 66.74 kg equipment inventory or a free wearer.
"""
import argparse,hashlib,json,time,math
from dataclasses import asdict,replace
from pathlib import Path
from scripts import continue_n10_service_cycle as cycle,n10_service_actuation as act,artifact_json
from scripts import n10_service_pressure_window as pressure_window
from work import n10_wall_charging_screen as screen


def fixture(original,case,inlet_area=1e-6,bidirectional_supply=False,body_capacity_J_K=None,body_ambient_conductance_W_K=0.):
    if case not in ('medium_throttled','strong_throttled'):raise ValueError('Declared restricted thermal candidate required')
    if not math.isfinite(inlet_area) or not 1e-7<=inlet_area<=1e-6:raise ValueError('Declared supply-only inlet range required')
    if type(bidirectional_supply) is not bool:raise ValueError('Explicit inlet topology required')
    if body_capacity_J_K is None and body_ambient_conductance_W_K!=0.:raise ValueError('Caliper-body ambient path requires its finite owner')
    bodies=None if body_capacity_J_K is None else cycle.core.d.bank_law.body_port.Parameters((body_capacity_J_K,)*4,(body_ambient_conductance_W_K,)*4)
    m,e,s,fixed,wear=original(cycle.source.fixture)
    design=next(row for row in screen.CASES if row['name']==case);thermal=screen.parameters(design)
    p=m.caliper_bank
    p=replace(p,supply=replace(p.supply,regulator_area=thermal.supply.regulator_area,caliper=replace(p.supply.caliper,reservoir_volume=thermal.supply.caliper.reservoir_volume,supply_area=inlet_area,bidirectional_supply=bidirectional_supply)),relief=thermal.relief,walls=thermal.walls,bodies=bodies)
    m=replace(m,caliper_bank=p)
    s=replace(s,drive=replace(s.drive,bank_state=tuple(cycle.core.d.bank_law.initial(p,cycle.core.d.bank_gravity(m,s.drive.q)))))
    cycle.core.d.validate(m,s.drive)
    modes=cycle.core.h.select(m,s.drive,(120.,None),known_zero=(0,1),environment=e,fixed=fixed)
    if modes!=(0,0):raise ValueError('Fresh actual initial holding modes required')
    return m,e,s,fixed,wear


def run(output,case,tolerance,initial_only=False,release_probe=False,*,inlet_area=1e-6,initial_charge_s=.2,release_wait_s=1.,mechanical_jacobian='finite',inactive_batch_s=.01,budget_s=1800.,bidirectional_supply=False,body_capacity_J_K=None,body_ambient_conductance_W_K=0.):
    if output.exists():raise ValueError('Fresh service candidate required')
    began=time.perf_counter()
    old_fixture=act.bank_fixture;old_sources=cycle.sources
    cycle.service_budget.validate(budget_s,fresh_bank=True,initial_charge_s=initial_charge_s,release_wait_s=release_wait_s)
    files=[Path(__file__),Path(screen.__file__),Path(screen.symmetry.__file__),Path(screen.closed.__file__),Path(pressure_window.__file__),Path(pressure_window.canonical.__file__)]
    own=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    print(dict(phase='initialize',case=case),flush=True)
    data=fixture(old_fixture,case,inlet_area,bidirectional_supply,body_capacity_J_K,body_ambient_conductance_W_K);setup_s=time.perf_counter()-began
    print(dict(phase='initialized',setup_s=setup_s),flush=True)
    if initial_only:
        m,e,s,fixed,wear=data;g=m.caliper_bank.supply.caliper
        result=dict(case=case,scope=__doc__,model=asdict(m),initial=asdict(s),fixed=fixed,wear=wear,sources={**old_sources(),**own()},
            sampled_initial_gas_K=screen.temperatures(m.caliper_bank,s.drive.bank_state).tolist(),hardware_qualified=False,mission_run=False)
        result['setup_s']=setup_s;output.mkdir();(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');return result
    act.bank_fixture=lambda original:data
    cycle.sources=lambda:{**old_sources(),**own()}
    original_release=cycle.core.guards.release_ready;guard=None
    def release_endpoint(m,state):
        nonlocal guard
        guard=original_release(m,state)
        raise RuntimeError('Declared release-probe endpoint; no later motion credited')
    if release_probe:cycle.core.guards.release_ready=release_endpoint
    try:
        result=cycle.run(None,output,travel=.4,tolerance=tolerance,budget_s=budget_s,controller='integral',caliper_bank=True,
            initial_charge_s=initial_charge_s,release_wait_s=release_wait_s,mechanical_jacobian=mechanical_jacobian,inactive_batch_s=inactive_batch_s)
        gas=[];wall=[];bodies=[]
        for r in result['frames']+result['samples']:
            gas.append(screen.temperatures(data[0].caliper_bank,r['bank_state']))
            wall.append(r['bank']['wall_temperature_K'])
            if data[0].caliper_bank.bodies is not None:bodies.append(r['bank']['caliper_body_temperature_K'])
        import numpy as np
        result.update(thermal_candidate=case,wall_service_scope=__doc__,maximum_sampled_gas_K=np.max(gas,axis=0).tolist(),maximum_sampled_wall_K=np.max(wall,axis=0).tolist(),sampled_all_gas_below_373_15_K=bool(np.max(gas)<=373.15),hardware_qualified=False,setup_s=setup_s,total_wrapper_elapsed_s=time.perf_counter()-began,release_probe=release_probe,release_probe_guard=guard)
        result.update(minimum_sampled_gas_K=np.min(gas,axis=0).tolist(),minimum_sampled_wall_K=np.min(wall,axis=0).tolist(),
            sampled_vessel_gas_within_263_15_to_373_15_K=bool(np.min(np.asarray(gas)[:,:2])>=263.15 and np.max(np.asarray(gas)[:,:2])<=373.15))
        if not release_probe:
            result['sampled_release_window']=pressure_window.assess(result)
            result['checks']['sampled_release_window']=result['sampled_release_window']['passed']
            result['checks']['sampled_vessel_temperature']=result['sampled_vessel_gas_within_263_15_to_373_15_K']
            result['checks']['conservative_sampled_gas_temperature']=result['sampled_all_gas_below_373_15_K']
            if bodies:
                result['minimum_sampled_caliper_body_K']=np.min(bodies,axis=0).tolist()
                result['maximum_sampled_caliper_body_K']=np.max(bodies,axis=0).tolist()
                result['checks']['conservative_caliper_body_temperature']=bool(np.min(bodies)>=263.15 and np.max(bodies)<=373.15)
            result['passed']=bool(result['passed'] and all(result['checks'].values()))
        (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');return result
    finally:
        act.bank_fixture=old_fixture;cycle.sources=old_sources;cycle.core.guards.release_ready=original_release


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--case',choices=('medium_throttled','strong_throttled'),required=True);parser.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7)
    group=parser.add_mutually_exclusive_group();group.add_argument('--initial-only',action='store_true');group.add_argument('--release-probe',action='store_true')
    parser.add_argument('--inlet-area',type=float,default=1e-6);parser.add_argument('--initial-charge-s',type=float,default=.2);parser.add_argument('--release-wait-s',type=float,default=1.)
    parser.add_argument('--mechanical-jacobian',choices=('finite','fixed-bank'),default='finite');parser.add_argument('--inactive-batch-s',type=float,choices=(.01,),default=.01)
    parser.add_argument('--budget-s',type=float,default=1800.);parser.add_argument('--bidirectional-supply',action='store_true')
    parser.add_argument('--body-capacity-J-K',dest='body_capacity_J_K',type=float);parser.add_argument('--body-ambient-W-K',dest='body_ambient_conductance_W_K',type=float,default=0.)
    a=parser.parse_args();r=run(a.output,a.case,a.tolerance,a.initial_only,a.release_probe,inlet_area=a.inlet_area,initial_charge_s=a.initial_charge_s,release_wait_s=a.release_wait_s,mechanical_jacobian=a.mechanical_jacobian,inactive_batch_s=a.inactive_batch_s,budget_s=a.budget_s,bidirectional_supply=a.bidirectional_supply,body_capacity_J_K=a.body_capacity_J_K,body_ambient_conductance_W_K=a.body_ambient_conductance_W_K);print({k:r[k] for k in ('case','passed','sampled_all_gas_below_373_15_K','maximum_sampled_gas_K','release_probe_guard') if k in r},flush=True)
