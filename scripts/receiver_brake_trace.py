"""Independent structural checks for finite receiver brake application traces."""
import numpy as np


def inspect(case,parent,cells):
    if type(cells) is not int or cells<2:raise ValueError('Explicit positive mesh layout')
    if type(case['projection_work']) not in (float,int) or not np.isfinite(case['projection_work']):raise ValueError('Finite event work required')
    n=36+6*cells;size=n+20;initial=np.asarray(case['initial'],dtype=float)
    if initial.shape!=(size,) or not np.array_equal(initial,parent):raise ValueError('Exact original moving state required')
    if len(case['samples'])!=10:raise ValueError('Complete 50ms brake application required')
    heat=np.r_[np.arange(n-9,n),size-2,size-1];previous=initial
    for index,row in enumerate(case['samples']):
        if type(row['time']) not in (int,float) or not np.isfinite(row['time']) or abs(row['time']-(1.505+.005*index))>1e-12:raise ValueError('Original global brake clock required')
        y=np.asarray(row['physical'],dtype=float)
        if y.shape!=(size,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite physical states')
        if np.any(y[heat]<previous[heat]-1e-12):raise ValueError('Heat must not reset')
        actual=dict(person_speed=float(np.linalg.norm(y[n+9:n+12])),equipment_speed=float(np.linalg.norm(y[9:12])),payout_speed=abs(float(y[15])))
        if any(row[k]!=v for k,v in actual.items()):raise ValueError('Physical speeds must match metadata')
        previous=y
    if any(type(e['projection_work']) not in (int,float) or not np.isfinite(e['projection_work']) for e in case['events']) or abs(sum(e['projection_work'] for e in case['events'])-case['projection_work'])>1e-14:raise ValueError('Retained event projection work required')
    return dict(reel_locked=bool(y[15]==0. and y[17]==0. and tuple(case['samples'][-1]['modes'])==(0,0)),person_speed_m_s=actual['person_speed'],equipment_speed_m_s=actual['equipment_speed'],whole_body_quiet=bool(max(actual.values())<.001),scope='Reel locking is distinct from whole-body quietness; no unloading or power-off hold is inferred.')
