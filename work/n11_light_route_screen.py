"""Static finite-guide diagnostic for a tilted, equivalent-pickup candidate.

Reconstruct the already-inventoried incoming-axis swivel at the same payout.
No contact dynamics, force-selected yaw or moving-rope ownership is inferred.
A circular rope centreline is an ideal geometric path, not groove retention.
"""
import argparse,copy,hashlib,json,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import artifact_json,n11_geometry_screen as boxes
from work import n09_swivel_geometry as swivel,n11_current_suspension as heavy

DETAIL=Path('work/n09-swivel-owned-package-v3/input.json')


def finite_geometry(c,b,detail):
    b=np.asarray(b,dtype=float)
    if b.shape!=(3,) or not np.isfinite(b).all() or abs(np.linalg.norm(b)-1)>1e-10:
        raise ValueError('Unit finite outgoing direction required')
    s=detail['swivel'];E=np.array(s['pivot_assembly_m']);C=np.array(detail['rolling_guide']['center_assembly_m'])
    a=np.array(s['axis_assembly']);n=np.array(detail['guide_rotor']['axis_assembly'])
    radius=float(np.linalg.norm(C-E));pose=swivel.align(E,C,n,a,b);Q=pose['rotation'];N=pose['axis'];center=pose['center']
    # Positive travel starts along incoming a. A long return wrap is retained,
    # never silently replaced by the opposite tangent or reversed travel.
    angle=math.atan2(float(N@np.cross(a,b)),float(a@b))%(2*math.pi)
    exit=center-radius*np.cross(N,b)
    arc=np.array([center+Rotation.from_rotvec(t*N).apply(E-center) for t in np.linspace(0.,angle,65)])
    moved=copy.deepcopy(c);names=set(s['components']);seen=set()
    for p in moved['package']['components']:
        if p['name'] in names:
            p['center_m']=(E+Q@(np.array(p['center_m'])-E)).tolist()
            p['rotation']=(Q@np.array(p['rotation'])).tolist();seen.add(p['name'])
    if names!=seen:raise ValueError('Every original swivel-owned mass must be retained once')
    heavy.refresh(moved);mass,com=heavy.payload(moved)
    return moved,dict(outgoing=b,pivot=E,center=center,exit=exit,arc=arc,radius_m=radius,axis=N,
        yaw_rad=pose['yaw_rad'],wrap_rad=angle,short_forward_wrap=0.<angle<=math.pi,
        relocated_com=com,payload_mass_kg=mass)


def reconstruct(c,b,detail):
    moved,state=finite_geometry(c,b,detail)
    b,E,center,exit,arc,radius,N,angle,com,mass=[state[k] for k in
        ('outgoing','pivot','center','exit','arc','radius_m','axis','wrap_rad','relocated_com','payload_mass_kg')]
    force=mass*9.81*b;moment=np.cross(exit-com,force)
    rope_radius=c['package']['drum']['rope_diameter_m']/2
    sagitta=radius*(1-math.cos(angle/128))
    paths=[('guide_arc',p,q,rope_radius+sagitta) for p,q in zip(arc[:-1],arc[1:])]
    paths.append(('actual_external_span',exit,exit+8*b,rope_radius))
    hits=set()
    for label,p,q,r in paths:
        for part in moved['package']['components']:
            if part['owner']!='equipment' or part['group']=='pneumatic_gas' or part['name']=='left_guide_block':continue
            h=boxes.segment_box(p,q,part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2,inflation=r)
            if h and h['interior']:hits.add((label,part['name']))
        h=boxes.segment_box(p,q,c['person']['center_assembly_m'],np.eye(3),np.array(c['person']['dimensions_m'])/2,inflation=r)
        if h and h['interior']:hits.add((label,'body'))
        for j,strap in enumerate(c['straps']):
            from scripts.n11_segment_clearance import closest
            anchor=np.array(c['person']['center_assembly_m'])+strap['person_local_m']
            if closest(p,q,anchor,strap['chassis_assembly_m'])['distance_m']<r+.005:hits.add((label,f'strap_{j}'))
    # Guide housing versus fixed kit. Other yaw-owned parts are omitted here
    # because their joints and annular bearing interfaces require solid detail.
    block=next(p for p in moved['package']['components'] if p['name']=='left_guide_block')
    housing_hits=[]
    for part in moved['package']['components']:
        if part['owner']!='equipment' or part['name'] in detail['swivel']['components'] or part['group']=='pneumatic_gas':continue
        if swivel.overlap(dict(center=block['center_m'],rotation=block['rotation'],half=np.array(block['dimensions_m'])/2),
            dict(center=part['center_m'],rotation=part['rotation'],half=np.array(part['dimensions_m'])/2)):
            housing_hits.append(part['name'])
    return dict(**state,external_force_N=force,external_moment_Nm=moment,
        external_moment_norm_Nm=float(np.linalg.norm(moment)),clearance_hits=[dict(path=p,component=k) for p,k in sorted(hits)],
        housing_hits=housing_hits,tangent_orthogonality=float(N@b),
        arc_endpoint_error_m=float(np.linalg.norm(arc[-1]-exit)),
        physical_guide_contact_qualified=False,dynamics_qualified=False,
        limitations=['Circular geometric path only; no force-selected swivel equilibrium or groove retention',
            'Fixed payout, no drum-to-entry path or whole-travel sweep',
            'Inflated box hits are conservative conflicts requiring solid geometry, not proof of hardware contact',
            'Other yaw-member interfaces and bearings not clearance-qualified',
            'External moment excludes deployed cable gravity and friction; must not seed an exact full-model equilibrium'])


def run(source,output):
    if output.exists():raise ValueError('Fresh route diagnostic required')
    c=json.loads((source/'input.json').read_bytes());detail=json.loads(DETAIL.read_bytes())
    result=reconstruct(c,np.array(c['cable']['direction']),detail)
    result.update(scope=__doc__,equivalent_pickup=np.array(c['outlet_assembly_m']),
        equivalent_pickup_to_actual_exit_m=float(np.linalg.norm(result['exit']-c['outlet_assembly_m'])),
        same_equilibrium_qualified=result['external_moment_norm_Nm']<1e-6 and not result['clearance_hits'] and not result['housing_hits'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in
            (source/'input.json',DETAIL,Path(__file__),Path(heavy.__file__),Path(swivel.__file__),Path(boxes.__file__),Path('scripts/n11_segment_clearance.py'))})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('yaw_rad','wrap_rad','external_moment_norm_Nm','clearance_hits','housing_hits','same_equilibrium_qualified')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
