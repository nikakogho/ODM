"""Saved-sample body hold audit; never certifies motion between samples."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def assess(frames,linear_limit=.05,angular_limit=.05,dwell=.1,max_gap=.006):
    for value in (linear_limit,angular_limit,dwell,max_gap):
        if type(value) not in (int,float) or not np.isfinite(value) or value<=0:raise ValueError('Positive finite declared limits')
    if not isinstance(frames,list) or len(frames)<2:raise ValueError('At least two saved frames')
    previous=None;quiet_start=None;qualified=None;worst_linear=0.;worst_angular=0.;count=None
    for frame in frames:
        time=frame['time'];motion=frame['body_motion'];linear=np.asarray(motion['body_linear_speeds_m_s']);angular=np.asarray(motion['body_angular_speeds_rad_s'])
        if type(time) not in (int,float) or not np.isfinite(time) or time<0:raise ValueError('Finite nonnegative time')
        if linear.ndim!=1 or not len(linear) or angular.shape!=linear.shape or not np.all(np.isfinite(linear)) or not np.all(np.isfinite(angular)) or min(linear)<0 or min(angular)<0:raise ValueError('Matching finite nonnegative body speeds')
        if count is not None and len(linear)!=count:raise ValueError('Fixed body count')
        count=len(linear)
        if previous is not None and time<previous:raise ValueError('Monotone saved times')
        if previous is not None and time-previous>max_gap:quiet_start=None
        worst_linear=max(worst_linear,float(max(linear)));worst_angular=max(worst_angular,float(max(angular)))
        quiet=bool(frame['captured'] and not frame['failed'] and max(linear)<=linear_limit and max(angular)<=angular_limit)
        if not quiet:quiet_start=None
        elif quiet_start is None:quiet_start=time
        if quiet_start is not None and time-quiet_start>=dwell and qualified is None:qualified=time
        previous=time
    return dict(sampled_body_hold=qualified is not None,final_sampled_body_hold=quiet_start is not None and previous-quiet_start>=dwell,first_qualified_time=qualified,final_quiet_since=quiet_start,maximum_linear_speed=worst_linear,maximum_angular_speed=worst_angular,limits=dict(linear_m_s=linear_limit,angular_rad_s=angular_limit,dwell_s=dwell,max_saved_gap_s=max_gap),scope=__doc__+' This is a provisional body-only motion criterion, not full mechanism hold, a controller or a hardware safety limit.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frames',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    raw=a.frames.read_bytes();result=assess(json.loads(raw));result['input_sha256']=hashlib.sha256(raw).hexdigest();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
