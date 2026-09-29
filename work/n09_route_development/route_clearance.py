"""Conservative saved-route/proxy overlap and spool-exit geometry screen.

Inflated component boxes are occupied-envelope candidates, not detailed solids.
An intersection requires geometric resolution; it is not proof of a collision.
"""
import hashlib,json
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import n04_model as a,artifact_json


def segment_box(p,q,half):
    direction=q-p;lo=0.;hi=1.
    for i in range(3):
        if abs(direction[i])<1e-14:
            if abs(p[i])>half[i]:return False
        else:
            x=(-half[i]-p[i])/direction[i];y=(half[i]-p[i])/direction[i]
            lo=max(lo,min(x,y));hi=min(hi,max(x,y))
            if lo>hi:return False
    return True


def inspect(path):
    r=json.loads(path.read_text());c=r['input'];m,e,s,_=a.build(c);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=r['model']:raise ValueError('Saved and reconstructed mechanical models differ')
    q=np.asarray(r['state']['drive']['q']);points=a.w.kinematics(mm,q)[3];shift=q[:3]-np.asarray(s.drive.q)[:3];hits=[]
    for row in c['package']['components']:
        if row['owner']!='equipment' or row['group']=='guide':continue
        R=np.asarray(row['rotation']);center=np.array(row['center_m'])+shift
        local=(points-center)@R;half=np.array(row['dimensions_m'])/2+mm.diameter/2
        segments=[i for i in range(mm.cells) if segment_box(local[i],local[i+1],half)]
        if segments:hits.append(dict(component=row['name'],segments=segments,meaning='Conservative inflated-box intersection; actual solid/hole/clearance unresolved'))
    drum=next(row for row in c['package']['components'] if row['name']=='left_drum');center=np.array(drum['center_m'])+shift
    axis=np.array(c['package']['drum']['shaft_axis']);delta=points[0]-center;axial=float(delta@axis);radial=delta-axial*axis
    radius=float(a.d.ports.radius(mm,q[6]));direction=(points[1]-points[0])/np.linalg.norm(points[1]-points[0])
    return dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),screen_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),physical_sources=a.source_manifest(),
        intersections=hits,outlet=dict(axial_offset_m=axial,radial_offset_m=float(np.linalg.norm(radial)),annulus_radius_m=radius,
            radial_gap_m=float(np.linalg.norm(radial)-radius),drum_half_width_m=mm.width/2,tangent_axis_dot=float(direction@axis),
            meaning='Configured fixed outlet is a fairlead reduction, not the instantaneous wound-rope tangent/level-wind geometry'),
        clearance_qualified=False,scope=__doc__)


if __name__=='__main__':
    out=Path('work/n09-routed-clearance-v2')
    if out.exists():raise ValueError('Fresh output required')
    r=inspect(Path('work/n09-routed-supported-initial16-v1/summary.json'));out.mkdir(parents=True)
    (out/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8');print(r)
