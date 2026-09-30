"""Bounded alternatives to the overhead cage, not a manufactured harness design.

Retain the current equipment and equivalent outlet; explicitly translate the
person/harness and permit a tilted suspended pose. Add four short, owned
outboard eye supports to the existing upper frame instead of a full cage.
Gravity is expressed in assembly-oriented coordinates; no shaft-axis remap.
"""
import argparse,copy,hashlib,json,itertools,math
from pathlib import Path
import numpy as np
from scripts import n04_model as a,n11_tube_inventory as tubes,n11_geometry_screen as geometry,n11_segment_clearance as segments,artifact_json
from work import n11_current_suspension as heavy
from work.n11_body_package_screen import separation
from simulation.src.odm_sim.stage09b1_routed_static_harness_3d import minimum_energy_nonnegative_wrench_solution,Stage09B1Error


def build(halfspan=.50,shift=(0.,0.,-.10),verify=False):
    if not .36<=halfspan<=.65 or np.shape(shift)!=(3,) or not np.isfinite(shift).all():raise ValueError('Bounded span and finite 3D body shift required')
    old=json.loads(heavy.SOURCE.read_bytes())['input'];c=copy.deepcopy(old);shift=np.array(shift);body=np.array(old['person']['center_assembly_m'])+shift
    c['person']['center_assembly_m']=body.tolist()
    for p in c['package']['components']:
        if p['owner']=='person_harness':p['center_m']=(np.array(p['center_m'])+shift).tolist()
    nodes={};members=[];branches=[];template=old['package']['components'][0];width=.025;wall=.002
    for side,sign in (('left',-1),('right',1)):
        for face,z in (('front',.24130774505123978),('back',-.24130774505123978)):
            start=np.array([sign*.2913077450512398,.47,z]);end=np.array([sign*halfspan,.47,z]);name=f'{side}_{face}'
            mass=float(np.linalg.norm(end-start)*2700.*(width**2-(width-2*wall)**2))
            member=dict(name='light_'+name,start_m=start,end_m=end,outer_width_m=width,wall_m=wall,mass_kg=mass)
            members.append(member);c['package']['components'].extend(tubes.parts(member,template));nodes[name]=end
            eye=copy.deepcopy(template);eye.update(name='light_'+name+'_eye',group='harness_eye',owner='equipment',
                mass_kg=.025,center_m=end.tolist(),dimensions_m=[.02,.025,.025],rotation=np.eye(3).tolist(),
                shape='uniform_box_proxy',mass_basis='assumed-allocation',price=None,price_status='unquoted',source='25 g unquoted eye/fastener allocation; joint, strength and local geometry unresolved')
            c['package']['components'].append(eye)
            for level,ay in (('lower',-.35),('upper',.20)):
                anchor=body+np.array([sign*.20,ay,.08 if face=='front' else -.08])
                branches.append(dict(name=name+'_'+level,eye=end,anchor=anchor))
    heavy.refresh(c);mass,com=heavy.payload(c);outlet=np.array(c['outlet_assembly_m']);arm=outlet-com;up=arm/np.linalg.norm(arm)
    tilt=math.degrees(math.acos(float(np.clip(up[1],-1,1))))
    human=[(c['person']['mass_kg'],body)]+[(p['mass_kg'],np.array(p['center_m'])) for p in c['package']['components'] if p['owner']=='person_harness']
    humanmass=sum(m for m,p in human);humancom=sum(m*p for m,p in human)/humanmass;columns=[];stiffness=[];EA=100000.
    for b in branches:
        delta=b['eye']-b['anchor'];length=float(np.linalg.norm(delta));u=delta/length;b['length_m']=length
        columns.append(tuple(np.r_[u,np.cross(b['anchor']-humancom,u)]));stiffness.append(EA/length)
    solution=None;error=None
    try:solution=minimum_energy_nonnegative_wrench_solution(tuple(columns),tuple(stiffness),tuple(np.r_[humanmass*9.81*up,np.zeros(3)]))
    except Stage09B1Error as e:error=str(e)
    c['gravity_m_s2']=(-9.81*up).tolist();c['cable']['direction']=up.tolist()
    c['cable']['initial_stretch']=1+(mass+.5*c['cable']['density_kg_m']*c['cable']['initial_length_m'])*9.81/c['cable']['ea_N']
    if solution is not None:
        c['straps']=[]
        for b,t in zip(branches,solution['tensions_n']):
            rest=float(b['length_m']/(1+t/EA));b['tension_N']=float(t)
            c['straps'].append(dict(chassis_assembly_m=b['eye'].tolist(),person_local_m=(b['anchor']-body).tolist(),rest_m=rest,stiffness_N_m=EA/rest,damping_N_s_m=100.))
    c['provenance']['geometry']+='; explicit body shift and tilted suspension; four new outboard tube eye supports, existing hardware unchanged'
    c['provenance']['person']='Rigid person/harness translated together; eight side-surface point straps; no contact/fit/comfort claim'
    c['package']['limitations'].append('Tilted suspension candidate: unquoted outboard eye supports; incident tube ends, joints, actual cable/groove and body fit unresolved')
    heavy.refresh(c);hits=[];body_margins=[]
    for p in c['package']['components']:
        if p['owner']!='equipment' or p['group']=='pneumatic_gas':continue
        margin=separation(body,np.eye(3),np.array(c['person']['dimensions_m'])/2,np.array(p['center_m']),np.array(p['rotation']),np.array(p['dimensions_m'])/2)
        body_margins.append(dict(component=p['name'],margin_m=margin))
    def line(name,start,end,radius,allowed=(),body_check=True):
        for p in old['package']['components']:
            if p['owner']!='equipment' or p['group']=='pneumatic_gas' or p['name'] in allowed:continue
            hit=geometry.segment_box(start,end,p['center_m'],p['rotation'],np.array(p['dimensions_m'])/2,inflation=radius)
            if hit and hit['interior']:hits.append(dict(path=name,component=p['name']))
        if body_check:
            hit=geometry.segment_box(start,end,body,np.eye(3),np.array(c['person']['dimensions_m'])/2,inflation=radius)
            if hit and hit['interior']:hits.append(dict(path=name,component='body'))
    for b in branches:
        line(b['name'],b['anchor'],b['eye'],.005,body_check=False)
        hit=geometry.segment_box(b['anchor'],b['eye'],body,np.eye(3),np.array(c['person']['dimensions_m'])/2)
        if hit and hit['interior']:hits.append(dict(path=b['name'],component='body'))
    for m in members:
        side='left' if '_left_' in m['name'] else 'right';face='front' if '_front' in m['name'] else 'back'
        line(m['name'],m['start_m'],m['end_m'],width/np.sqrt(2),(f'frame_bar_{side}',f'frame_bar_{face}'))
    # This is only the equivalent external span, not detailed sheave contact.
    line('equivalent_external_span',outlet+up*.06,outlet+up*8,c['package']['drum']['rope_diameter_m']/2,('left_guide_block',))
    paths=[(m['name'],m['start_m'],m['end_m'],width/np.sqrt(2)) for m in members]+[(b['name'],b['anchor'],b['eye'],.005) for b in branches]
    for j,(name,p,q,r) in enumerate(paths):
        for other,u,v,rr in paths[j+1:]:
            if any(np.linalg.norm(x-y)<1e-10 for x in (p,q) for y in (u,v)):continue
            if segments.closest(p,q,u,v)['distance_m']<r+rr:hits.append(dict(path=name,component=other))
    checks=dict(wrench_solution=solution is not None and solution['residual_6d_norm']<1e-7,
        all_straps_taut=solution is not None and min(solution['tensions_n'])>1.,
        provisional_strap_load_screen=solution is not None and max(solution['tensions_n'])<1000.,
        nominal_body_margin=min(p['margin_m'] for p in body_margins)>=.03,
        path_clearance=not hits)
    r=dict(scope=__doc__,halfspan_m=halfspan,body_shift_m=shift,tilt_from_upright_deg=tilt,gravity_direction_in_assembly=-up,
        added_mass_kg=sum(m['mass_kg'] for m in members)+.1,equipment_mass_kg=sum(p['mass_kg'] for p in c['package']['components']),
        frame_members=members,branches=branches,checks=checks,passed=all(checks.values()),wrench_error=error,solution=solution,
        body_margins=body_margins,clearance_hits=hits,payload_com_assembly_m=com,
        design_screens_not_ratings=dict(body_projection_margin_m=.03,branch_tension_limit_N=1000.,minimum_branch_tension_N=1.),
        actual_guide_contact_qualified=False,full_mission_qualified=False,hardware_qualified=False)
    if verify and r['passed']:
        model,env,state,info=a.build(c,backend='reference');n=model.mechanical.size
        M,_,G,free,target=a.h.system(model,state.drive,env,());C=np.column_stack((G[:,1],np.eye(n)[:,[7,8,9]]));response=np.linalg.solve(M,C)
        load=np.linalg.solve(C.T@response,np.r_[target[1],np.zeros(3)]-C.T@free);acc=free+response@load;ids=[*range(6),*range(n-8,n-2)]
        r.update(model_report=info,brake_reaction_Nm=float(load[0]),body_acceleration=acc[ids])
        checks.update(actual_runtime_balance=max(abs(acc[ids]))<1e-6,ideal_brake_capacity=abs(load[0])<145.)
        r['passed']=all(checks.values())
    return c,r


def run(output):
    if output.exists():raise ValueError('Fresh alternative search required')
    output.mkdir(parents=True);rows=[];survivors=[]
    for width,z,x,y in itertools.product((.40,.45,.50,.55),(-.05,-.10,-.15,-.20),(-.08,0.,.08),(0.,-.15)):
        c,r=build(width,(x,y,z));rows.append(r)
        if r['passed']:survivors.append((r['added_mass_kg'],r['tilt_from_upright_deg'],width,x,y,z))
    selected=None
    if survivors:
        _,_,width,x,y,z=min(survivors);c,selected=build(width,(x,y,z),verify=True)
        dest=output/'selected';dest.mkdir()
        for name,value in (('input',c),('summary',selected)):(dest/(name+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
    result=dict(scope=__doc__,candidates=rows,count=len(rows),nominal_survivors=len(survivors),selected=selected,
        full_mission_qualified=False,source_manifest=a.source_manifest(),
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (heavy.SOURCE,Path(__file__),Path(heavy.__file__),Path(tubes.__file__),Path(geometry.__file__),Path(segments.__file__),Path('work/n11_body_package_screen.py'),Path('simulation/src/odm_sim/stage09b1_routed_static_harness_3d.py'))})
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(count=len(rows),survivors=len(survivors),failed_checks={key:sum(not r['checks'][key] for r in rows) for key in rows[0]['checks']},
        selected=None if selected is None else {k:selected[k] for k in ('halfspan_m','body_shift_m','tilt_from_upright_deg','added_mass_kg','checks')}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.output)
