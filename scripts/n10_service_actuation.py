"""One service-command adapter for legacy and independently owned calipers."""
from dataclasses import asdict,replace


def powered(model,state):
    return all(c.powered for c in state.bank_controls) if model.caliper_bank is not None else state.pneumatic_control.powered


def release(model,state,value):
    if type(value) is not bool:raise ValueError('Explicit release command required')
    if model.caliper_bank is not None:
        active=set(model.caliper_bank.active_calipers)
        return replace(state,bank_controls=tuple(replace(c,release=value) if i in active else c for i,c in enumerate(state.bank_controls)))
    return replace(state,pneumatic_control=replace(state.pneumatic_control,release=value))


def commands(model,state):
    if model.caliper_bank is not None:
        result=dict(bank_controls=[asdict(c) for c in state.bank_controls],bank_regulator_fault=state.bank_regulator_fault)
        if model.caliper_bank.relief is not None:result['bank_relief_fault']=state.bank_relief_fault
        return result
    return dict(pneumatic_control=asdict(state.pneumatic_control))


def bank_fixture(original):
    from scripts import n10_caliper_bank as bank,n10_worn_brake as worn,disc_caliper_screen as catalogue
    from experiments import variational_electrical as d,variational_hybrid as h
    from pathlib import Path
    m,env,state,fixed,_=original('healthy')
    p=bank.Parameters(friction_coefficient=.35)
    spec,_=catalogue.parse(Path('simulation/configs/pfs47-catalogue-screen.json').read_bytes())
    brake,wear=worn.reference(spec,p.supply.caliper,wear_m=0.,friction_coefficient=.35,braking_radius_m=p.braking_radius_m,count=1)
    p=replace(p,supply=replace(p.supply,caliper=brake.plant))
    m=replace(m,pneumatic=None,valves=None,caliper_bank=p)
    s=replace(d.initial(m,stretch=1+(m.mechanical.hook_mass+m.mechanical.density/2)*9.81/m.mechanical.ea),isolated=False)
    modes=h.select(m,s,(120.,None),known_zero=(0,1),environment=env,fixed=fixed)
    if modes!=(0,0):raise ValueError('Supported bank initial hold unavailable')
    return m,env,h.State(replace(s,mode='both'),modes),fixed,wear
