"""Independent static and wall-plane checks on search witnesses."""
import argparse
from hashlib import sha256
import json
from math import cos,sin
from pathlib import Path
from scripts import posture_balance as pb, divided_trials as trials

ROOT = pb.ROOT
m,V = pb.m,pb.V


def hashes():
    return {**pb.hashes(),**trials.hashes(),'scripts/divided_balance.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def properties(profile,origin,row,layout):
    # Standing torso origin is at the waist centre.
    offset = V.scale(V.sub(profile[origin],profile['waist']),.001)
    group = V.add(offset,V.scale(layout['centre'],.001))
    f = pb.frame(row)
    actual = V.add(f.original,V.scale(V.sub(group,f.original),layout['kg']/row['upperKg']))
    return f,actual,offset


def evaluate(profile,origin,row,layout):
    f,c,offset = properties(profile,origin,row,layout)
    # Find a local solution near the original contact setting. Preserve
    # attempts outside the contact criteria or the monotonic branch.
    l = pb.zero(lambda a:pb.state(f,c,a)['moment'],*f.limits)
    result = pb.state(f,c,l)
    u = result['upper']
    front = []
    joint = result['pl'][2]+pb.z(f.joint,l)
    for v in layout['items']:
        pos = V.add(offset,V.scale(v['centre'],.001))
        reach = sum(abs(a)*d/2000 for a,d in zip([0,sin(u),cos(u)],v['mm'],strict=True))
        front.append(joint+pb.z(pos,u)+reach)
    gap = (f.law.wall_plane_z_m-max(front))*1000
    summary = dict(share=result['share'],soft=result['soft'],wallGapMm=gap,
                   limitingIndex=front.index(max(front)),angles=[l,u],balanced=False)
    if not result['soft'] and result['share']>=m.jobs.PLAN['minimumShare']:
        summary['errors'] = pb.validate(row,c,result)
        summary['balanced'] = True
    return summary


def report():
    before = hashes()
    layouts = m.read(trials.FILE)
    if layouts['sources']!=trials.cases.hashes():
        raise ValueError('Stale volume assignments')
    profiles = m.profiles()
    rows = []
    for ref in pb.references():
        for p in profiles:
            for o in ('hip','waist'):
                for run in layouts['runs']:
                    if not run['layout']:
                        continue
                    try:
                        data = evaluate(p,o,ref,run['layout'])
                    except ValueError as ex:
                        data = dict(balanced=False,error=str(ex))
                    rows.append(dict(margin=run['search']['margin'],profile=p['id'],origin=o,kg=ref['kg'],**data))
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,allow_nan=False,indent=2),file=stream)
