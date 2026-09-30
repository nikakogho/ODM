"""Recheck candidate envelopes after rebuilding winding phase and belt layout.

The earlier relocation screen left the belt envelope unchanged and omitted
the projecting shaft/flange. This screen removes neither collision silently.
The old guide mount is marked for replacement; brackets/retainer remain absent.
"""
from pathlib import Path
import argparse,hashlib,time
import numpy as np
from scripts import artifact_json,n09_direct_package as package
from work import n09_compact_swivel_screen as pivot


def new_boxes(c,shaft_front=.040):
    box=pivot.pivot_box(c,.06,.06);d=pivot.dimensions(.06,.06);a=box['rotation'][:,0]
    E=box['center']+(d['front_distance_m']+d['rear_distance_m'])/2*a
    return dict(housing=box,shaft=dict(center=E-(shaft_front+d['rear_distance_m'])/2*a,rotation=box['rotation'],half=np.array([d['rear_distance_m']-shaft_front,.025,.025])/2),
        flange=dict(center=E-(shaft_front+.003)*a,rotation=box['rotation'],half=np.array([.006,.05,.05])/2))


def inspect(c,angles):
    c={**c,'package':{**c['package'],'components':[r for r in c['package']['components'] if r['name'] not in ('left_guide_mount','right_guide_mount')]}}
    checks=[];bodies=c['package']['components'];guide=next(r for r in bodies if r['name']=='left_guide_block');boxes=new_boxes(c)
    fixed=[]
    for name,box in boxes.items():
        for other in bodies:
            if other['owner']!='equipment' or other['name']=='left_guide_block':continue
            if pivot.swivel.overlap(box,dict(center=other['center_m'],rotation=other['rotation'],half=np.asarray(other['dimensions_m'])/2)):fixed.append([name,other['name']])
    for state in pivot.layout.inspect(c,angles):
        moving=dict(center=state['center'],rotation=state['rotation']@np.asarray(guide['rotation']),half=np.asarray(guide['dimensions_m'])/2)
        hits=state['hits']+[name for name,box in boxes.items() if pivot.swivel.overlap(moving,box)]
        if hits:checks.append(dict(angle_deg=state['angle_deg'],hits=hits))
    return dict(fixed_hits=fixed,steering_hits=checks)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh geometry receipt required')
    began=time.perf_counter();rows=[];angles=list(range(-60,61,5));lengths=(.6,1.,4.,8.,12.,16.)
    for outward in (.12,.14):
        for side in (.05,.075):
            checks=[]
            for L in lengths:
                if time.perf_counter()-began>60:raise RuntimeError('Rebuilt geometry budget')
                c=package.reference(16,L,free_cells=8,outward_shift=outward,side_shift=side)
                checks.append(dict(free_span_m=L,**inspect(c,angles)))
            rows.append(dict(outward_shift_m=outward,side_shift_m=side,checks=checks,sampled_clear=not any(r['fixed_hits'] or r['steering_hits'] for r in checks)))
    result=dict(scope=__doc__,rows=rows,wall_s=time.perf_counter()-began,
        survivors=[{k:r[k] for k in ('outward_shift_m','side_shift_m')} for r in rows if r['sampled_clear']],
        sample_count=len(rows)*len(lengths)*len(angles),complete_geometry_qualified=False,dynamics_qualified=False,
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(package.__file__),Path(pivot.__file__),Path(pivot.layout.__file__),Path(pivot.swivel.__file__))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(survivors=result['survivors'],sample_count=result['sample_count'],wall_s=result['wall_s'])))


if __name__=='__main__':main()
