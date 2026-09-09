"""Explicit ideal-feedback actuator screen, not a selected hardware controller."""
import argparse
from dataclasses import asdict,replace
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
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--torque',type=float,default=1.); parser.add_argument('--flank-width',type=float,default=.03)
    parser.add_argument('--load-ramp',type=float,default=.004)
    parser.add_argument('--adaptive',action='store_true')
    parser.add_argument('--timesteps',type=float,nargs='+',default=[1e-5,5e-6,2.5e-6])
    parser.add_argument('--duration',type=float,default=.04); a=parser.parse_args()
    if not np.isfinite(a.torque) or not np.isfinite(a.duration) or a.duration<.04: parser.error('finite torque and duration >= .04 required')
    if not np.isfinite(a.load_ramp) or a.load_ramp<=0 or any(not np.isfinite(dt) or dt<=0 or dt>a.duration/2 for dt in a.timesteps): parser.error('positive ramp and valid timesteps required')
    if a.output.exists(): raise SystemExit('Refusing to overwrite soft-engagement screen')
    a.output.mkdir(parents=True); p=replace(m.Parameters(),flank_width_rad=a.flank_width); before=manifest(); rows=[]
    for dt in a.timesteps:
        duration=a.duration; count=round(duration/dt); state=m.State(); e0=m.energy(p,state); peaks=np.zeros(3); trace=[]; saved=None; start=time.perf_counter()
        def loads(t,q,v):
            if t<.02:
                target=.5*p.travel_m*(1-math.cos(math.pi*t/.02)); speed=.5*p.travel_m*math.pi/.02*math.sin(math.pi*t/.02)
                acceleration=.5*p.travel_m*(math.pi/.02)**2*math.cos(math.pi*t/.02)
            else: target=p.travel_m; speed=0.; acceleration=0.
            s=target/p.travel_m; feedforward=32*p.latch_barrier_J/p.travel_m*s*(s-1)*(2*s-1)+p.axial_mass_kg*acceleration+p.axial_damping_N_s_per_m*speed
            commanded=feedforward+1e6*(target-q[2])+450.*(speed-v[2])
            axial=max(-300.,min(300.,commanded)) if t<.032 else 0.
            torque=0. if t<.024 else a.torque*.5*(1-math.cos(math.pi*min((t-.024)/a.load_ramp,1.)))
            return torque,-torque,axial
        refinement={'accepted_substeps':0,'rk_steps':0,'maximum_depth':0,'roundoff_allowance_J':0.,'absolute_energy_defect_J':0.}
        def advance(current):
            if not a.adaptive: return m.step(p,current,dt,loads)
            from simulation.scripts.r13_clutch_adaptive_reference import step
            result,stats=step(p,current,dt,loads)
            for key in ('accepted_substeps','rk_steps','roundoff_allowance_J','absolute_energy_defect_J'): refinement[key]+=stats[key]
            refinement['maximum_depth']=max(refinement['maximum_depth'],stats['maximum_depth'])
            for key in ('peak_contact_force_N','peak_contact_torque_Nm','peak_actuator_force_N'): refinement[key]=max(refinement.get(key,0.),stats[key])
            return result
        for index in range(count):
            state=advance(state); efforts=loads(state.time_s,state.q,state.v); result=m.evaluate(p,state.q,state.v,efforts)
            peaks=np.maximum(peaks,(result['contact_force_N'],abs(result['contact_torque_Nm']),abs(efforts[2])))
            if (index+1)%(count//80)==0: trace.append({'time_s':state.time_s,'q':state.q,'v':state.v,'heat_J':state.heat_J,'work_J':state.external_work_J,
                'actuator_force_N':efforts[2],'contact_force_N':result['contact_force_N'],'contact_torque_Nm':result['contact_torque_Nm'],
                'energy_closure_J':m.energy(p,state)+state.heat_J-state.external_work_J-e0})
            if index+1==count//2: saved=state
        elapsed=time.perf_counter()-start; resumed=saved; forward_refinement=refinement.copy()
        if a.adaptive: peaks=np.maximum(peaks,[refinement['peak_contact_force_N'],refinement['peak_contact_torque_Nm'],refinement['peak_actuator_force_N']])
        for _ in range(count-count//2): resumed=advance(resumed)
        row={'dt':dt,'duration':duration,'elapsed_s':elapsed,'restart_exact':state==resumed,'final':asdict(state),'peak_contact_force_N':peaks[0],
             'peak_contact_torque_Nm':peaks[1],'peak_actuator_force_N':peaks[2],'energy_closure_J':m.energy(p,state)+state.heat_J-state.external_work_J-e0,'trace':trace,
             'adaptive':a.adaptive,'forward_refinement':forward_refinement}
        rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({key:value for key,value in row.items() if key not in ('trace','final')}),flush=True)
    gates={'restarts':all(row['restart_exact'] for row in rows),'force_bound':all(row['peak_actuator_force_N']<=300 for row in rows),
           'closed_after_actuator_power_loss':rows[-1]['final']['q'][2]>.9*p.travel_m,
           'fine_energy_ledger':abs(rows[-1]['energy_closure_J'])<1e-4*max(abs(rows[-1]['final']['external_work_J']),.01)}
    (a.output/'summary.json').write_text(dumps({'rows':rows,'gates':gates,'passed':all(gates.values()),'source_manifest':before,'sources_unchanged':before==manifest(),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'parameters':asdict(p),
        'load_torque_Nm':a.torque,'load_ramp_s':a.load_ramp,
        'scope':'Ideal noiseless axial PD/feedforward, 20 ms closing profile, 300 N force bound, declared later torque load, actuator disabled at 32 ms. No actual actuator or safety-controller validation.'}))
