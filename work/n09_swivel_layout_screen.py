"""Bounded relocation screen for the proposed, NOT integrated swivel guide.

Reposition unbought guide/traverse envelopes to make room for yaw. The old
guide mount is explicitly replaced and remains missing, not declared empty
space in a finished design. This only screens housing versus retained kit.
"""
from pathlib import Path
import argparse,copy,hashlib,json,time
import numpy as np
from scripts import artifact_json,n09_single_layer_route as route,n09_direct_exit_route as direct
from work import n09_swivel_geometry as swivel


def candidate(config,outward,side):
    if not 0<=outward<=.06 or not 0<=side<=.075:raise ValueError('Bounded provisional layout offsets')
    c=copy.deepcopy(config);g=direct.geometry(route.Route(),8.);a=np.asarray(g['incoming_direction']);n=np.asarray(c['guide_rotor']['axis_assembly'])
    moving=['left_carriage','left_traverse_nut','left_traverse_screw','left_traverse_rails','left_traverse_bearing_lower','left_traverse_bearing_upper']
    c['package']['components']=[r for r in c['package']['components'] if r['name']!='left_guide_mount']
    for r in c['package']['components']:
        if r['name']=='left_guide_block':r['center_m']=(np.asarray(r['center_m'])+outward*a).tolist()
        elif r['name'] in moving:r['center_m']=(np.asarray(r['center_m'])+outward*a+side*n).tolist()
    # The belt guard is retained, not silently resized. Its new pulley
    # alignment/transmission needs a separate derived design, not this box.
    c['rolling_guide']['center_assembly_m']=(np.asarray(c['rolling_guide']['center_assembly_m'])+outward*a).tolist()
    return c


def inspect(c,angles):
    g=direct.geometry(route.Route(),8.);C=np.asarray(c['rolling_guide']['center_assembly_m']);a=np.asarray(g['incoming_direction']);n=np.asarray(c['guide_rotor']['axis_assembly'])
    E=C-g['bend_radius_m']*np.cross(n,a);body=next(x for x in c['package']['components'] if x['name']=='left_guide_block');rows=[]
    for angle in angles:
        b=np.cos(np.radians(angle))*np.array([0.,1.,0.])+np.sin(np.radians(angle))*n;state=swivel.align(E,C,n,a,b)
        box=dict(center=state['center'],rotation=state['rotation']@np.asarray(body['rotation']),half=np.asarray(body['dimensions_m'])/2);hits=[]
        for other in c['package']['components']:
            if other['owner']!='equipment' or other['name'] in ('left_guide_block','left_guide_mount'):continue
            if swivel.overlap(box,dict(center=other['center_m'],rotation=other['rotation'],half=np.asarray(other['dimensions_m'])/2)):hits.append(other['name'])
        rows.append(dict(angle_deg=angle,hits=hits,center=state['center'],axis=state['axis'],rotation=state['rotation']))
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh relocation screen required')
    old=json.loads(args.fixture.read_text());began=time.perf_counter();rows=[];angles=list(range(-60,61,15))
    for outward in (0.,.02,.04,.06):
        for side in (0.,.025,.05,.075):
            c=candidate(old['input'],outward,side);checks=inspect(c,angles)
            rows.append(dict(outward_shift_m=outward,side_shift_m=side,sampled_housing_clear=not any(r['hits'] for r in checks),checks=checks))
    survivors=[r for r in rows if r['sampled_housing_clear']]
    result=dict(scope=__doc__,rows=rows,survivors=[{k:r[k] for k in ('outward_shift_m','side_shift_m')} for r in survivors],
        fixed_paid_length_only=True,angles_deg=angles,missing_replacement_mount=True,complete_assembly_clearance=False,
        whole_traverse_clearance=False,retained_belt_box_does_not_establish_transmission_alignment=True,
        dynamic_qualification=False,wall_s=time.perf_counter()-began,fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(swivel.__file__),Path(route.__file__),Path(direct.__file__))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(survivors=result['survivors'],wall_s=result['wall_s'])))


if __name__=='__main__':main()
