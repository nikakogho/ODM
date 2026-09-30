"""Move the unbought swivel farther outward after its bearing housing failed.

No physical runtime mutation. Screen the guide and bearing housing together;
the connecting bracket, keeper and realigned transmission remain to be built.
"""
from pathlib import Path
import argparse,copy,hashlib,json,time
import numpy as np
from scripts import artifact_json
from work import n09_compact_swivel_screen as pivot


def relocated(c,outward,side):
    if not .06<=outward<=.14:raise ValueError('Reviewed outward screen range is 60 to 140 mm')
    new=pivot.layout.candidate(c,.06,side);a=np.asarray(pivot.direct.geometry(pivot.route.Route(),8.)['incoming_direction'])
    names={'left_guide_block','left_carriage','left_traverse_nut','left_traverse_screw','left_traverse_rails','left_traverse_bearing_lower','left_traverse_bearing_upper'}
    for row in new['package']['components']:
        if row['name'] in names:row['center_m']=(np.asarray(row['center_m'])+(outward-.06)*a).tolist()
    new['rolling_guide']['center_assembly_m']=(np.asarray(new['rolling_guide']['center_assembly_m'])+(outward-.06)*a).tolist()
    return new


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    c=json.loads(args.fixture.read_text())['input'];began=time.perf_counter();rows=[];near=.06;spacing=.06
    lengths=(.6,1.,4.,8.,12.,16.);angles=list(range(-60,61,5));load=pivot.load_screen(near,spacing)
    for outward in (.08,.10,.12,.14):
        for side in (.05,.075):
            checks=[]
            for L in lengths:
                if time.perf_counter()-began>120:raise RuntimeError('Relocation review budget')
                new=relocated(pivot.travel.geometry_at(c,L),outward,side)
                assembly=pivot.inspect(new,near,spacing,angles)
                states=pivot.layout.inspect(new,angles)
                checks.append(dict(free_span_m=L,**assembly,guide_other_hits=[dict(angle_deg=s['angle_deg'],hits=s['hits']) for s in states if s['hits']]))
            clear=not any(r['fixed_hits'] or r['guide_box_hit_angles'] or r['guide_other_hits'] for r in checks)
            rows.append(dict(outward_m=outward,side_m=side,checks=checks,sampled_guide_and_pivot_clear=clear))
    result=dict(scope=__doc__,near_m=near,spacing_m=spacing,load_screen=load,dimensions=pivot.dimensions(near,spacing),rows=rows,
        survivors=[dict(outward_m=r['outward_m'],side_m=r['side_m']) for r in rows if r['sampled_guide_and_pivot_clear'] and load['all_load_points_pass']],
        sample_count=len(rows)*len(lengths)*len(angles),wall_s=time.perf_counter()-began,complete_clearance=False,dynamics_qualified=False,
        fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(pivot.__file__),Path(pivot.layout.__file__),Path(pivot.travel.__file__),Path(pivot.swivel.__file__))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(survivors=result['survivors'],mass_subtotal_kg=load['subtotal_kg'],sample_count=result['sample_count'],wall_s=result['wall_s'])))


if __name__=='__main__':main()
