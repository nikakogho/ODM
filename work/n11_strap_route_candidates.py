"""Bounded prospective eye-position comparison after straight-route rejection.

Only two provisional upper-front eyes change; force balance, rest lengths and
elastic stability are recomputed. No support-member or full-clearance credit.
"""
from pathlib import Path
import argparse,hashlib
import numpy as np
from scripts import n11_geometry_screen as geometry,artifact_json
from work import n11_eight_branch_mount as mount


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--spacing',action='store_true');args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh bounded comparison required')
    args.output.mkdir();rows=[]
    # Explicit small grid, not fitting a trajectory or relaxing load limits.
    for y in ((.22,.24,.28) if args.spacing else (.4,.6,.8)):
        for z in ((.12,.16,.20) if args.spacing else (.0,.08,.3,.45)):
            try:
                c,r=mount.build(**(dict(eye_halfspan=y,package_widen=z) if args.spacing else dict(upper_front_eye_y=y,upper_front_eye_z=z)));hits=[]
                for branch in r['branches']:
                    for part in c['package']['components']:
                        if part['owner']!='equipment':continue
                        hit=geometry.segment_box(branch['anchor'],branch['eye'],part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2,inflation=.025)
                        if hit is not None and hit['interior']:hits.append([branch['name'],part['name']])
                row=dict(parameters=dict(eye_halfspan=y,package_widen=z) if args.spacing else dict(upper_front_eye_y=y,upper_front_eye_z=z),static_checks=r['checks'],equipment_hits_25mm_expansion=hits,conditional_geometry_candidate=r['passed'] and not hits)
                if row['conditional_geometry_candidate']:
                    (args.output/f'input-y{y}-z{z}.json').write_text(artifact_json.dumps(c),encoding='utf-8')
                    (args.output/f'statics-y{y}-z{z}.json').write_text(artifact_json.dumps(r),encoding='utf-8')
            except Exception as error:row=dict(y=y,z=z,failure=repr(error),conditional_geometry_candidate=False)
            rows.append(row)
    result=dict(scope=__doc__,rows=rows,sources={str(Path(x.__file__).name):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest() for x in (geometry,mount)},
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),structure_complete=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(rows,flush=True)


if __name__=='__main__':main()
