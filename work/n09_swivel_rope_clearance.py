"""Saved-polyline clearance to newly added swivel hardware, not contact dynamics.

Annular bores use exact segment clipping and radial endpoint maxima. Boxes use
conservative rope-radius inflation. This checks saved states, not swept motion.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from scripts import n09_swivel_body as swivel,n11_geometry_screen as boxes,artifact_json
from work import n09_swivel_loaded_probe as loader


def bore_margin(points,half_length,bore_radius,rope_radius):
    """Points in local-Y cylinder frame; None if no axial overlap.

    Require the centreline inside the bore throughout each clipped segment.
    The shortened axial interval test is conservative for the rope end caps.
    """
    margins=[]
    for start,end in zip(points[:-1],points[1:]):
        delta=end-start;lo=0.;hi=1.;extent=half_length+rope_radius
        if abs(delta[1])<1e-15:
            if abs(start[1])>extent:continue
        else:
            t=sorted(((-extent-start[1])/delta[1],(extent-start[1])/delta[1]));lo=max(0.,t[0]);hi=min(1.,t[1])
            if lo>hi:continue
        radius=max(np.linalg.norm((start+t*delta)[[0,2]]) for t in (lo,hi))
        margins.append(bore_radius-rope_radius-radius)
    return min(margins) if margins else None


def inspect(c,m,q,report):
    mm=m.mechanical;R,_=loader.a.w.rotation(q[3:6]);Q,_=swivel.frame(mm,q)
    P=np.array(report['carrier_principal_to_assembly']);origin=np.array(report['carrier_origin_assembly_m'])
    points=loader.a.w.kinematics(mm,q)[3];yaw=set(c['swivel']['components']);moving=set(c['traverse']['moving_components']);rows=[]
    for row in c['package']['components']:
        name=row['name']
        if not (name.startswith('left_pivot_') or name.startswith('left_yoke_') or name.startswith('mount_left_swivel_brace_')):continue
        local=P.T@(np.array(row['center_m'])-origin);rotation=P.T@np.array(row['rotation'])
        if name in yaw:local,_=swivel.local_point(mm,q,local);rotation=Q@rotation
        elif name in moving:local+=np.array(mm.carriage_slope)*(q[6]-mm.carriage_reference_length)
        center=q[:3]+R@local;rotation=R@rotation;dim=np.array(row['dimensions_m'])
        if row.get('shape')=='uniform_annulus_y':
            local_points=(points-center)@rotation;margin=bore_margin(local_points,dim[1]/2,row['bore_diameter_m']/2,mm.diameter/2)
            rows.append(dict(name=name,bore_margin_m=margin,clear=margin is None or margin>=0))
        else:
            hits=[i for i in range(mm.cells) if boxes.segment_box(points[i],points[i+1],center,rotation,dim/2,inflation=mm.diameter/2)]
            rows.append(dict(name=name,inflated_box_hits=hits,clear=not hits))
    return dict(rows=rows,clear=all(r['clear'] for r in rows))


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--trace',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh rope/assembly screen required')
    c,m,e,s,fixed=loader.load(args.initial);saved=json.loads(args.initial.read_text());states=[dict(drive=dict(q=s.drive.q,time=0.))]
    if args.trace:
        trace=json.loads(args.trace.read_text())
        if not trace['completed'] or not trace['energy_passed']:raise ValueError('Accepted trace required')
        states=trace['samples']
    rows=[dict(time_s=state['drive']['time'],**inspect(c,m,np.array(state['drive']['q']),saved['report'])) for state in states]
    result=dict(scope=__doc__,rows=rows,all_saved_states_clear=all(r['clear'] for r in rows),shaft_contact_model_qualified=False,continuous_clearance_qualified=False,
        sources={str(Path(p.__file__)):hashlib.sha256(Path(p.__file__).read_bytes()).hexdigest() for p in (swivel,boxes,loader)},driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        initial_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),trace_sha256=None if args.trace is None else hashlib.sha256(args.trace.read_bytes()).hexdigest())
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(clear=result['all_saved_states_clear'],states=len(rows),warnings=[x for r in rows for x in r['rows'] if not x['clear']]),flush=True)


if __name__=='__main__':main()
