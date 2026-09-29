"""Current body/equipment box-proxy intersections; not fitted-body CAD.

Uses the actual supported initial pose and configured body dimensions. A box
intersection needs geometry/design resolution; no solid contact is invented.
"""
from pathlib import Path
from dataclasses import asdict
import argparse,json,hashlib
import numpy as np
from scripts import n04_model as a,artifact_json


def separation(A,RA,ha,B,RB,hb):
    """Largest separating-axis projection margin for two oriented boxes."""
    axes=[*RA.T,*RB.T,*[np.cross(x,y) for x in RA.T for y in RB.T]]
    values=[]
    for axis in axes:
        norm=np.linalg.norm(axis)
        if norm<1e-12:continue
        u=axis/norm;values.append(abs((B-A)@u)-abs(RA.T@u)@ha-abs(RB.T@u)@hb)
    return float(max(values))


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh diagnostic required')
    path=Path('work/n09-direct-initial16-v4/summary.json');r=json.loads(path.read_text());c=r['input'];m,e,template,report=a.build(c);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=r['model']:raise ValueError('Exact configuration/model required')
    if any(r['sources'].get(k)!=v for k,v in a.source_manifest().items()):raise ValueError('Unchanged physical model required')
    q=np.array(r['state']['drive']['q']);q0=np.array(template.drive.q);R=a.w.rotation(q[3:6])[0];B=a.w.rotation(q[mm.size-5:mm.size-2])[0];B0=a.w.rotation(q0[mm.size-5:mm.size-2])[0]
    human=q[mm.size-8:mm.size-5]+B@B0.T@(np.array(c['person']['center_assembly_m'])-q0[mm.size-8:mm.size-5]);half=np.array(c['person']['dimensions_m'])/2
    P=np.array(report['carrier_principal_to_assembly']);origin=np.array(report['carrier_origin_assembly_m']);moving=set(c['traverse']['moving_components']);rows=[]
    for row in c['package']['components']:
        if row['owner']!='equipment':continue
        local=P.T@(np.array(row['center_m'])-origin)
        if row['name'] in moving:local+=np.array(mm.carriage_slope)*(q[6]-mm.carriage_reference_length)
        center=q[:3]+R@local;rotation=R@P.T@np.array(row['rotation'])
        margin=separation(human,B,half,center,rotation,np.array(row['dimensions_m'])/2)
        rows.append(dict(component=row['name'],projection_margin_m=margin,proxy_intersection=margin<0.))
    mounts=[]
    for spring in e.base.springs:
        point=a.e.point(mm,q,spring.a)[0];local=B.T@(point-human)
        mounts.append(dict(point_world_m=point,body_local_m=local,inside_body_box=bool(np.all(abs(local)<half))))
    # Independent simple limits and frame covariance of the SAT diagnostic.
    I=np.eye(3);O=np.zeros(3);h=np.ones(3)
    assert separation(O,I,h,np.array([3.,0,0]),I,h)==1.
    assert separation(O,I,h,np.array([1.,0,0]),I,h)==-1.
    T=a.w.rotation(np.array([.2,-.3,.1]))[0];shift=np.array([4.,-2.,1.]);point=np.array([2.5,.2,.1])
    assert abs(separation(O,I,h,point,I,h)-separation(shift,T,h,shift+T@point,T,h))<1e-12
    result=dict(scope=__doc__,input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        body_center_world_m=human,body_dimensions_m=c['person']['dimensions_m'],equipment=rows,carrier_strap_mounts=mounts,
        intersections=[x['component'] for x in rows if x['proxy_intersection']],source_physics=a.source_manifest(),
        checks=dict(separated_box=True,overlapping_box=True,rigid_transform=True),qualified=False)
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:result[k] for k in ('intersections','carrier_strap_mounts','checks')},flush=True)


if __name__=='__main__':main()
