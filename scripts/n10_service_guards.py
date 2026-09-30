"""Actual-state reference guards; sensor implementation remains N12 work."""
from dataclasses import replace
import numpy as np
from experiments import variational_electrical as d,variational_ports as ports


def release_ready(m,state):
    """10 micrometre numerical clearance is not a manufactured clearance rating."""
    s=state.drive;capacity=d.capacity_limits(m,s.thermal_energy,(120.,None),s.pneumatic_state,s.bank_state)[1]
    if m.caliper_bank is not None:
        p=m.caliper_bank;clearance=min(s.bank_state[7+8*i] for i in p.active_calipers)
        margins=d.bank_law.pressure_margins(p,s.bank_state)
        pressures=[float(p.maximum_gauge_pressure_Pa-margins[i+1]) for i in p.active_calipers]
        checks=dict(pad_clearance=clearance>=1e-5,release_pressure=min(pressures)>=p.minimum_release_gauge_pressure_Pa,pressure_boundary=bool(min(margins)>0.),zero_capacity=capacity==0.,open_brake_mode=state.modes[1]==2)
        return dict(passed=all(checks.values()),checks=checks,clearance_m=clearance,capacity_Nm=capacity,active_chamber_gauge_Pa=pressures)
    checks=dict(pad_clearance=s.pneumatic_state[4]>=1e-5,zero_capacity=capacity==0.,open_brake_mode=state.modes[1]==2)
    return dict(passed=all(checks.values()),checks=checks,clearance_m=s.pneumatic_state[4],capacity_Nm=capacity)


def holding_ready(m,env,state,fixed):
    """Counterfactual disconnect reaction check without changing actual state."""
    s=state.drive;q=np.asarray(s.q);v=np.asarray(s.v)
    slip=float(ports.incidence(m.mechanical,q,'brake')@v)
    capacity=d.capacity_limits(m,s.thermal_energy,(0.,None),s.pneumatic_state,s.bank_state)[1]
    checks=dict(brake_mode=state.modes[1]==0,stationary=abs(slip)<1e-8,capacity=capacity>0.)
    reaction=None;failure=None
    if all(checks.values()):
        candidate=replace(s,mode='brake',isolated=True)
        try:
            y,rhs,_=d.interval(m,candidate,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,fixed=fixed,environment=env)
            rhs(y);reaction=float(rhs.last_reactions['brake'])
            checks['holding_margin']=1.1*abs(reaction)<=capacity
        except (ValueError,RuntimeError) as error:
            failure=repr(error);checks['holding_margin']=False
    else:checks['holding_margin']=False
    return dict(passed=all(checks.values()),checks=checks,brake_speed_rad_s=slip,
                capacity_Nm=capacity,proposed_brake_reaction_Nm=reaction,failure=failure)


def isolation_ready(m,env,state,fixed):
    row=holding_ready(m,env,state,fixed);s=state.drive
    mesh=d.mesh_port(m,np.asarray(s.q),np.asarray(s.v))['torque']
    row['checks'].update(current=abs(s.circuit[0])<1.,mesh=abs(mesh)<1.)
    row.update(passed=all(row['checks'].values()),current_A=s.circuit[0],mesh_Nm=mesh)
    return row
