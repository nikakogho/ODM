"""Register the contact pair against the wall load required by an unoccupied equilibrium."""
from copy import copy
from hashlib import sha256
from math import dist
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from scripts import packed_search as search

reg,ROOT = search.reg,search.ROOT
pitch,pb,V = reg.pitch,reg.comparison.pb,reg.comparison.V
span = pb.b.nominal.span
ANGLE = -.01999
SHIFTS = (-20,-15,-10,-5,0,5,10,15,20)


def hashes():
    return {**search.hashes(),'scripts/packed_balance.py':sha256((ROOT/'scripts/packed_balance.py').read_bytes()).hexdigest()}


def inputs():
    ref,profile,params,_ = pitch._inputs(tuple(sorted(pitch.hashes().items())))
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
        pitch.cargo.model.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    return ref,profile,params,reg.torque(params),pair


def limits(context,y):
    ref,p,params,torque,_ = context
    return {key:pitch.necessary(ref,p,key,params,torque,-150,y)['minDepthMm'] for key in ('hip','waist')}


def floor(context):
    return min(value+search.SLOPE*h for h in (-150,420) for value in limits(context,h).values())


def target(f,c,state):
    # Invert gravity and the two line loads without calling the wall model.
    ql,qu = [V.quat_from_axis_angle((1.,0.,0.),state[k]) for k in ('lower','upper')]
    pl = state['pl']
    pu = V.add(V.add(pl,V.rotate(ql,f.joint)),V.rotate(qu,c))
    com = V.add(pl,V.scale(V.sub(pu,pl),f.upper))
    zero = (0.,0.,0.)
    kin = dict(pl=pl,ql=ql,com=com,vl=zero,wl=zero)
    force,moment = (0.,f.weight,0.),zero
    for sign in (1,-1):
        eye = V.add(pl,V.rotate(ql,(sign*f.eye[0],*f.eye[1:])))
        delta = V.sub((sign*f.end[0],*f.end[1:]),eye)
        load = V.scale(delta,f.k*max(0.,1-f.rest/V.norm(delta)))
        force = V.sub(force,load)
        moment = V.sub(moment,V.cross(V.sub(eye,com),load))
    lower = V.add(moment,V.cross(V.sub(com,pl),force))
    return kin,SimpleNamespace(normal_n=-force[2],force_n=force,moment_about_com_n_m=moment,
                               torque_about_lower_n_m=lower)


def gap(f,result,shift,items):
    from math import cos,sin
    u = result['upper']
    joint = result['pl'][2]+pb.z(f.joint,result['lower'])
    depths = []
    for box in items:
        local = np.add(shift,box['centre'])/1000
        reach = (abs(sin(u))*box['mm'][1]+abs(cos(u))*box['mm'][2])/2000
        depths.append(joint+pb.z(local,u)+reach)
    return (f.law.wall_plane_z_m-max(depths))*1000


def trial(context,pos,origin,dz,items):
    ref,profile,params,_,pair = context
    base,mid,radius,_,_,neutral,lo,hi = params
    if abs(dz)>radius or abs(ANGLE)>.02:
        raise ValueError('Outside contact window')
    shift = V.sub(profile[origin],profile['waist'])
    relative = np.add(shift,(0,pos['heightMm'],pos['forwardMm']))
    c = tuple((27*np.asarray(base.original)+24*relative/1000)/51)
    f = copy(base)
    f.neutral = neutral-ANGLE
    if not lo<f.neutral<=hi:
        raise ValueError('Unexpected angle')
    def state(x):
        # The local displacement changes with pitch. Recompute it inside
        # the root solve to keep the world vertical component exactly zero.
        q = V.quat_from_axis_angle((1.,0.,0.),x)
        f.mid = V.add(mid,V.rotate(V.quat_conjugate(q),(0.,0.,dz)))
        return pb.state(f,c,x)
    left = pb.zero(lambda x:state(x)['share']-.100001,lo,f.neutral)
    if state(left)['moment']*state(f.neutral)['moment']>0:
        return None
    lower = pb.zero(lambda x:state(x)['moment'],left,f.neutral)
    result = state(lower)
    kin,required = target(f,c,result)
    settings = {}
    tips,audit = pb.b.rebalance(f.law,kin,required,None,pair=pair,setting=settings)
    expected = span.posed(kin,pair,ANGLE,dz)
    tip_error = max(dist(a,b) for a,b in zip(tips,expected,strict=True))
    actual = V.rotate(kin['ql'],V.sub(V.scale(V.add(*tips),.5),mid))
    if (tip_error>1e-8 or abs(actual[1])>1e-10 or abs(actual[2])>radius+1e-10 or
            abs(settings['angle_rad'])>.02 or abs(settings['share']-result['share'])>1e-7):
        raise ValueError('Registration mismatch')
    with patch.object(pitch.cargo.model,'configuration',pitch.cargo.configuration):
        errors = pb.validate(dict(ref,tips=tips),c,result)
    return dict(wallGapMm=gap(f,result,shift,items),soft=result['soft'],share=settings['share'],angleRad=settings['angle_rad'],depthMm=actual[2]*1000,
                verticalMm=actual[1]*1000,tipErrorM=tip_error,lowerPitch=lower,upperPitch=result['upper'],
                residuals=errors,wrenchError=settings['max_wrench_error_si'])


def evaluate(context,items,j,location):
    pos = reg.comparison.centre(items,j,location)
    floors = limits(context,pos['heightMm'])
    attempts = {}
    for origin,required in floors.items():
        if pos['forwardMm']<required:
            continue
        attempts[origin] = [trial(context,pos,origin,mm/1000,items) for mm in SHIFTS]
    return dict(**pos,floors=floors,attempts=attempts)
