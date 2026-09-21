"""Structural handover audit; a guard refusal is distinct from isolated support."""
import math
import numpy as np


def finite(x):
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('Finite scalar required')
    return x


def inspect(case,parent,steps):
    cells=case['cells'];n=36+6*cells;size=n+20
    if type(cells) is not int or cells<2 or type(steps) is not int or not 12<=steps<=100:raise ValueError('Explicit supported layout and observation window')
    if type(case['released']) is not bool:raise ValueError('Explicit disconnection result')
    origin=case['initial'];last=parent['steps'][-1];t0=finite(last['time'])
    if not np.array_equal(origin['physical'],last['physical']) or origin['time']!=t0 or origin['numerical_defect']!=last['numerical_defect'] or origin['projection_work']!=last['projection_work'] or origin['events']!=parent['events']:raise ValueError('Exact unloaded state and ledgers required')
    rows=case['samples'];expected=steps+1+(21 if case['released'] else 0)
    if len(rows)!=expected:raise ValueError('Complete guard and declared hold required')
    heat=np.r_[np.arange(n-9,n),size-2,size-1];previous=np.array(origin['physical']);projection=finite(origin['projection_work'])
    if previous.shape!=(size,) or not np.all(np.isfinite(previous)):raise ValueError('Complete finite initial state')
    for i,r in enumerate(rows):
        phase='guard' if i<=steps else ('switch' if i==steps+1 else 'isolated_hold')
        time=t0+.001*(i if i<=steps else i-1)
        if r['phase']!=phase or abs(finite(r['time'])-time)>1e-12:raise ValueError('Ordered original clock and phase required')
        y=np.asarray(r['physical'],dtype=float)
        if y.shape!=(size,) or not np.all(np.isfinite(y)) or np.any(y[heat]<previous[heat]-1e-12):raise ValueError('Finite complete states and retained heat')
        if i==0 and not np.array_equal(y,previous):raise ValueError('First observation must retain exact initial state')
        if phase=='switch' and not np.array_equal(y,previous):raise ValueError('Ideal command cannot jump physical state')
        modes=[0,0] if phase=='guard' else [2,0]
        if r['modes']!=modes or y[15]!=0 or (phase=='guard' and y[17]!=0):raise ValueError('Incorrect lock/open state')
        speeds=dict(person_speed=float(np.linalg.norm(y[n+9:n+12])),equipment_speed=float(np.linalg.norm(y[9:12])))
        if any(finite(r[k])!=v for k,v in speeds.items()):raise ValueError('Hidden physical motion')
        if finite(r['projection_work'])!=projection:raise ValueError('Unexpected projection work')
        finite(r['numerical_defect']);finite(r['energy_error'])
        if phase=='guard' and (r['translation_quiet']!=(max(speeds.values())<.001) or r['mechanical_brake_locked'] is not True):raise ValueError('Incorrect guard inputs')
        previous=y
    final=case['final']
    if final['physical']!=rows[-1]['physical'] or final['time']!=rows[-1]['time'] or final['modes']!=rows[-1]['modes'] or final['numerical_defect']!=rows[-1]['numerical_defect'] or final['projection_work']!=projection:raise ValueError('Final continuation checkpoint mismatch')
    if case['released']!=rows[steps]['decision']['allow_disconnect']:raise ValueError('Switch must agree with guard decision')
    return dict(disconnected=case['released'],endpoint_person_speed_m_s=speeds['person_speed'],endpoint_equipment_speed_m_s=speeds['equipment_speed'])
