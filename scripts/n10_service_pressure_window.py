"""Sampled release persistence over actual commanded motion and settling.

The starting release guard alone does not establish catalogue pressure
throughout motion. This is a 10 ms observation screen, not a continuum bound.
"""
import math
import numpy as np
from scripts.n10_absolute_schedule import Schedule


def assess(result):
    if not result.get('checks',{}).get('release',False):
        return dict(passed=False,exercised=False,reason='No authorized motion window completed',checks={'complete_window':False})
    profile=Schedule(**result['profile']);p=result['model']['caliper_bank']
    active=p['active_calipers'];count=p['supply']['count'];g=p['supply']['caliper']
    if not active or len(set(active))!=len(active) or any(type(i) is not int or not 0<=i<count for i in active):raise ValueError('Explicit unique active calipers required')
    start,end=profile.motion_start,profile.motor_stop
    rows=[r for r in result['samples'] if start-1e-12<=r['time_s']<=end+1e-12]
    expected=start+.01*np.arange(round((end-start)/.01)+1)
    times=np.array([r['time_s'] for r in rows])
    complete=times.shape==expected.shape and np.all(np.isfinite(times)) and bool(np.all(abs(times-expected)<=1e-12))
    if not complete:return dict(passed=False,exercised=True,checks={'complete_window':False},observed_samples=len(rows),required_samples=len(expected))
    pressures=[];clearances=[];capacities=[];open_modes=[];all_pressures=[]
    for row in rows:
        chambers=row['bank']['calipers']
        if len(chambers)!=count or len(row['capacity_Nm'])!=2 or len(row['modes'])!=2:raise ValueError('Complete bank/port observations required')
        pressures.extend(chambers[i]['chamber_pressure_Pa']-g['ambient_pressure'] for i in active)
        clearances.extend(chambers[i]['piston_position_m'] for i in active)
        all_pressures.extend([row['bank']['manifold_pressure_Pa']-g['ambient_pressure'],*[c['chamber_pressure_Pa']-g['ambient_pressure'] for c in chambers]])
        capacities.append(row['capacity_Nm'][1]);open_modes.append(row['modes'][1]==2)
    if not all(math.isfinite(v) for v in pressures+clearances+capacities+all_pressures):raise ValueError('Finite release-window observations required')
    checks=dict(complete_window=True,release_pressure=min(pressures)>=p['minimum_release_gauge_pressure_Pa'],
        pad_clearance=min(clearances)>=1e-5,zero_capacity=all(v==0. for v in capacities),open_mode=all(open_modes),
        maximum_pressure=max(all_pressures)<p['maximum_gauge_pressure_Pa'])
    return dict(passed=all(checks.values()),exercised=True,checks=checks,observed_samples=len(rows),
        minimum_active_gauge_Pa=min(pressures),minimum_active_clearance_m=min(clearances),maximum_bank_gauge_Pa=max(all_pressures),
        scope=__doc__)
