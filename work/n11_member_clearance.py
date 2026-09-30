"""Audit nonincident frame/frame and strap/frame capsule intersections.

Connected-member and eye-junction contacts are reported, not certified. The
frame uses circumscribed tube capsules. A 25 mm strap half-width is a declared
screen coordinate, not the measured webbing width or a simulated ribbon.
"""
from pathlib import Path
import argparse,hashlib,itertools
import numpy as np
from scripts import n11_segment_clearance as distance,artifact_json
from work import n11_mount_frame_screen as frame,n11_eight_branch_mount as mount


def run(width=.02,strap_halfwidth=.025,rail_halfspan=.22,rear_offset=.18,package_widen=.16):
    if not np.isfinite(strap_halfwidth) or strap_halfwidth<0:raise ValueError('Finite nonnegative strap screening radius')
    r=frame.build(width,rail_halfspan=rail_halfspan,rear_offset=rear_offset,package_widen=package_widen);config,h=mount.build(eye_halfspan=.22,package_widen=package_widen)
    tube_radius=width/np.sqrt(2);rows=[]
    def audit(name1,a,b,r1,name2,c,d,r2,kind):
        closest=distance.closest(a,b,c,d);clearance=closest['distance_m']-r1-r2
        incident=any(np.linalg.norm(np.asarray(x)-y)<1e-12 for x in (a,b) for y in (c,d))
        rows.append(dict(first=name1,second=name2,kind=kind,centerline=closest,clearance_m=clearance,
            incident=incident,intersecting=clearance<0.,classification='joint geometry unresolved' if incident else 'nonincident capsule overlap' if clearance<0 else 'separated capsule proxies'))
    for a,b in itertools.combinations(r['members'],2):
        audit(a['name'],a['start_m'],a['end_m'],tube_radius,b['name'],b['start_m'],b['end_m'],tube_radius,'frame/frame')
    for strap in h['branches']:
        for member in r['members']:
            audit(strap['name'],strap['eye'],strap['anchor'],strap_halfwidth,member['name'],member['start_m'],member['end_m'],tube_radius,'strap/frame')
    overlaps=[x for x in rows if x['intersecting'] and not x['incident']]
    return dict(scope=__doc__,tube_width_m=width,strap_halfwidth_m=strap_halfwidth,rail_halfspan_m=rail_halfspan,rows=rows,nonincident_overlaps=overlaps,
        nonincident_capsule_screen_passed=not overlaps,manufactured_clearance_qualified=False,
        unresolved_incident_pairs=sum(x['incident'] for x in rows),frame=r,input=config,statics=h)


def sources():
    paths=[Path(x.__file__) for x in (distance,frame,mount,frame.beam,frame.geometry)]+[Path(__file__),Path('work/n11_layout_candidates.py'),Path('work/n11_body_package_screen.py')]
    return {**mount.a.source_manifest(),**{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--rail-halfspan',type=float,default=.22)
    p.add_argument('--rear-offset',type=float,default=.18);p.add_argument('--package-widen',type=float,default=.16);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh clearance audit required')
    args.output.mkdir()
    before=sources()
    result=run(rail_halfspan=args.rail_halfspan,rear_offset=args.rear_offset,package_widen=args.package_widen);result.update(sources=before,sources_unchanged=before==sources())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(passed=result['nonincident_capsule_screen_passed'],overlaps=result['nonincident_overlaps'],unresolved_junctions=result['unresolved_incident_pairs'],
        equipment_body_hits=result['frame']['unintended_clearance_hits'],member_mass_kg=result['frame']['added_member_mass_kg'],
        nominal_deflection_m=result['frame']['beam_results'][0]['maximum_displacement_m']),flush=True)


if __name__=='__main__':main()
