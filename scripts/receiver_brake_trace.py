"""Independent structural checks for finite receiver brake application traces."""
import numpy as np
from scripts.brake_capacity_profile import Profile,schedule_steps


def application_timing(manifest):
    """Read supported application provenance; do not silently accept new ratings."""
    if not isinstance(manifest,dict):raise ValueError('Explicit brake application manifest')
    if 'profile' not in manifest and (manifest.get('duration_s')!=.05 or manifest.get('brake_rise_s')!=.05):
        raise ValueError('Legacy application supports only its original 50ms profile')
    try:profile=Profile(**manifest.get('profile',{}))
    except TypeError as exc:raise ValueError('Explicit supported brake profile fields') from exc
    if profile.clutch_Nm!=150. or profile.brake_Nm!=150. or manifest.get('capacity_Nm')!=150. or manifest.get('brake_rise_s')!=profile.rise_s:
        raise ValueError('This continuation supports the declared 150 Nm ports only')
    timing=dict(start=manifest.get('start_s',1.5),step=manifest.get('step_s',.005),duration=manifest.get('duration_s'),profile=profile)
    if type(timing['start']) not in (int,float) or not np.isfinite(timing['start']) or timing['start']<0:raise ValueError('Finite declared application origin')
    schedule_steps(profile,timing['duration'],timing['step'])
    return timing


def inspect(case,parent,cells,*,start=1.5,step=.005,duration=.05,profile=None):
    profile=Profile() if profile is None else profile
    steps,delay_steps=schedule_steps(profile,duration,step)
    if type(start) not in (int,float) or not np.isfinite(start) or start<0:raise ValueError('Finite original start clock')
    if type(cells) is not int or cells<2:raise ValueError('Explicit positive mesh layout')
    if type(case['projection_work']) not in (float,int) or not np.isfinite(case['projection_work']):raise ValueError('Finite event work required')
    n=36+6*cells;size=n+20;initial=np.asarray(case['initial'],dtype=float)
    if initial.shape!=(size,) or not np.array_equal(initial,parent):raise ValueError('Exact original moving state required')
    if len(case['samples'])!=steps:raise ValueError('Complete declared brake application required')
    heat=np.r_[np.arange(n-9,n),size-2,size-1];previous=initial
    for index,row in enumerate(case['samples']):
        if type(row['time']) not in (int,float) or not np.isfinite(row['time']) or abs(row['time']-(start+step*(index+1)))>1e-12:raise ValueError('Original global brake clock required')
        y=np.asarray(row['physical'],dtype=float)
        if y.shape!=(size,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite physical states')
        if np.any(y[heat]<previous[heat]-1e-12):raise ValueError('Heat must not reset')
        if index<delay_steps and (tuple(row['modes'])!=(0,2) or y[n-1]!=initial[n-1]):raise ValueError('Free delay must not invent brake friction or locking')
        actual=dict(person_speed=float(np.linalg.norm(y[n+9:n+12])),equipment_speed=float(np.linalg.norm(y[9:12])),payout_speed=abs(float(y[15])))
        if any(row[k]!=v for k,v in actual.items()):raise ValueError('Physical speeds must match metadata')
        previous=y
    if any(type(e['projection_work']) not in (int,float) or not np.isfinite(e['projection_work']) for e in case['events']) or abs(sum(e['projection_work'] for e in case['events'])-case['projection_work'])>1e-14:raise ValueError('Retained event projection work required')
    if delay_steps:
        commands=[e for e in case['events'] if e.get('kind')=='command']
        if len(commands)!=1:raise ValueError('Exactly one retained brake-activation command required')
        e=commands[0]
        if type(e.get('time')) not in (int,float) or not np.isfinite(e['time']) or abs(e['time']-(start+profile.delay_s))>1e-12 or tuple(e.get('before',()))!=(0,2) or tuple(e.get('after',())) not in ((0,1),(0,-1)) or tuple(e.get('capacities',()))!=(profile.clutch_Nm,0.) or e['projection_work']!=0.:
            raise ValueError('Explicit zero-work activation at the declared delay boundary')
    return dict(reel_locked=bool(y[15]==0. and y[17]==0. and tuple(case['samples'][-1]['modes'])==(0,0)),person_speed_m_s=actual['person_speed'],equipment_speed_m_s=actual['equipment_speed'],whole_body_quiet=bool(max(actual.values())<.001),scope='Reel locking is distinct from whole-body quietness; no unloading or power-off hold is inferred.')
