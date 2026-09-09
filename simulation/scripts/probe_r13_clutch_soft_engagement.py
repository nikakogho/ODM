"""Explicit ideal-feedback actuator screen, not a selected hardware controller."""
import argparse
from dataclasses import asdict
import hashlib
import math
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_positive_clutch_reference as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); a=parser.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite soft-engagement screen')
    a.output.mkdir(parents=True); p=m.Parameters(); before=manifest(); rows=[]
    for dt in (1e-5,5e-6,2.5e-6):
        duration=.04; count=round(duration/dt); state=m.State(); e0=m.energy(p,state); peaks=np.zeros(3); trace=[]; saved=None; start=time.perf_counter()
        def loads(t,q,v):
            if t<.02:
                target=.5*p.travel_m*(1-math.cos(math.pi*t/.02)); speed=.5*p.travel_m*math.pi/.02*math.sin(math.pi*t/.02)
                acceleration=.5*p.travel_m*(math.pi/.02)**2*math.cos(math.pi*t/.02)
            else: target=p.travel_m; speed=0.; acceleration=0.
            s=target/p.travel_m; feedforward=32*p.latch_barrier_J/p.travel_m*s*(s-1)*(2*s-1)+p.axial_mass_kg*acceleration+p.axial_damping_N_s_per_m*speed
            commanded=feedforward+1e6*(target-q[2])+450.*(speed-v[2])
            axial=max(-300.,min(300.,commanded)) if t<.032 else 0.
            torque=0. if t<.024 else .5*(1-math.cos(math.pi*min((t-.024)/.004,1.)))
            return torque,-torque,axial
        for index in range(count):
            state=m.step(p,state,dt,loads); efforts=loads(state.time_s,state.q,state.v); result=m.evaluate(p,state.q,state.v,efforts)
            peaks=np.maximum(peaks,(result['contact_force_N'],abs(result['contact_torque_Nm']),abs(efforts[2])))
            if (index+1)%(count//80)==0: trace.append({'time_s':state.time_s,'q':state.q,'v':state.v,'heat_J':state.heat_J,'work_J':state.external_work_J,
                'actuator_force_N':efforts[2],'contact_force_N':result['contact_force_N'],'contact_torque_Nm':result['contact_torque_Nm'],
                'energy_closure_J':m.energy(p,state)+state.heat_J-state.external_work_J-e0})
            if index+1==count//2: saved=state
        elapsed=time.perf_counter()-start; resumed=saved
        for _ in range(count-count//2): resumed=m.step(p,resumed,dt,loads)
        row={'dt':dt,'duration':duration,'elapsed_s':elapsed,'restart_exact':state==resumed,'final':asdict(state),'peak_contact_force_N':peaks[0],
             'peak_contact_torque_Nm':peaks[1],'peak_actuator_force_N':peaks[2],'energy_closure_J':m.energy(p,state)+state.heat_J-state.external_work_J-e0,'trace':trace}
        rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({key:value for key,value in row.items() if key not in ('trace','final')}),flush=True)
    gates={'restarts':all(row['restart_exact'] for row in rows),'force_bound':all(row['peak_actuator_force_N']<=300 for row in rows),
           'closed_after_actuator_power_loss':rows[-1]['final']['q'][2]>.9*p.travel_m,
           'fine_energy_ledger':abs(rows[-1]['energy_closure_J'])<1e-4*max(abs(rows[-1]['final']['external_work_J']),.01)}
    (a.output/'summary.json').write_text(dumps({'rows':rows,'gates':gates,'passed':all(gates.values()),'source_manifest':before,'sources_unchanged':before==manifest(),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'parameters':asdict(p),
        'scope':'Ideal noiseless axial PD/feedforward, 20 ms closing profile, 300 N force bound, later 1 Nm load, actuator disabled at 32 ms. No actual actuator or safety-controller validation.'}))
