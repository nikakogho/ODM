"""Declared straight harness branches against the actual package proxies.

This is a rejection screen. Nominal line clearance does not establish strap
width, deformation, fitting, motion clearance, eye fittings or structure.
"""
from pathlib import Path
import argparse,hashlib
import numpy as np
from scripts import n11_geometry_screen as geometry,artifact_json
from work import n11_eight_branch_mount as mount


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh clearance screen required')
    c,statics=mount.build();rows=[]
    for branch in statics['branches']:
        hits=[]
        for part in c['package']['components']:
            if part['owner']!='equipment':continue
            hit=geometry.segment_box(branch['anchor'],branch['eye'],part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2)
            if hit is not None and hit['interior']:hits.append(dict(component=part['name'],**hit))
        body=geometry.segment_box(branch['anchor'],branch['eye'],c['person']['center_assembly_m'],np.eye(3),np.array(c['person']['dimensions_m'])/2)
        rows.append(dict(branch=branch['name'],equipment_hits=hits,body_interior=body is not None and body['interior']))
    result=dict(scope=__doc__,branches=rows,nominal_centerlines_clear=all(not row['equipment_hits'] and not row['body_interior'] for row in rows),
        full_clearance_qualified=False,sources={str(Path(module.__file__).name):hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() for module in (geometry,mount)},
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
