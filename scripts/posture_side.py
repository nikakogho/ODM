"""Test equal, lower-following side volumes for static balance and occupied space."""
import argparse
from collections import Counter
from copy import copy
from hashlib import sha256
import json
from math import cos,dist
from pathlib import Path
import subprocess

from scripts import posture_balance as pb

m,V,b = pb.m,pb.V,pb.b
ROOT = m.ROOT
KEYS = ('smallest','turned')


def hashes():
    paths = ['scripts/posture_side.js','scripts/posture_side.py','desk/side-boxes.js',
             'project/rig-poses.json','scripts/belt_front.js','desk/rig-bands.js',
             'desk/rig-panels.js','desk/belt-curve.js','desk/belt-front.js','desk/chest-rim.js',
             'project/belt-joint.json']
    return {**pb.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def geometry():
    rows = json.loads(subprocess.check_output(['node',str(ROOT/'scripts/posture_side.js')]))
    poses = ['stand']+[q['id'] for q in m.read('project/rig-poses.json')['poses']]
    if len(rows)!=13 or len(poses)!=17:
        raise ValueError('Changed comparison')
    for p,v in zip(rows,m.profiles(),strict=True):
        if p['id']!=v['id'] or [r['pose'] for r in p['rows']]!=poses:
            raise ValueError('Mismatched shapes')
        for origin in ('hip','waist'):
            if abs(p[origin][1]-v[origin][1])>1e-9 or abs(p[origin][0])>1e-9:
                raise ValueError('Unexpected volume centre')
    return rows


def forces(f,h,cargo,lower):
    # Keep the original lower frame as a geometric marker. The added mass
    # moves with it and is counted at its own centre relative to the joint.
    pl,loads = pb.support(f,lower)
    upper = pb.upper_pitch(h,lower,f.original)
    def com(axis):
        return (f.upper*axis(f.joint,lower)+h.upper*axis(f.original,upper)
                +(f.upper-h.upper)*axis(cargo,lower))
    normal = sum(loads)
    cop = pb.y(f.mid,lower)+f.span*cos(lower-f.neutral)*(loads[1]-loads[0])/(2*normal)
    moment = f.weight*(com(pb.z)-pb.z(f.eye,lower))+normal*(pb.y(f.eye,lower)-cop)
    return dict(pl=pl,upper=upper,lower=lower,loads=loads,moment=moment,
                share=min(loads)/normal,offset=cop-com(pb.y),
                soft=abs(upper-lower)>f.jointLaw[1])


def independent(row,f,h,cargo,result,scenario):
    # Rebuild the wall loads and all world moments about the joint.
    pl = result['pl']
    ql,qu = (V.quat_from_axis_angle((1.,0.,0.),result[k]) for k in ('lower','upper'))
    joint = V.add(pl,V.rotate(ql,f.joint))
    pu = V.add(joint,V.rotate(qu,f.original))
    pack = V.add(joint,V.rotate(ql,cargo))
    centres = [(pl,1-f.upper),(pu,h.upper),(pack,f.upper-h.upper)]
    com = tuple(sum(x[i]*w for x,w in centres) for i in range(3))
    zero = (0.,0.,0.)
    state = dict(pl=pl,ql=ql,com=com,vl=zero,wl=zero)
    wall,loads,_ = b.nominal.rows.evaluate_rows(f.law,state,row['tips'])
    force = wall.force_n
    moment = V.cross(V.sub(wall.cop_world_m,joint),force)
    for point,weight in centres:
        gravity = (0.,-weight*f.weight,0.)
        moment = V.add(moment,V.cross(V.sub(point,joint),gravity))
        force = V.add(force,gravity)
    for sign in (1,-1):
        eye = V.add(pl,V.rotate(ql,(f.eye[0]*sign,*f.eye[1:])))
        delta = V.sub((f.end[0]*sign,*f.end[1:]),eye)
        stretch = V.norm(delta)-f.rest
        load = V.scale(V.unit(delta),f.k*max(0,stretch))
        moment = V.add(moment,V.cross(V.sub(eye,joint),load))
        force = V.add(force,load)
    spring = V._joint_rotation(scenario,ql,qu,zero,zero)[2]
    upper = V.add(spring,V.cross(V.sub(pu,joint),(0.,-h.upper*f.weight,0.)))
    return dict(forceN=V.norm(force),momentNm=V.norm(moment),jointNm=V.norm(upper),
                loadsN=dist(loads,result['loads']),utilization=wall.utilization)


def solve(row,cargo,scenario):
    f = pb.frame(row)
    h = copy(f)
    h.upper = f.kg*.45*row['gravity']/f.weight
    group = (f.upper-h.upper)*f.weight/row['gravity']
    if abs(group-m.read('project/segment-inventory.json')['scenarios']['boxes']['upperKg'])>1e-7:
        raise ValueError('Lost cargo mass')
    lower = pb.zero(lambda a:forces(f,h,cargo,a)['moment'],*f.limits)
    result = forces(f,h,cargo,lower)
    audit = independent(row,f,h,cargo,result,scenario)
    ok = bool(not result['soft'] and result['share']>=m.jobs.PLAN['minimumShare']
              and audit['utilization']<1 and max(v for k,v in audit.items() if k!='utilization')<1e-7)
    return dict(kg=f.kg,balanced=ok,**result,audit=audit)


def counts(drawings,key):
    rows = [q[key] for p in drawings for q in p['rows']]
    parts = Counter(name for r in rows for name in set(r['body']+r['harness']))
    return dict(drawings=len(rows),crossed=sum(bool(r['body'] or r['harness']) for r in rows),
                arms=sum(any('arm' in name for name in r['body']) for r in rows),
                profilesWithOverlap=sum(any(q[key]['body'] or q[key]['harness'] for q in p['rows']) for p in drawings),
                standing=sum(bool(p['rows'][0][key]['body'] or p['rows'][0][key]['harness']) for p in drawings),
                byPart=dict(sorted(parts.items())))


def report():
    before = hashes()
    drawings = geometry()
    scenario = V.load_stage08a_scenario(ROOT/pb.controls.old.SCENARIO)
    cases = []
    for row in pb.references():
        for p in drawings:
            for origin in ('hip','waist'):
                result = solve(row,V.scale(p[origin],.001),scenario)
                cases.append(dict(profile=p['id'],origin=origin,**result))
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,counts={key:counts(drawings,key) for key in KEYS},
                cases=cases,drawings=drawings)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
