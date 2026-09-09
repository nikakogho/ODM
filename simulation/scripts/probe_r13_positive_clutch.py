"""Reduced positive-clutch switching, misalignment and power-loss campaign."""
import argparse
from dataclasses import asdict
import hashlib
import math
from pathlib import Path
import sys
import time
import numpy as np
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_positive_clutch_reference as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


def retained_state(p,torque):
    if abs(torque)>=m.retention_limit_Nm(p): raise m.EnergyError('No stable closed equilibrium in this retention model')
    if torque==0: return m.State(q=(0.,0.,p.travel_m))
    slope=p.travel_m/p.flank_width_rad; contact=abs(torque)/slope
    def balance(x):
        s=x/p.travel_m
        return 32*p.latch_barrier_J/p.travel_m*s*(s-1)*(2*s-1)+contact
    x=brentq(balance,(.5+1/math.sqrt(12))*p.travel_m,p.travel_m,xtol=1e-15)
    phase=math.copysign(p.backlash_half_angle_rad+(p.travel_m-x+contact/p.normal_stiffness_N_per_m)/slope,torque)
    return m.State(q=(phase,0.,x))


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); a=parser.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite positive-clutch evidence')
    a.output.mkdir(parents=True); p=m.Parameters(); before=manifest(); rows=[]
    cases=(('engage_aligned',m.State(),1.,-1.,300.),('blocked_misaligned',m.State(q=(.1,0.,0.)),0.,0.,300.),
           ('moving_attempt',m.State(q=(-.04,0.,0.),v=(20.,0.,0.)),0.,0.,300.),
           ('open_under_load',retained_state(p,1.),1.,-1.,-300.),('power_loss_closed',retained_state(p,1.),1.,-1.,0.),
           ('power_loss_open',m.State(q=(.1,0.,0.),v=(1.,-1.,0.)),0.,0.,0.))
    for name,initial,tin,tout,actuator in cases:
        for dt in (1e-5,5e-6,2.5e-6):
            duration=.01; count=round(duration/dt); state=initial; e0=m.energy(p,state); peak_force=0.; peak_torque=0.; maximum_overlap=initial.q[2]
            saved=None; trace=[]; start=time.perf_counter()
            def loads(t,q=None,v=None):
                pulse=math.sin(math.pi*t/.002)**2 if 0<t<.002 else 0.
                return tin,tout,actuator*pulse
            failure=None; restart=False
            try:
                for index in range(count):
                    state=m.step(p,state,dt,loads); result=m.evaluate(p,state.q,state.v,loads(state.time_s))
                    peak_force=max(peak_force,result['contact_force_N']); peak_torque=max(peak_torque,abs(result['contact_torque_Nm'])); maximum_overlap=max(maximum_overlap,state.q[2])
                    if (index+1)%(count//20)==0: trace.append({'time_s':state.time_s,'q':state.q,'v':state.v,'heat_J':state.heat_J,'work_J':state.external_work_J,
                        'energy_closure_J':m.energy(p,state)+state.heat_J-state.external_work_J-e0})
                    if index+1==count//2: saved=state
                elapsed=time.perf_counter()-start; resumed=saved
                for _ in range(count-count//2): resumed=m.step(p,resumed,dt,loads)
                restart=resumed==state
            except Exception as exc: failure=str(exc); elapsed=time.perf_counter()-start
            row={'case':name,'dt':dt,'duration':duration,'elapsed_s':elapsed,'failure':failure,'restart_exact':restart,'initial':asdict(initial),'final':asdict(state),
                 'initial_energy_J':e0,'energy_closure_J':m.energy(p,state)+state.heat_J-state.external_work_J-e0,'peak_contact_force_N':peak_force,
                 'peak_contact_torque_Nm':peak_torque,'maximum_overlap_m':maximum_overlap,'trace':trace}
            rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({key:value for key,value in row.items() if key not in ('trace','initial','final')}),flush=True)
    fine=[row for row in rows if row['dt']==2.5e-6]
    gates={'completed_and_restarted':all(row['failure'] is None and row['restart_exact'] for row in rows),
           'fine_energy_ledger':all(abs(row['energy_closure_J'])<1e-4*max(row['initial_energy_J']+abs(row['final']['external_work_J']),.01) for row in fine),
           'misaligned_attempt_blocked':next(row for row in fine if row['case']=='blocked_misaligned')['maximum_overlap_m']<.1*p.travel_m,
           'closed_retained_without_actuator':abs(next(row for row in fine if row['case']=='power_loss_closed')['final']['q'][2]-retained_state(p,1.).q[2])<1e-9,
           'open_retained_without_actuator':next(row for row in fine if row['case']=='power_loss_open')['final']['q'][2]==0.,
           'nonnegative_heat':all(row['final']['heat_J']>=0 for row in rows)}
    (a.output/'summary.json').write_text(dumps({'rows':rows,'gates':gates,'passed':all(gates.values()),'parameters':asdict(p),
        'source_manifest':before,'sources_unchanged':before==manifest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope':'Provisional fixed-housing tapered-clearance/double-well reference; no selected tooth drawing, overload fracture, carrier or actual drive integration.'}))
