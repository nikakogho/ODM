"""Replay inactive integral-memory ticks from accepted physical observations.

No controller rate change: each tick is retained. Catch-up is allowed only
before first motion authorization, when integral output is unchanged and
the actual command function is independent of memory time/error fields.
"""
import math


def ticks(parameters,memory,index,profile,now,position,observations,*,length,travel,motion):
    if type(index) is not int or index<0 or type(motion) is not bool or not all(math.isfinite(v) for v in (now,position,length,travel)):
        raise ValueError('Finite sampled-controller inputs required')
    rows=[]
    while profile.start_s+index*parameters.sample_s<=now+1e-12:
        tick=profile.start_s+index*parameters.sample_s
        if abs(now-tick)<=1e-10:actual=position
        else:
            if motion or now>profile.motion_start+1e-12:raise RuntimeError('Active controller clock skipped')
            matches=[r for r in observations if abs(r['time_s']-tick)<=1e-12]
            if len(matches)!=1:raise RuntimeError('One accepted observation per inactive controller tick required')
            actual=matches[0]['paid_length_m']
        target=profile.target(float(tick),length,travel if motion else 0.)[0]
        memory=memory.update(parameters,float(tick),actual-target,active=motion and now<profile.motor_stop-1e-12)
        rows.append(memory);index+=1
    return memory,index,rows
