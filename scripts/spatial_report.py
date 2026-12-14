"""Compare the four-second start checks and diagnose the frozen lower pose."""
import argparse
from hashlib import sha256
import json
from math import atan2, cos, degrees, hypot, sin
from pathlib import Path

from scripts import spatial_wall as wall, spatial_sweep as sweep

start = wall.start
model,V = start.model,start.V
ROOT = model.ROOT
SCENARIO = 'simulation/scenarios/stage_08a_multibody_3d.json'


def hashes():
    paths = [SCENARIO,'project/spatial-sweep.json','scripts/spatial_report.py',
             'simulation/scenarios/integration_i2_supported_transition_3d.json',
             'simulation/configs/contact-fixture-v1.json','scripts/contact_span.py']
    return {**wall.hashes(),**sweep.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def collect(folder,runner,profile,pair):
    expected = dict(plan=runner.PLAN,sources=runner.hashes(),profile=profile,pair=model.b.digest(pair))
    if json.loads((folder/'inputs.json').read_bytes())!=expected:
        raise ValueError('Changed inputs')
    for key in runner.grid():
        path = folder/runner.name(key)
        r = json.loads(path.read_bytes())
        if (r['kg'],r['origin'],r['dt'])!=key[:3] or r['error']:
            raise ValueError('Check '+path.name)
        r['mode'] = key[3] if len(key)>3 else 'original'
        if r['mode']!='original' and (r['wall']['mode']!=r['mode'] or r['wall']['calls']<=0):
            raise ValueError('Unverified wall reference')
        if r['ready']!=all(r['gates'].values()) or (r['ready'] and not r['setting']['matched']):
            raise ValueError('Check starting state')
        if r['origin']=='control':
            old, = [p for p in model.read('project/segment-results.json')['rows'] if p['kg']==r['kg']
                    and p['sign']==0 and p['dt_s']==.0005 and p['assignment']=='boxes']
            if not r['controlMatch'] or r['settingHash']!=old['setting_hash'] or r['initialization']!=old['initialization_hash']:
                raise ValueError('Control drift')
        else:
            if min(r['calls'])<1 or (r['mode']!='inertiaOnly' and r['spatial']['initialPointErrorM']>1e-11):
                raise ValueError('Solver frame drift')
            # Keep only body quantities. For inertiaOnly the depth pair describes the
            # discarded shift, not that diagnostic run's actual initial depth.
            r['spatial'] = {k:v for k,v in r['spatial'].items() if k in (
                'upperTensor','input_sha256','initialPointErrorM','initialComMovementM','upper_mass_kg','lower_mass_kg')}
            if r['mode']=='inertiaOnly':
                del r['wall']['initialDepthMm']
        r['sourceHash'] = sha256(path.read_bytes()).hexdigest()
        yield r


def pitch(s,lower,weight,centre):
    # At rest all external lines and wall loads act on the lower segment.
    _,y,z = centre
    if weight*hypot(y,z)>=s.joint_stiffness_local_n_m_per_rad[0]:
        raise ValueError('Need a multiple-root search')
    q = V.quat_from_axis_angle((1.,0.,0.),lower)
    def residual(angle):
        upper = V.quat_from_axis_angle((1.,0.,0.),angle)
        zero = (0.,0.,0.)
        joint = V._joint_rotation(s,q,upper,zero,zero)[2][0]
        return joint+weight*(y*sin(angle)+z*cos(angle))
    lo,hi = lower-1.5,lower+1.5
    if residual(lo)<=0 or residual(hi)>=0:
        raise ValueError('Root outside comparison')
    for _ in range(55):
        mid = (lo+hi)/2
        if residual(mid)>0:
            lo = mid
        else:
            hi = mid
    if abs(residual(mid))>1e-8:
        raise ValueError('Static residual')
    return mid,residual


def fixed_lower(kg,control,pair,profile):
    cfg = model.configuration(kg)
    k = control['pose']
    if max(abs(x) for key in ('ql','qu') for x in k[key][2:])>1e-8:
        raise ValueError('Nonplanar control')
    l,u = (2*atan2(k[key][1],k[key][0]) for key in ('ql','qu'))
    span = model.b.nominal.span
    s = V.load_stage08a_scenario(ROOT/SCENARIO)
    if s.gravity_m_per_s2!=model.b.study.GRAVITY:
        raise ValueError('Gravity changed')
    law = span.start.scenario()
    move = control['setting']
    tips = span.posed(k,pair,move['angle_rad'],move['translation_m'])
    points = model.b.nominal.world_points(k,tips)
    heights = [p[1] for p in points]
    loads = [(p[2]-law.wall_plane_z_m)*law.wall_stiffness_n_per_m/2 for p in points]
    normal = sum(loads)
    share_error = abs(min(loads)/normal-move['share'])
    if min(loads)<=0 or share_error>.0001 or heights[1]<=heights[0]:
        raise ValueError('Rest approximation changed')
    mass = kg*(1-cfg['person']['lower_fraction'])+cfg['equipment']['mass_kg']*(1-cfg['equipment']['lower_fraction'])
    weight = mass*s.gravity_m_per_s2
    old_c = cfg['body']['joint_to_upper_com_local_m']
    old_z = V.rotate(k['qu'],old_c)[2]
    out = []
    for origin in start.PLAN['origins']:
        c,_ = model.uniform(cfg,profile,origin)
        angle,residual = pitch(s,l,weight,c)
        # Difference in gravity moment about a fixed point. Keep all other
        # external forces fixed and allow the two wall normals to redistribute.
        moment = weight*(c[1]*sin(angle)+c[2]*cos(angle)-old_z)
        shift = moment/normal
        share = loads[1]/normal+shift/(heights[1]-heights[0])
        if origin=='control' and (abs(residual(u))>.01 or abs(degrees(angle-u))>.01):
            raise ValueError('Control pitch drift')
        out.append(dict(origin=origin,oldPoseResidualNm=round(float(residual(u)),6),
                        equilibriumDeg=round(degrees(angle),6),changeDeg=round(degrees(angle-u),6),
                        beyondSoftLimit=bool(abs(angle-l)>s.joint_limit_local_rad[0]),
                        changeInWallHeightMm=round(float(shift*1000),6),
                        requiredTopShare=round(float(share),8),bothCompressive=bool(0<=share<=1)))
    return dict(kg=kg,controlUpperDeg=degrees(u),controlLowerDeg=degrees(l),shareError=share_error,
                referenceLoadsN=loads,referenceHeightsM=heights,comparisons=out)


def report(first,second):
    before = hashes()
    geometry = model.read('project/spatial-sweep.json')
    if geometry['sources']!=sweep.hashes():
        raise ValueError('Stale sweep')
    _,pair,_,_,_ = model.jobs.primary.sources()
    profile, = [p for p in model.profiles() if p['id']==start.PLAN['profile']]
    rows = [*collect(first,start,profile,pair),*collect(second,wall,profile,pair)]
    static = [fixed_lower(c['kg'],c,pair,profile) for c in rows if c['origin']=='control']
    if len(rows)!=31 or len(static)!=3 or before!=hashes():
        raise ValueError('Incomplete report')
    return dict(sources=before,profile=profile,plans=[start.PLAN,wall.PLAN],
                pairHash=model.b.digest(pair),rows=rows,static=static)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('first','second','output'):
        parser.add_argument('--'+k,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    data = report(args.first,args.second)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,allow_nan=False,indent=2),file=stream)
