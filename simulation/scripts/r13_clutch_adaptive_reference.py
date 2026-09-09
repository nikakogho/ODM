"""Deterministic local refinement, with no energy projection or hidden state."""
import sys
import math
from simulation.src.odm_sim import r13_positive_clutch_reference as model


def step(p,state,dt,loads,energy_error_rate=5e-7,coordinate_tolerance=1e-9,velocity_tolerance=1e-5,max_depth=30):
    if any(isinstance(v,bool) or not math.isfinite(v) or v<=0 for v in (dt,energy_error_rate,coordinate_tolerance,velocity_tolerance)) or isinstance(max_depth,bool) or not isinstance(max_depth,int) or max_depth<0: raise ValueError('positive finite tolerances and timestep required')
    stats={'accepted_substeps':0,'rk_steps':0,'maximum_depth':0,'roundoff_allowance_J':0.,'absolute_energy_defect_J':0.}
    remaining=energy_error_rate*dt
    stats.update(peak_contact_force_N=0.,peak_contact_torque_Nm=0.,peak_actuator_force_N=0.)
    def advance(start,interval,depth):
        nonlocal remaining
        whole=model.step(p,start,interval,loads)
        half=model.step(p,start,interval/2,loads); fine=model.step(p,half,interval/2,loads); stats['rk_steps']+=3
        qerror=max(abs(a-b)/coordinate_tolerance for a,b in zip(whole.q,fine.q))
        verror=max(abs(a-b)/velocity_tolerance for a,b in zip(whole.v,fine.v))
        first_energy=model.energy(p,start); last_energy=model.energy(p,fine)
        heat_change=fine.heat_J-start.heat_J; work_change=fine.external_work_J-start.external_work_J
        energy_defect=last_energy-first_energy+heat_change-work_change
        roundoff=64*sys.float_info.epsilon*(abs(first_energy)+abs(last_energy)+abs(fine.heat_J)+abs(start.heat_J)+abs(fine.external_work_J)+abs(start.external_work_J))
        charged=max(0.,abs(energy_defect)-roundoff)
        if max(qerror,verror)<=1 and charged<=remaining*.25:
            stats['accepted_substeps']+=2; stats['maximum_depth']=max(stats['maximum_depth'],depth)
            stats['roundoff_allowance_J']+=roundoff
            stats['absolute_energy_defect_J']+=abs(energy_defect); remaining-=charged
            for sample in (half,fine):
                efforts=loads(sample.time_s,sample.q,sample.v); values=model.evaluate(p,sample.q,sample.v,efforts)
                stats['peak_contact_force_N']=max(stats['peak_contact_force_N'],values['contact_force_N'])
                stats['peak_contact_torque_Nm']=max(stats['peak_contact_torque_Nm'],abs(values['contact_torque_Nm']))
                stats['peak_actuator_force_N']=max(stats['peak_actuator_force_N'],abs(efforts[2]))
            return fine
        if depth>=max_depth: raise RuntimeError(f'Clutch refinement budget exceeded at t={start.time_s:.17g}, dt={interval:.6g}, energy={energy_defect:.6g}, roundoff={roundoff:.6g}, qerror={qerror:.6g}, verror={verror:.6g}; no accepted step')
        middle=advance(start,interval/2,depth+1)
        return advance(middle,interval/2,depth+1)
    return advance(state,dt,0),stats
