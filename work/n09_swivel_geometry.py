"""Proposed one-axis incoming-tangent swivel: kinematics and package screen.

Not connected to dynamics. Alignment is a calculated equilibrium target,
not a massless instantaneous servo in the physical runtime. A hollow pivot,
retainer, bearings and bracket require explicit inventory and force models.
"""
from pathlib import Path
import argparse,hashlib,json,math
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import artifact_json,n09_single_layer_route as route,n09_direct_exit_route as direct


def align(pivot,center,axis,incoming,outgoing):
    E,C,n,a,b=[np.asarray(x,dtype=float) for x in (pivot,center,axis,incoming,outgoing)]
    if any(x.shape!=(3,) or not np.isfinite(x).all() for x in (E,C,n,a,b)):raise ValueError('Finite 3D vectors required')
    if any(abs(np.linalg.norm(x)-1)>1e-10 for x in (n,a,b)) or abs(n@a)>1e-10:raise ValueError('Unit perpendicular input frame required')
    desired=np.cross(a,b);length=np.linalg.norm(desired)
    if length<1e-8:raise ValueError('Collinear rays do not define a unique swivel plane')
    desired/=length
    if desired@n<0:desired=-desired
    yaw=math.atan2(float(a@np.cross(n,desired)),float(n@desired));Q=Rotation.from_rotvec(yaw*a).as_matrix()
    return dict(yaw_rad=yaw,rotation=Q,center=E+Q@(C-E),axis=Q@n)


def overlap(A,B):
    ca,ra,ha=[np.asarray(A[k]) for k in ('center','rotation','half')];cb,rb,hb=[np.asarray(B[k]) for k in ('center','rotation','half')]
    for axis in [*ra.T,*rb.T,*[np.cross(x,y) for x in ra.T for y in rb.T]]:
        length=np.linalg.norm(axis)
        if length<1e-12:continue
        axis=axis/length
        if abs(axis@(cb-ca))>=abs(axis@ra)@ha+abs(axis@rb)@hb-1e-10:return False
    return True


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh geometry candidate required')
    old=json.loads(args.fixture.read_text());c=old['input'];g=direct.geometry(route.Route(),8.);C=np.asarray(c['rolling_guide']['center_assembly_m'])
    a=np.asarray(g['incoming_direction']);n=np.asarray(c['guide_rotor']['axis_assembly']);E=C-g['bend_radius_m']*np.cross(n,a)
    body=next(x for x in c['package']['components'] if x['name']=='left_guide_block');r=np.asarray(body['rotation']);dims=np.asarray(body['dimensions_m']);mass=body['mass_kg']
    J=r@np.diag(mass/12*(np.sum(dims*dims)-dims*dims))@r.T
    inertia=float(a@J@a+mass*(np.linalg.norm(C-E)**2-((C-E)@a)**2));rows=[]
    for degrees in (-60,-45,-30,0,30,45,60):
        b=np.cos(np.radians(degrees))*np.array([0.,1.,0.])+np.sin(np.radians(degrees))*n
        state=align(E,C,n,a,b);Q=state['rotation'];new=dict(center=state['center'],rotation=Q@r,half=dims/2);hits=[]
        for other in c['package']['components']:
            if other['owner']!='equipment' or other['name'] in ('left_guide_block','left_guide_mount'):continue
            box=dict(center=other['center_m'],rotation=other['rotation'],half=np.asarray(other['dimensions_m'])/2)
            if overlap(new,box):hits.append(other['name'])
        tension=1700.;stiffness=tension*g['bend_radius_m']*np.linalg.norm(np.cross(a,b))
        rows.append(dict(out_of_plane_deg=degrees,**state,block_overlap_candidates=hits,
            axis_dot_outgoing=float(state['axis']@b),center_shift_m=float(np.linalg.norm(state['center']-C)),
            illustrative_tension_N=tension,ideal_equal_tension_yaw_stiffness_Nm_rad=stiffness,
            allocated_block_only_frequency_Hz=math.sqrt(stiffness/inertia)/(2*math.pi)))
    result=dict(scope=__doc__,rows=rows,pivot_assembly_m=E,incoming_axis=a,
        allocated_block_only_yaw_inertia_kg_m2=inertia,additional_pivot_bracket_retainer_mass_kg=None,
        mass_ownership_note='Old guide-block mass must move from fixed carrier ownership into coupled swivel kinematics; this screen does not alter the current inventory or runtime.',
        missing=['explicit retained housing geometry','hollow pivot and bearings','mount load path','new mass and coupled inertia','friction and stops','dynamic alignment','launch routing','whole-travel clearance'],
        qualified=False,fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(route.__file__),Path(direct.__file__))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(inertia=inertia,rows=[{k:v for k,v in row.items() if k not in ('rotation','axis','center')} for row in rows])))


if __name__=='__main__':main()
