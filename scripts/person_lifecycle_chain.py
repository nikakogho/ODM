"""Verify exact physical-state continuity across the saved lifecycle segments."""
import numpy as np


def audit(stop,ramp,unload,disconnect):
    cases=(stop,ramp,unload,disconnect)
    if any((c['cells'],c['tolerance'])!=(stop['cells'],stop['tolerance']) for c in cases):raise ValueError('Same mesh/tolerance lifecycle required')
    boundaries=((stop['samples'][-1],ramp['initial']),(ramp['final'],unload['initial']),(unload['final'],disconnect['samples'][0]['physical']))
    if not all(np.array_equal(a,b) for a,b in boundaries):raise ValueError('Physical state was changed at a campaign boundary')
    clock=(stop['rows'][-1]['time'],ramp['time'],unload['time'],disconnect['samples'][0]['time'],disconnect['time'])
    if not np.allclose(clock,(.7,.75,.9,.9,.932),atol=1e-12,rtol=0):raise ValueError('Declared continuous lifecycle clocks')
    if disconnect['released'] is not True or tuple(disconnect['modes'])!=(2,0):raise ValueError('Completed isolated clutch-free brake-held branch required')
    if ramp['events']!=unload['events'] or disconnect['events'][:len(unload['events'])]!=unload['events']:raise ValueError('Earlier events must remain unchanged')
    command=[e for e in disconnect['events'] if e['kind']=='command']
    if len(command)!=1 or tuple(command[0]['before'])!=(0,0) or tuple(command[0]['after'])!=(2,0) or abs(command[0]['time']-.912)>1e-12:raise ValueError('One declared non-resetting isolation boundary')
    trace=[*stop['samples'],*[s['physical'] for s in ramp['steps']],*[s['physical'] for s in unload['steps']],*[s['physical'] for s in disconnect['samples']]]
    y=np.array(trace,dtype=float);drive=36+6*stop['cells']
    if y.ndim!=2 or not np.all(np.isfinite(y)) or y.shape[1]!=drive+19:raise ValueError('Complete finite two-segment person state grid')
    heat=y[:,np.r_[np.arange(drive-9,drive),y.shape[1]-1]]
    if np.min(heat)<0 or np.min(np.diff(heat,axis=0))< -1e-10:raise ValueError('Physical heat may not be reset or decrease')
    return dict(passed=True,saved_states=len(trace),duration_s=clock[-1],exact_boundaries=len(boundaries),minimum_heat_increment=float(np.min(np.diff(heat,axis=0))),
                person_rise_m=float(y[-1,drive+1]-y[0,drive+1]),final_person_speed_m_s=float(np.linalg.norm(y[-1,drive+9:drive+12])),scope='Exact recorded physical continuity, heat and clock audit; ideal anchor and assumed geometry, not calibrated physical acceptance')
