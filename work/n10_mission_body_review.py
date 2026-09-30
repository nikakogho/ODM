"""Actual recorded body/strap/support review; proxy overlaps are not fitted CAD."""
import argparse,hashlib,json,math,time
from pathlib import Path
import numpy as np
from scripts import n04_model as a,artifact_json
from work.n11_body_package_screen import separation


def angle(R):
    return math.degrees(math.acos(float(np.clip((np.trace(R)-1)/2,-1.,1.))))


def geometry(config):
    m,_,s,info=a.build(config);q=np.array(s.drive.q);n=m.mechanical.size
    P=np.array(info['carrier_principal_to_assembly']);origin=np.array(info['carrier_origin_assembly_m'])
    B0=a.w.rotation(q[n-5:n-2])[0]
    human_local=B0.T@(np.array(config['person']['center_assembly_m'])-q[n-8:n-5])
    parts=[]
    for row in config['package']['components']:
        if row['owner']!='equipment' or row['group']=='pneumatic_gas':continue
        parts.append((row['name'],P.T@(np.array(row['center_m'])-origin),P.T@np.array(row['rotation']),np.array(row['dimensions_m'])/2))
    return m,q,P,B0,human_local,parts


def frame(config,prepared,row):
    m,q0,P,B0,offset,parts=prepared;n=m.mechanical.size;q=np.array(row['q'])
    R=a.w.rotation(q[3:6])[0];B=a.w.rotation(q[n-5:n-2])[0]
    human=q[n-8:n-5]+B@offset;orientation=B@B0.T;half=np.array(config['person']['dimensions_m'])/2
    hits=[]
    for name,local,rotation,h in parts:
        center=q[:3]+R@local;pose=R@rotation
        if np.linalg.norm(center-human)>np.linalg.norm(half)+np.linalg.norm(h):continue
        margin=separation(human,orientation,half,center,pose,h)
        if margin < -1e-9:hits.append(dict(component=name,projection_margin_m=margin))
    return dict(time_s=row['time'],phase=row['phase'],human_center_m=human.tolist(),
        person_rotation_change_deg=angle(orientation),carrier_rotation_change_deg=angle(R@P.T),
        maximum_strap_N=max((x['tension_N'] for x in row.get('straps',[])),default=0.),
        person_travel_m=row['person_travel_m'],fixed_coordinates=row.get('fixed_coordinates'),
        overlaps=hits,vertical_cradle_force_N=sum(row['support_N'].values()))


def run(source,output):
    if output.exists():raise ValueError('Fresh body review output required')
    paths=(source/'config.json',source/'summary.json',source/'frames.json',Path(__file__),Path('work/n11_body_package_screen.py'))
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    doc=json.loads(paths[1].read_bytes());config=json.loads(paths[0].read_bytes())['launch']['input']
    for name,digest in doc['source_manifest'].items():
        p=Path(name);p=p if p.is_absolute() else a.restart.ROOT/p
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Changed physical source: '+name)
    prepared=geometry(config);rows=[frame(config,prepared,row) for row in json.loads(paths[2].read_bytes())]
    first=next((r for r in rows if r['overlaps']),None)
    release=next((r for r in rows if r['fixed_coordinates']==[]),None)
    result=dict(scope=__doc__,source_mission_passed=doc['passed'],source_error=doc['error'],
        first_proxy_overlap=first,release_time_s=None if release is None else release['time_s'],
        maximum_person_rotation_change_deg=max(r['person_rotation_change_deg'] for r in rows),
        maximum_carrier_rotation_change_deg=max(r['carrier_rotation_change_deg'] for r in rows),
        maximum_recorded_strap_N=max(r['maximum_strap_N'] for r in rows),
        all_post_release_guides_removed=release is not None and all(r['fixed_coordinates']==[] for r in rows if r['time_s']>=release['time_s']),
        no_proxy_overlap=first is None,rows=rows,source_manifest=before,
        sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in before.items()),
        hardware_qualified=False,limits='Rigid box proxies and axial tension straps. No human contact force, tissue stress, fitted harness or medical limits. A proxy overlap flags a geometry question; no force is invented.')
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('rows','source_manifest','limits','first_proxy_overlap')},flush=True)
    print(dict(first_proxy_overlap=first),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
