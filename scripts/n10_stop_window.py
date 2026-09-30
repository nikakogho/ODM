"""Finite actual observation window, not a single quiet turning point."""
import math
import numpy as np


def ready(rows,target,window_s=.2):
    if not rows or not math.isfinite(target) or not math.isfinite(window_s) or window_s<=0:raise ValueError('Finite nonempty settling window required')
    latest=rows[-1]['time_s'];selected=[r for r in rows if r['time_s']>=latest-window_s-1e-12]
    if len(selected)<2 or latest-selected[0]['time_s']<window_s-1e-10:return False
    times=np.array([r['time_s'] for r in selected])
    if not np.all(np.isfinite(times)) or np.any(np.diff(times)<=0) or np.max(np.diff(times))>.01000000001:return False
    return all(math.isfinite(r[k]) and abs(r[k]-offset)<limit for r in selected
               for k,offset,limit in (('paid_length_m',target,.005),('paid_speed_m_s',0.,.01),('payload_speed_m_s',0.,.01)))
