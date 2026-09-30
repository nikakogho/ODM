"""Inventoried candidate support members, reusing the Stage 9B-2 beam oracle.

Rigid joints and clamped existing-frame interfaces are explicit screening
boundaries, not proven joints or whole-device equilibrium. Material properties
are assumed input classes; stresses/deflections are demands, not safety ratings.
"""
from pathlib import Path
import argparse,hashlib
import numpy as np
from scripts import n11_geometry_screen as geometry,artifact_json
from simulation.src.odm_sim import stage09b2_static_yoke_hardware_3d as beam
from work import n11_eight_branch_mount as mount


def build(width=.02,wall=.002,*,rail_halfspan=.22,rear_offset=.18,package_widen=.16):
    if not np.isfinite(rail_halfspan) or rail_halfspan<.22 or not np.isfinite(rear_offset) or rear_offset<.18:raise ValueError('Frame rails cannot be inside the retained eyes')
    c,r=mount.build(eye_halfspan=.22,package_widen=package_widen);body=np.array(c['person']['center_assembly_m']);nodes={};members=[];loads={};fixed=[];connections=[];rail_nodes={}
    def node(name,point):nodes[name]=tuple(map(float,point));loads[name]=np.zeros(6)
    def member(name,a,b):members.append(beam.Member(name,rail_nodes.get(a,a),rail_nodes.get(b,b),'assumed rigid joint; interface design pending'))
    for side,sign in (('left',-1),('right',1)):
        branches=[x for x in r['branches'] if x['name'].startswith(side+'_')]
        for row in branches:
            node(row['name'],row['eye']);direction=(row['anchor']-row['eye'])/row['length'];loads[row['name']][:3]+=row['tension_N']*direction
            point=np.array(row['eye']).copy();point[0]=sign*rail_halfspan
            if row['name'].endswith('_back'):point[2]=body[2]-rear_offset
            if np.linalg.norm(point-row['eye'])>1e-12:
                rail_name=row['name']+'_rail';node(rail_name,point);rail_nodes[row['name']]=rail_name
                members.append(beam.Member(row['name']+'_standoff',row['name'],rail_name,'explicit eye offset; joint and eye detail pending'))
        for label,point in [('rear_top',[sign*rail_halfspan,.47,body[2]-rear_offset]),('front_top',[sign*rail_halfspan,.47,body[2]+.18]),('rear_at_front_upper',[sign*rail_halfspan,body[1]+.8,body[2]-rear_offset]),
                            ('rear_at_front_lower',[sign*rail_halfspan,body[1]+.2,body[2]-rear_offset]),('frame_interface',[sign*rail_halfspan,.47,-.24130774505123978])]:node(side+'_'+label,point)
        rear=['lower_back','rear_at_front_lower','upper_back','rear_at_front_upper','rear_top']
        for j,(a,b) in enumerate(zip(rear,rear[1:])):member(side+f'_rear_rail_{j}',side+'_'+a,side+'_'+b)
        member(side+'_front_rail',side+'_lower_front',side+'_upper_front');member(side+'_front_top_rail',side+'_upper_front',side+'_front_top')
        for label,a,b in [('upper_rung','upper_front','rear_at_front_upper'),('lower_rung','lower_front','rear_at_front_lower'),('front_interface','front_top','frame_interface'),
                          ('diagonal','lower_front','rear_at_front_upper'),('rear_interface','rear_top','frame_interface')]:member(side+'_'+label,side+'_'+a,side+'_'+b)
        fixed.extend((side+'_frame_interface',i) for i in range(6));connections.extend((side+'_front_interface',side+'_rear_interface'))
    # Rear-plane rungs and triangulation carry opposite lateral strap loads.
    # All intersections are explicit end nodes, not overlapping free members.
    member('rear_upper_crossbar','left_rear_at_front_upper','right_rear_at_front_upper')
    member('rear_lower_crossbar','left_lower_back','right_lower_back')
    member('rear_diagonal','left_lower_back','right_rear_at_front_upper')
    section=beam.square_hollow_section(width,wall,69e9,.33,2700.);inventory=[];hits=[]
    for row in members:
        a=np.array(nodes[row.start]);b=np.array(nodes[row.end]);length=np.linalg.norm(b-a);mass=length*section['mass_per_length_kg_m']
        # Consistent total weight/first moment; lumped half to each end for
        # this static beam screen. Exact beam distributed-load shape is absent.
        loads[row.start][1]-=mass*9.81/2;loads[row.end][1]-=mass*9.81/2
        inventory.append(dict(name=row.name,start_m=a,end_m=b,length_m=length,mass_kg=mass,outer_width_m=width,wall_m=wall))
        for part in c['package']['components']:
            if part['owner']!='equipment':continue
            hit=geometry.segment_box(a,b,part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2,inflation=width/np.sqrt(2))
            if hit is not None and hit['interior']:
                # Only the explicit interface member may terminate into the
                # intended existing crossbar. All other penetrations retained.
                intended=row.name in connections and part['name']=='frame_bar_front'
                hits.append(dict(member=row.name,component=part['name'],intended_connection=intended,**hit))
        hit=geometry.segment_box(a,b,body,np.eye(3),np.array(c['person']['dimensions_m'])/2,inflation=width/np.sqrt(2))
        if hit is not None and hit['interior']:hits.append(dict(member=row.name,component='body',intended_connection=False,**hit))
    results=[]
    for multiplier in (1.,3.):
        result=beam.beam_solve(nodes,tuple(members),{k:tuple(v*multiplier) for k,v in loads.items()},section,constrained_dofs=tuple(fixed))
        results.append(dict(load_multiplier=multiplier,**result))
    return dict(scope=__doc__,nodes=nodes,members=inventory,nodal_loads=loads,clamped_dofs=fixed,assumed_section=section,beam_results=results,rail_halfspan_m=rail_halfspan,rear_offset_m=rear_offset,package_widen_m=package_widen,
                added_member_mass_kg=sum(x['mass_kg'] for x in inventory),clearance_hits=hits,unintended_clearance_hits=[x for x in hits if not x['intended_connection']],
                existing_frame_and_connections_qualified=False,complete_inventory=False,missing_inventory=['joint hardware','strap eyes','guards','actual crossbar brackets'],
                dynamic_mount_qualified=False,body_pose_unchanged=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh structural comparison required')
    args.output.mkdir();rows={str(width):build(width) for width in (.02,.025)}
    result=dict(candidates=rows,sources={str(Path(x.__file__).name):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest() for x in (mount,geometry,beam)},
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    for width,r in rows.items():print(dict(width=width,added_mass=r['added_member_mass_kg'],unintended_hits=r['unintended_clearance_hits'],
        beam=[{k:b[k] for k in ('load_multiplier','maximum_displacement_m','maximum_von_mises_pa','maximum_free_dof_residual')} for b in r['beam_results']]),flush=True)


if __name__=='__main__':main()
