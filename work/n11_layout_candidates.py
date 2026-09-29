"""Packaging/load-line design comparison, not a free-equilibrium solution.

Retains the existing cable hardware topology; explores reversing its fore/aft
orientation, lateral spacing, and relocating three auxiliary components.
The old straps are deliberately not credited as a corrected harness.
"""
from pathlib import Path
from dataclasses import replace,asdict
import argparse,copy,json,hashlib,math
import numpy as np
from scripts import n09_direct_package as package,n04_model as a,n09_direct_exit_route as direct,n09_single_layer_route as route,artifact_json
from work.n11_body_package_screen import separation


def candidate(*,reverse=False,widen=0.,relocate=False,outboard=False,balance_body=False):
    c=package.reference();R=np.diag([-1.,1.,-1.]) if reverse else np.eye(3)
    for row in c['package']['components']:
        if row['owner']=='person_harness':continue
        center=np.array(row['center_m']);dims=np.array(row['dimensions_m'])
        if row['name'].startswith(('left_','right_')):center[0]+=(-1 if row['name'].startswith('left_') else 1)*widen
        if row['name'] in ('frame_bar_left','frame_bar_right'):center[0]+=np.sign(center[0])*widen
        if row['name'] in ('frame_bar_front','frame_bar_back'):
            dims[0]+=2*widen;row['mass_kg']=2700.*float(np.prod(dims));row['dimensions_m']=dims.tolist()
        row['center_m']=(R@center).tolist();row['rotation']=(R@np.array(row['rotation'])).tolist()
        if relocate and row['name'] in ('battery','esc_cooling','brake_release_supply'):
            row['center_m']={'battery':[0.,-.4,.15],'esc_cooling':[0.,.27,.15],'brake_release_supply':[0.,.1,.19]}[row['name']]
            row['source']+='; N11 provisional relocation, wiring/mount/thermal/strength unresolved'
    for key in ('outlet_assembly_m',):c[key]=(R@(np.array(c[key])+[-widen,0.,0.])).tolist()
    c['rolling_guide']['center_assembly_m']=(R@(np.array(c['rolling_guide']['center_assembly_m'])+[-widen,0.,0.])).tolist()
    c['single_layer']['radial_direction_assembly']=(R@np.array(c['single_layer']['radial_direction_assembly'])).tolist()
    c['guide_rotor']['axis_assembly']=(R@np.array(c['guide_rotor']['axis_assembly'])).tolist()
    if outboard:
        rows=c['package']['components'];guide=np.array(next(r['center_m'] for r in rows if r['name']=='right_guide_block'));axis=R@np.array(package.reference()['guide_rotor']['axis_assembly'])
        names={'guide_mount','traverse_nut','carriage','traverse_screw','traverse_rails','traverse_bearing_lower','traverse_bearing_upper'}
        for row in rows:
            if row['name'].startswith('right_') and row['name'][6:] in names:
                center=np.array(row['center_m']);row['center_m']=(center-2*axis*((center-guide)@axis)).tolist()
            if row['group'] in ('launcher','projectile'):
                row['center_m'][0]=(-1 if row['name'].startswith('left_') else 1)*(.2+widen+.1)*R[0,0]
        # Rebuild the connecting transmission envelope after moving its screw.
        nut=np.array(next(r['center_m'] for r in rows if r['name']=='right_traverse_nut'));drum=np.array(next(r['center_m'] for r in rows if r['name']=='right_drum'))
        A=drum+np.array([0.,.26,0.]);B=nut.copy();B[1]=.26;d=B-A;u=d/np.linalg.norm(d)
        belt=next(r for r in rows if r['name']=='right_traverse_belt_guard');belt['center_m']=((A+B)/2).tolist();belt['dimensions_m']=[float(np.linalg.norm(d))+.07,.04,.07];belt['rotation']=np.column_stack((u,[0.,1.,0.],np.cross(u,[0.,1.,0.]))).tolist()
    c['package']=a.package.derived(c['package'])
    c['provenance']['geometry']='N11 packaging candidate only; strap routing, structural load path, full clearance and fresh equilibrium unresolved'
    g=direct.geometry(route.Route(),8.);exit=R@(np.array([-.2-widen,0.,0.])+g['guide_exit'])
    if balance_body:
        screen=inspect(c,exit);mass=c['person']['mass_kg']+sum(r['mass_kg'] for r in c['package']['components'] if r['owner']=='person_harness')
        shift=(exit[2]-screen['payload_com_assembly_m'][2])*screen['payload_mass_excluding_deployed_rope_and_hook_kg']/mass
        c['person']['center_assembly_m'][2]+=float(shift)
        for row in c['package']['components']:
            if row['owner']=='person_harness':row['center_m'][2]+=float(shift)
    return c,exit


def inspect(c,exit):
    m,e,s,report=a.build(c);mm=m.mechanical;q=np.array(s.drive.q);person=np.array(c['person']['center_assembly_m']);half=np.array(c['person']['dimensions_m'])/2
    hits=[]
    for row in c['package']['components']:
        if row['owner']!='equipment':continue
        margin=separation(person,np.eye(3),half,np.array(row['center_m']),np.array(row['rotation']),np.array(row['dimensions_m'])/2)
        if margin<0:hits.append(dict(component=row['name'],projection_margin_m=margin))
    # Recover owned gravity first moment independently of elastic energy, then
    # remove the declared deployed rope and point projectile. Internal routed
    # rope is omitted too; this is an explicitly approximate necessary screen.
    zero=a.w.potential(replace(mm,gravity=(0.,0.,0.)),q)
    moment=np.array([zero-a.w.potential(replace(mm,gravity=tuple(axis)),q) for axis in np.eye(3)])
    points=a.w.kinematics(mm,q)[3]
    moment-=mm.hook_mass*points[-1]
    for i in range(mm.cells):
        h,_,_=a.w.reference_element(mm,q[6],i);moment-=mm.density*h*(points[i]+points[i+1])/2
    payload=mm.dry_mass+mm.person_mass+mm.density*(mm.total_length-q[6]);com=moment/payload;arm=exit-com
    single_moment=np.cross(arm,np.array([0.,payload*9.81,0.]));tilt=np.degrees(np.arctan2(np.linalg.norm(arm[[0,2]]),arm[1]))
    # The two mirrored exits can change their positive load shares to balance
    # lateral COM. This is a statics solution, not an enforced runtime split.
    halfspan=abs(exit[0]);left_fraction=(halfspan-com[0])/(2*halfspan);dual_pitch=abs(payload*9.81*(exit[2]-com[2]))
    return dict(equipment_kg=report['total_mass_kg']-c['person']['mass_kg'],body_proxy_intersections=hits,
        payload_mass_excluding_deployed_rope_and_hook_kg=payload,payload_com_assembly_m=com,left_named_exit_m=exit,
        single_vertical_line_unbalanced_moment_Nm=single_moment,rigid_assembly_required_tilt_deg=float(tilt),
        symmetric_two_exit_left_spatial_share=float(left_fraction),two_exit_unbalanced_pitch_Nm=float(dual_pitch),
        two_positive_vertical_tensions_possible=0<left_fraction<1,full_body_equilibrium_qualified=False,
        pending='Actual harness/contact/rest lengths; off-axis guide behavior; structure and connector masses; all equipment pair clearances; fresh equilibrium and dynamics')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh comparison required')
    args.output.mkdir();results={};baseline_mass=None
    for name,kw in [('current',{}),('reversed',dict(reverse=True)),('reversed_spaced_relocated',dict(reverse=True,widen=.06,relocate=True)),
        ('outboard_balanced_candidate',dict(reverse=True,widen=.10,relocate=True,outboard=True,balance_body=True)),
        ('outboard_disc_clearance_candidate',dict(reverse=True,widen=.12,relocate=True,outboard=True,balance_body=True))]:
        c,exit=candidate(**kw);r=inspect(c,exit);results[name]=r
        (args.output/(name+'-input.json')).write_text(artifact_json.dumps(c),encoding='utf-8')
        if baseline_mass is None:baseline_mass=r['equipment_kg']
        if name=='reversed':assert abs(r['equipment_kg']-baseline_mass)<1e-10
    # Arbitrary rotation of equipment is not applied to the person or invented
    # as a trajectory. Package construction must preserve coaxial directions.
    result=dict(scope=__doc__,candidates=results,source_manifest=package.a.source_manifest(),
        helper_sha256=hashlib.sha256(Path(package.__file__).read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        internal_rope_omission_mass_bound_kg=.003,approximate_screen=True,physical_or_dynamic_qualification=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(results,flush=True)


if __name__=='__main__':main()
