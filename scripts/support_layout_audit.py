"""Adapt a complete fresh 1.5s support trial to the independent settling audit."""
import numpy as np
from scripts import settling_trace_audit as settling


def inspect(case):
    rows=case['samples'];n=36+6*case['cells'];size=n+20
    if len(rows)!=75:raise ValueError('Complete fresh 20ms sampling grid')
    initial=np.asarray(case['initial'],dtype=float)
    if initial.shape!=(size,) or not np.all(np.isfinite(initial)):raise ValueError('Complete finite initial state')
    previous=initial;heat=np.r_[np.arange(n-9,n),size-2,size-1]
    for i,row in enumerate(rows):
        if type(row['time']) not in (float,int) or not np.isfinite(row['time']) or abs(row['time']-(i+1)*.02)>1e-12:raise ValueError('Unbroken full trial clock')
        y=np.asarray(row['physical'],dtype=float)
        if y.shape!=(size,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite physical trace')
        if np.any(y[heat]<previous[heat]-1e-12):raise ValueError('Heat history reset')
        actual=dict(person=float(np.linalg.norm(y[n+9:n+12])),equipment=float(np.linalg.norm(y[9:12])),terminal=float(np.linalg.norm(y[21:24])),payout=abs(float(y[15])))
        if row['speeds']!=actual:raise ValueError('Exact physical speed metadata')
        previous=y
    tail=dict(case,initial=rows[34]['physical'],samples=rows[35:])
    result=settling.inspect(tail);result['positive_rise']=bool(y[n+1]-initial[n+1]>1e-4)
    result['passed']=result['positive_rise'] and result['sampled_tail_quiet'] and case['probe_passed'] is True
    return result
