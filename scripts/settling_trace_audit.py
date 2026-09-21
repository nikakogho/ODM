"""Fail-closed sampled settling checks recomputed from physical coordinates."""
import numpy as np


def inspect(result, person_size=9):
    cells=result['cells'];rows=result['samples'];n=36+6*cells
    if type(cells) is not int or cells<2 or type(person_size) is not int or person_size<6:
        raise ValueError('Explicit supported state layout')
    initial=np.asarray(result['initial'],dtype=float);size=n+2*person_size+2
    if initial.shape!=(size,) or not np.all(np.isfinite(initial)):raise ValueError('Complete finite parent endpoint')
    if len(rows)!=40:raise ValueError('All 40 declared samples required')
    values=[];previous=initial
    heat=np.r_[np.arange(n-9,n),n+2*person_size,n+2*person_size+1]
    for i,row in enumerate(rows):
        if type(row['time']) not in (int,float) or not np.isfinite(row['time']) or abs(row['time']-(.72+.02*i))>1e-12:raise ValueError('Unbroken declared global sample clock')
        y=np.asarray(row['physical'],dtype=float)
        if y.shape!=(size,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite trajectory')
        actual=dict(person=float(np.linalg.norm(y[n+person_size:n+person_size+3])),equipment=float(np.linalg.norm(y[9:12])),terminal=float(np.linalg.norm(y[21:24])),payout=abs(float(y[15])))
        if set(row['speeds'])!=set(actual) or any(row['speeds'][k]!=v for k,v in actual.items()):raise ValueError('Speed metadata must exactly match physical state')
        if np.any(y[heat]<previous[heat]-1e-12):raise ValueError('Physical heat cannot reset during settling')
        values.append(max(actual.values()));previous=y
    tail=values[-6:]
    return dict(sampled_tail_quiet=bool(max(tail)<.001),tail_maximum_speed_m_s=float(max(tail)),endpoint_maximum_speed_m_s=float(values[-1]),tail_samples=6,continuous_dwell_proven=False,scope='All four speeds independently recomputed; complete 20ms sample grid and nondecreasing heat. No claim about motion between samples.')
