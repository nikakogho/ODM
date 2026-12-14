"""Static, unoccupied two-contact comparison. Pitch only, using the loaded endpoints."""
from hashlib import sha256
from math import atan2,asin,sin,cos,hypot,dist,sqrt
from pathlib import Path
from types import SimpleNamespace

from scripts import posture_controls as controls

m,V,b = controls.m,controls.V,controls.b
ROOT = m.ROOT
SOURCE = 'project/posture-controls.json'


def hashes():
    files = [SOURCE,'scripts/posture_balance.py']
    return {**controls.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def references():
    data = m.read(SOURCE)
    if (data['sources']!=controls.hashes() or [r['kg'] for r in data['rows']]!=list(controls.PEOPLE)
        or any('error' in r for r in data['rows'])):
        raise ValueError('Missing reference')
    return data['rows']


def limits():
    t = b.tilt_replay
    q = t.verified(t.CHECKPOINT,t.CHECKPOINT_SHA)['runtime']['body_state_26'][3:7]
    angle = 2*atan2(q[1],q[0])
    limit = m.read(t.ASCENT)['fault_detection']['maximum_body_tilt']['value']
    if abs(q[2])+abs(q[3])>1e-9 or limit!=.2:
        raise ValueError('Changed tilt definition')
    return angle-limit,angle+limit


def frame(row):
    kg = row['kg']
    cfg = m.configuration(kg)
    if row['configuration']!=b.digest(cfg) or not row['setting']['matched']:
        raise ValueError('Unmatched control')
    law = b.nominal.span.start.scenario()
    total = row['lowerKg']+row['upperKg']
    line = row['line']
    low,high = row['tips']
    mid = V.scale(V.add(low,high),.5)
    diff = V.sub(high,low)
    return SimpleNamespace(kg=kg,law=law,upper=row['upperKg']/total,weight=total*row['gravity'],
        eye=row['eye'],mid=mid,joint=row['joint'],span=hypot(diff[1],diff[2]),
        neutral=-atan2(diff[2],diff[1]),end=line['end'],rest=line['paid'],k=line['stiffness'],
        jointLaw=row['jointLaw'],limits=limits(),original=cfg['body']['joint_to_upper_com_local_m'])


def y(v,a):
    return v[1]*cos(a)-v[2]*sin(a)


def z(v,a):
    return v[1]*sin(a)+v[2]*cos(a)


def zero(fn,lo,hi):
    left,right = fn(lo),fn(hi)
    if not left*right<=0:
        raise ValueError('Root outside bracket')
    if left==0:
        return lo
    for _ in range(55):
        mid = (lo+hi)/2
        if fn(mid)*left>0:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def upper_pitch(f,lower,c):
    k,limit,extra = f.jointLaw
    wu = f.upper*f.weight
    if wu*hypot(c[1],c[2])>=k:
        raise ValueError('Monotonicity not established')
    def pitch(u):
        a = u-lower
        return wu*z(c,u)-k*a-extra*(a-min(limit,max(-limit,a)))
    return zero(pitch,lower-1.5,lower+1.5)


def support(f,lower):
    # H is the vertical separation, D the forward separation. N/W = D/H.
    # Both contacts active and below the cap gives D = h*H/(H + W/K).
    K = f.law.wall_stiffness_n_per_m
    h = f.end[2]-f.law.wall_plane_z_m+z(V.sub(f.mid,f.eye),lower)
    dx = f.end[0]-f.eye[0]
    a = f.weight/K
    def equation(H):
        D = h*H/(H+a)
        L = hypot(dx,H,D)
        return 2*f.k*H*(1-f.rest/L)-f.weight
    H = zero(equation,0.,f.rest+f.weight/f.k)
    N = f.weight*h/(H+a)
    pl = (0.,f.end[1]-H-y(f.eye,lower),f.law.wall_plane_z_m+N/K-z(f.mid,lower))
    gap = f.span*sin(lower-f.neutral)
    loads = [N/2-K*gap/4,N/2+K*gap/4]
    return pl,loads


def state(f,c,lower):
    upper = upper_pitch(f,lower,c)
    pl,loads = support(f,lower)
    normal = sum(loads)
    height = f.span*cos(lower-f.neutral)
    com_z = f.upper*(z(f.joint,lower)+z(c,upper))
    com_y = f.upper*(y(f.joint,lower)+y(c,upper))
    cop_y = y(f.mid,lower)+height*(loads[1]-loads[0])/(2*normal)
    moment = f.weight*(com_z-z(f.eye,lower))+normal*(y(f.eye,lower)-cop_y)
    return dict(lower=lower,upper=upper,pl=pl,loads=loads,moment=moment,share=min(loads)/normal,
                offset=cop_y-com_y,soft=abs(upper-lower)>f.jointLaw[1])


def validate(row,c,result):
    # Independent force and moment reconstruction in world axes. Evaluate the
    # original unilateral wall contact and rotation laws, including the soft limit.
    f = frame(row)
    pl = result['pl']
    ql,qu = (V.quat_from_axis_angle((1.,0.,0.),result[k]) for k in ('lower','upper'))
    joint = V.add(pl,V.rotate(ql,f.joint))
    pu = V.add(joint,V.rotate(qu,c))
    com = V.add(pl,V.scale(V.sub(pu,pl),f.upper))
    nil = (0.,0.,0.)
    kin = dict(pl=pl,ql=ql,com=com,vl=nil,wl=nil)
    wall,loads,_ = b.nominal.rows.evaluate_rows(f.law,kin,row['tips'])
    scenario = V.load_stage08a_scenario(ROOT/controls.old.SCENARIO)
    torque = V._joint_rotation(scenario,ql,qu,nil,nil)[2]
    gravity = (0.,-f.weight,0.)
    upper_moment = V.add(torque,V.cross(V.sub(pu,joint),V.scale(gravity,f.upper)))
    force = V.add(gravity,wall.force_n)
    moment = wall.moment_about_com_n_m
    for sign in (1,-1):
        eye = V.add(pl,V.rotate(ql,(f.eye[0]*sign,*f.eye[1:])))
        delta = V.sub((f.end[0]*sign,*f.end[1:]),eye)
        length = V.norm(delta)
        load = V.scale(delta,f.k*max(0,length-f.rest)/length)
        force = V.add(force,load)
        moment = V.add(moment,V.cross(V.sub(eye,com),load))
    errors = dict(forceN=V.norm(force),momentNm=V.norm(moment),jointNm=V.norm(upper_moment),
                  contactN=dist(loads,result['loads']))
    if max(errors.values())>1e-7 or wall.saturated or result['share']<m.jobs.PLAN['minimumShare']:
        raise ValueError('Failed force or contact check')
    return errors


def control(row):
    f = frame(row)
    # Fixed contact pair. Bracket in a narrow neighbourhood of its archived pose.
    lower = row['pitchRad'][0]
    angle = zero(lambda v:state(f,f.original,v)['moment'],lower-.001,lower+.001)
    result = state(f,f.original,angle)
    errors = validate(row,f.original,result)
    return dict(kg=f.kg,errors=errors,pitchErrorRad=max(abs(a-b) for a,b in
                zip(row['pitchRad'],(angle,result['upper']),strict=True)),
                positionErrorM=dist(result['pl'],row['lower']),
                shareError=abs(result['share']-row['setting']['share']),result=result)
