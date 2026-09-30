"""Partial assembly clearance with real annular voids and named joint issues.

One line yaws and the other is stowed. Nominal shaft fits can share cylindrical
boundaries without volume overlap. Intersecting joint envelopes are retained
as unresolved joint details, never counted as completed manufactured clearance.
"""
from pathlib import Path
import argparse,copy,hashlib,itertools,time
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n09_swivel_package as package,artifact_json
from work import n09_swivel_geometry as sat


def annular_void_separates(a,b):
    if any(x.get('shape')!='uniform_annulus_y' for x in (a,b)):return False
    axis=np.asarray(a['rotation'])[:,1];other=np.asarray(b['rotation'])[:,1];delta=np.asarray(b['center_m'])-a['center_m']
    if abs(abs(axis@other)-1)>1e-10 or np.linalg.norm(delta-axis*(axis@delta))>1e-10:return False
    return (abs(axis@delta)>=(a['dimensions_m'][1]+b['dimensions_m'][1])/2-1e-10 or
        max(a['bore_diameter_m'],b['bore_diameter_m'])>=min(a['dimensions_m'][0],b['dimensions_m'][0])-1e-10)


def joint_issue(a,b):
    names={a['name'],b['name']}
    for side in ('left','right'):
        if side+'_pivot_flange' in names and any(n.startswith(side+'_yoke_') for n in names):return 'flange/yoke joint requires actual bores and connection geometry'
        if side+'_pivot_housing' in names and any(n.startswith('mount_'+side+'_swivel_brace_0_') for n in names):return 'housing saddle/mount material trim and attachment unresolved'
        if side+'_carriage' in names and any(n.startswith('mount_'+side+'_swivel_brace_2_') for n in names):return 'carriage interface pocket/end bracket unresolved'
        if any(n.startswith(side+'_brace_weld_') for n in names) and any(n.startswith('mount_'+side+'_swivel_brace_') for n in names):return 'weld fillet envelope, not its actual solid profile'
    return None


def cylinder_box_separates(first,second):
    """Sufficient exact support-plane test, ignoring the annulus bore.

    Failure to find a plane retains the warning; this is not a complete
    cylinder/box intersection solver. No sampled surface can falsely clear.
    """
    if first.get('shape')!='uniform_annulus_y':first,second=second,first
    if first.get('shape')!='uniform_annulus_y' or second.get('shape')=='uniform_annulus_y':return False
    axis=np.asarray(first['rotation'])[:,1];R=np.asarray(second['rotation']);delta=np.asarray(second['center_m'])-first['center_m']
    radius=first['dimensions_m'][0]/2;length=first['dimensions_m'][1]/2;half=np.asarray(second['dimensions_m'])/2
    directions=[axis,delta-axis*(axis@delta),*R.T,*[np.cross(axis,b) for b in R.T]]
    for direction in directions:
        norm=np.linalg.norm(direction)
        if norm<1e-12:continue
        d=direction/norm;t=float(np.clip(d@axis,-1.,1.))
        support=length*abs(t)+radius*np.sqrt(max(0.,1-t*t))+abs(d@R)@half
        if abs(d@delta)>support+1e-10:return True
    return False


def inspect(config,angle):
    c=copy.deepcopy(config);s=c['swivel'];a=np.asarray(s['axis_assembly']);E=np.asarray(s['pivot_assembly_m']);Q=Rotation.from_rotvec(np.radians(angle)*a).as_matrix();yaw=set(s['components'])
    for row in c['package']['components']:
        if row['name'] in yaw:
            row['center_m']=(E+Q@(np.asarray(row['center_m'])-E)).tolist();row['rotation']=(Q@np.asarray(row['rotation'])).tolist()
    rows=[r for r in c['package']['components'] if r['owner']=='equipment'];issues=[];joints=[];separated=0
    for first,second in itertools.combinations(rows,2):
        if not any('pivot_' in r['name'] or 'yoke_' in r['name'] or 'swivel_brace_' in r['name'] or 'brace_weld_' in r['name'] for r in (first,second)):continue
        box=lambda r:dict(center=r['center_m'],rotation=r['rotation'],half=np.asarray(r['dimensions_m'])/2)
        if not sat.overlap(box(first),box(second)):continue
        if annular_void_separates(first,second) or cylinder_box_separates(first,second):separated+=1;continue
        reason=joint_issue(first,second);entry=dict(first=first['name'],second=second['name'])
        if reason:joints.append(dict(**entry,reason=reason))
        else:issues.append(entry)
    return dict(unintended_envelope_hits=issues,unresolved_joint_envelopes=joints,annular_void_separations=separated)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh assembly screen required')
    began=time.perf_counter();rows=[]
    for L in (.6,8.,16.):
        c,_=package.reference(free_span=L)
        for angle in (-60,-30,0,30,60):
            if time.perf_counter()-began>120:raise RuntimeError('Assembly-clearance review budget')
            rows.append(dict(free_span_m=L,angle_deg=angle,**inspect(c,angle)))
    result=dict(scope=__doc__,rows=rows,wall_s=time.perf_counter()-began,nonincident_sampled_clear=not any(r['unintended_envelope_hits'] for r in rows),
        manufactured_clearance_qualified=False,dynamic_qualification=False,
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(package.__file__),Path(sat.__file__),Path(package.tubes.__file__))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    pairs=sorted({(x['first'],x['second']) for r in rows for x in r['unintended_envelope_hits']})
    print(artifact_json.dumps(dict(clear=result['nonincident_sampled_clear'],unintended_pairs=pairs,max_joint_pairs=max(len(r['unresolved_joint_envelopes']) for r in rows),wall_s=result['wall_s'])))


if __name__=='__main__':main()
