"""Finite regulated-air reference with independent supported calipers.

Reduced regulator area-response law, not measured Festo dynamics. One tank,
one manifold, N individual chamber/piston states and all gas/heat exports.
Supports hold the housings; flow momentum and moving housing are not joined.
"""
from dataclasses import dataclass,field,replace
import math
import numpy as np
from scripts import n10_pneumatic as gas


@dataclass(frozen=True)
class Parameters:
    caliper: gas.Parameters=field(default_factory=lambda:replace(gas.Parameters(),reservoir_volume=.00005,dead_volume=.00014,
        reservoir_conductance=0.,flow_viscosity_Pa_s=1.85e-5))
    count:int=4
    tank_volume:float=.004
    initial_gauge:float=1400000.
    setpoint_gauge:float=635000.
    regulator_area:float=4e-6
    regulator_band:float=50000.
    regulator_time:float=.002
    tank_conductance:float=0.
    manifold_conductance:float=0.

    def __post_init__(self):
        if not isinstance(self.caliper,gas.Parameters) or type(self.count) is not int or not 1<=self.count<=4:raise ValueError('One to four explicit calipers required')
        if self.caliper.reservoir_conductance!=0:raise ValueError('Manifold heat has one separate owner')
        for k,v in vars(self).items():
            if k in ('caliper','count'):continue
            if type(v) not in (float,int) or not math.isfinite(v) or (v<0 if k in ('tank_conductance','manifold_conductance','initial_gauge','regulator_area') else v<=0):raise ValueError('Physical regulated-supply parameter required')


def initial(p):
    g=p.caliper;high=gas.initial(replace(g,reservoir_volume=p.tank_volume),p.initial_gauge)[:2]
    low=gas.initial(g,0.)
    return np.r_[high,low[:2],0.,np.tile(low[2:],p.count),0.]


def chambers(p,y):
    y=np.asarray(y)
    if y.shape!=(6+8*p.count,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite supply state required')
    return [np.r_[y[2:4],y[5+8*i:13+8*i]] for i in range(p.count)]


def evaluate(p,y,controls,regulator_fault='healthy'):
    if len(controls)!=p.count or not all(isinstance(c,gas.Control) for c in controls) or regulator_fault not in ('healthy','open','closed'):raise ValueError('Explicit independent valve/fault states required')
    states=chambers(p,y);g=p.caliper
    if min(y[:4])<=0:raise ValueError('Positive reservoir/manifold stores required')
    pr=(g.gamma-1)*y[1]/p.tank_volume;tr=y[1]/(y[0]*g.cv);pm=(g.gamma-1)*y[3]/g.reservoir_volume;tm=y[3]/(y[2]*g.cv)
    demand=(g.ambient_pressure+p.setpoint_gauge-pm)/p.regulator_band
    target=float(np.clip(demand,0.,1.)) if regulator_fault=='healthy' else float(regulator_fault=='open')
    # Effective area has finite geometric end stops. State is never reset.
    opening=float(np.clip(y[4],0.,1.));flow=gas.mass_flow(g,pr,tr,pm,p.regulator_area*opening);enthalpy=flow*g.cp*tr
    qt=p.tank_conductance*(g.ambient_temperature-tr);qm=p.manifold_conductance*(g.ambient_temperature-tm)
    rows=[gas.evaluate(g,s,c) for s,c in zip(states,controls)];shared=sum((r[0][:2] for r in rows),start=np.zeros(2))
    rates=np.r_[[-flow,-enthalpy+qt],[flow,enthalpy+qm]+shared,(target-y[4])/p.regulator_time,*[r[0][2:] for r in rows],-qt-qm]
    return rates,dict(tank_pressure_Pa=pr,manifold_pressure_Pa=pm,regulator_flow_kg_s=flow,regulator_opening=opening,calipers=[r[1] for r in rows])


def accounted(p,y):
    states=chambers(p,y)
    # Each old caliper accounting includes the SAME manifold internal energy.
    return float(y[1]+sum(gas.accounted(p.caliper,s) for s in states)-(p.count-1)*y[3]+y[-1])


def mass_accounted(p,y):
    return float(y[0]+y[2]+sum(s[2]+s[6] for s in chambers(p,y)))
