"""Independent saved-state startup checks; no simulated motion is generated."""
import numpy as np


def inspect(case):
    cells=case['cells'];model=case['model'];rows=case['samples']
    if type(cells) is not int or cells<2 or model['base']['drive']['mechanical']['cells']!=cells or not rows:raise ValueError('Matching mesh and nonempty trajectory')
    drive=36+6*cells;p=3+3*len(model['base']['person']['segments']);size=drive+2*p+2
    initial=np.asarray(case['initial'],dtype=float);previous=0.;maximum=0.
    if initial.shape!=(size,) or not np.all(np.isfinite(initial)):raise ValueError('Complete finite receiver/person initial state')
    for row in rows:
        if type(row['time']) not in (float,int) or not np.isfinite(row['time']) or not previous<row['time']<=.1+1e-12:raise ValueError('Strict startup clock')
        y=np.asarray(row['physical'],dtype=float)
        if y.shape!=(size,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite receiver/person saved state')
        if not np.array_equal(y[drive:drive+p],row['person_q']) or not np.array_equal(y[drive+p:drive+2*p],row['person_v']) or y[-1]!=row['receiver_heat']:
            raise ValueError('Observation metadata must match actual physical state')
        previous=row['time'];maximum=max(maximum,float(np.linalg.norm(y[drive+p:drive+p+3])))
    if abs(previous-.1)>1e-12:raise ValueError('Complete 100ms startup required')
    rise=float(y[drive+1]-initial[drive+1]);speed=float(y[drive+p+1])
    return dict(passed=bool(rise>1e-4 and speed>.001),person_rise_m=rise,final_upward_speed_m_s=speed,maximum_total_person_speed_m_s=maximum,
                scope='Positive physical person motion and exact saved-state metadata; not stopping or anatomical acceptance')
