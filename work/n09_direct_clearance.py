"""Conservative direct-route occupied-envelope screen, not detailed CAD proof."""
from pathlib import Path
from dataclasses import asdict
import argparse,hashlib,json
import numpy as np
from scripts import n04_model as a,artifact_json,n09_drum_clearance as drum
from work.n09_route_development.route_clearance import segment_box


def inspect(receipt):
    c=receipt['input'];m,e,s,report=a.build(c);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=artifact_json.normalize(receipt['model']):raise ValueError('Receipt/model mismatch')
    q=np.array(receipt['state']['drive']['q']);points=a.w.kinematics(mm,q)[3]
    P=np.array(report['carrier_principal_to_assembly']);R,_=a.w.rotation(q[3:6]);origin=np.array(report['carrier_origin_assembly_m'])
    moving=set(c['traverse']['moving_components']);hits=[];drums=[]
    for row in c['package']['components']:
        if row['owner']!='equipment' or row['name']=='left_guide_block':continue
        center=P.T@(np.array(row['center_m'])-origin)
        if row['name'] in moving:center+=np.array(mm.carriage_slope)*(q[6]-mm.carriage_reference_length)
        center=q[:3]+R@center;rotation=R@P.T@np.array(row['rotation'])
        local=(points-center)@rotation;half=np.array(row['dimensions_m'])/2+mm.diameter/2
        segments=[i for i in range(mm.cells) if segment_box(local[i],local[i+1],half)]
        if row['group']=='drum':
            drums.append(dict(component=row['name'],**drum.inspect(local,c['package']['drum'],mm.diameter/2)))
        elif segments:hits.append(dict(component=row['name'],segments=segments,group=row['group']))
    return dict(intersections=hits,drums=drums,static_route_screen_passed=not hits and all(x['passed'] for x in drums),clearance_qualified=False,
        interpretation='Every reported box crossing needs explicit solid/hole resolution. Drum takeoff and launcher bore can be intentional; no blanket exemption is inferred.',scope=__doc__)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    source={**a.source_manifest(),**{p.relative_to(a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__).resolve(),Path(drum.__file__).resolve(),Path('work/n09_route_development/route_clearance.py').resolve())}}
    result=inspect(json.loads(args.input.read_text()));result.update(input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=source)
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['intersections'])
