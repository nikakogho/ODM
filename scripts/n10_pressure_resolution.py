"""Pressure-scale Newton perturbations, with a floating-point equality window."""
import numpy as np


def steps(p,state,control,baseline,*,flow_fractions=None):
    # Imported here so the physical law remains the sole owner of gas state.
    from scripts import n10_pneumatic as gas_law
    y=np.asarray(state);result=np.array(baseline,dtype=float,copy=True)
    if result.shape!=(10,) or not np.all(np.isfinite(result)) or np.any(result<=0):raise ValueError('Ten positive derivative steps required')
    pr,_,pc,_=gas_law.gas(p,y);volume=p.dead_volume+p.piston_area*y[4]
    release=control.release and control.powered
    fractions=(float(release),float(not release)) if flow_fractions is None else flow_fractions
    supply=p.supply_area*(1. if control.supply_stuck_open else fractions[0])
    exhaust=(0. if control.exhaust_blocked else p.vent_area*fractions[1])+control.leakage_area
    reservoir_gaps=[];chamber_gaps=[]
    equality=64*np.finfo(float).eps*max(pr,pc,p.ambient_pressure)
    if supply>0 and pr-pc>equality:reservoir_gaps.append(pr-pc);chamber_gaps.append(pr-pc)
    if exhaust>0 and abs(pc-p.ambient_pressure)>equality:chamber_gaps.append(abs(pc-p.ambient_pressure))
    for index,gaps,vol in ((1,reservoir_gaps,p.reservoir_volume),(3,chamber_gaps,volume)):
        if gaps:
            pressure_step=.01*min(gaps)
            floor=32*np.finfo(float).eps*max(1.,abs(y[index]))
            result[index]=min(result[index],max(floor,pressure_step*vol/(p.gamma-1)))
    if chamber_gaps:
        pressure_step=.01*min(chamber_gaps)
        floor=32*np.finfo(float).eps*max(.001,abs(y[4]))
        result[4]=min(result[4],max(floor,pressure_step*volume/(pc*p.piston_area)))
    return result
