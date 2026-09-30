"""Current-inventory suspension candidate; no fitted-body or manufactured claim.

Eight tension-only point straps, explicitly inventoried rigid frame material,
and an overhead equivalent cable pickup. The old internal rope route is NOT
silently qualified by relocating that equivalent pickup. No person relocation.
"""
import argparse, copy, hashlib, json
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import n04_model as a, n11_tube_inventory as tubes, n11_geometry_screen as geom, artifact_json
from scripts import n11_segment_clearance as segments
from simulation.src.odm_sim.stage09b1_routed_static_harness_3d import minimum_energy_nonnegative_wrench_solution
from work.n11_body_package_screen import separation

SOURCE = Path('work/n10-relocated-mission-input-v1/launch-config.json')


def refresh(c):
    c['package'] = a.package.derived(c['package'])
    c['inventory_reduction']['package_digest'] = a.restart.digest(c['package'])


def payload(c):
    """Exact input-owner first moment, excluding deployed active rope/hook.

    Wound rope is axisymmetric about the named drum in this reduced model.
    The vertical deployed span has no moment about its pickup line.
    """
    rows = c['package']['components']; side = c['active_side']
    masses = [(c['person']['mass_kg'], np.array(c['person']['center_assembly_m']))]
    for r in rows:
        if r['name'] in (side+'_rope', side+'_projectile'): continue
        masses.append((r['mass_kg'], np.array(r['center_m'])))
    drum = next(r for r in rows if r['name']==side+'_drum')
    masses.append((c['cable']['density_kg_m']*(c['cable']['total_length_m']-c['cable']['initial_length_m']), np.array(drum['center_m'])))
    mass = sum(x[0] for x in masses)
    return mass, sum(m*p for m,p in masses)/mass


def build(source=None, halfspan=.32, width=.03, wall=.002):
    if not np.isfinite([halfspan,width,wall]).all() or not .26 <= halfspan <= .5 or not 0 < wall < width/2: raise ValueError('Declared positive bounded frame geometry required')
    original = copy.deepcopy(source if source is not None else json.loads(SOURCE.read_bytes())['input'])
    c = copy.deepcopy(original); body = np.array(c['person']['center_assembly_m'])
    nodes = {}; members = []; branches = []; intended = {}
    def node(name,p): nodes[name]=np.array(p,dtype=float)
    def member(name,start,end,connections=()):
        members.append((name,start,end)); intended[name]=connections
    # Both front/rear rails are outside the body, with top connections above it.
    for side,sign in (('left',-1),('right',1)):
        for face,z in (('front',body[2]+.20),('back',body[2]-.20)):
            for level,y in (('lower',body[1]),('upper',body[1]+.55),('interface',.47),('top',.85)):
                node(f'{side}_{face}_{level}',[sign*halfspan,y,z])
            for l,r in (('lower','upper'),('upper','interface'),('interface','top')):
                member(f'{side}_{face}_{l}_{r}',f'{side}_{face}_{l}',f'{side}_{face}_{r}')
            for level,ay in (('lower',-.35),('upper',.20)):
                anchor=body+np.array([sign*.20,ay,(.08 if face=='front' else -.08)])
                branches.append(dict(name=f'{side}_{face}_{level}',anchor=anchor,eye=nodes[f'{side}_{face}_{level}']))
        for level in ('lower','top'):
            member(f'{side}_{level}_rung',f'{side}_front_{level}',f'{side}_back_{level}')
        fraction=(.47-nodes[f'{side}_front_lower'][1])/(.85-nodes[f'{side}_front_lower'][1])
        junction=nodes[f'{side}_front_lower']+fraction*(nodes[f'{side}_back_top']-nodes[f'{side}_front_lower'])
        node(f'{side}_diagonal_interface',junction)
        member(f'{side}_diagonal_lower',f'{side}_front_lower',f'{side}_diagonal_interface')
        member(f'{side}_diagonal_upper',f'{side}_diagonal_interface',f'{side}_back_top')
        bar=next(r for r in c['package']['components'] if r['name']==f'frame_bar_{side}')
        target=np.array(bar['center_m']); target[2]=-.24130774505123978
        node(f'{side}_existing_interface',target)
        member(f'{side}_front_connection',f'{side}_front_interface',f'{side}_existing_interface',
               (f'frame_bar_{side}','frame_bar_back'))
        member(f'{side}_back_connection',f'{side}_back_interface',f'{side}_diagonal_interface')
        member(f'{side}_diagonal_connection',f'{side}_diagonal_interface',f'{side}_existing_interface',
               (f'frame_bar_{side}','frame_bar_back'))
    for face in ('front','back'):
        member(f'{face}_top_rung',f'left_{face}_top',f'right_{face}_top')
    member('back_lower_rung','left_back_lower','right_back_lower')
    member('back_diagonal','left_back_lower','right_back_top')
    template=c['package']['components'][0]
    def material(name,p,q):
        mass=float(np.linalg.norm(q-p)*2700.*(width**2-(width-2*wall)**2))
        record=dict(name='current_'+name,start_m=p,end_m=q,outer_width_m=width,wall_m=wall,mass_kg=mass)
        return record,tubes.parts(record,template)
    records=[]
    for name,start,end in members:
        rec,rows=material(name,nodes[start],nodes[end]); records.append(rec); c['package']['components'].extend(rows)
    base_components=copy.deepcopy(c['package']['components'])
    # Solve the mass-dependent pickup x/z, including its own support material.
    _,center=payload(c); pickup=np.array([center[0],.85,center[2]])
    for iteration in range(30):
        c['package']['components']=copy.deepcopy(base_components); extra=[]
        for side in ('left','right'):
            for face in ('front','back'):
                rec,rows=material(f'pickup_{side}_{face}',nodes[f'{side}_{face}_top'],pickup)
                extra.append(rec);c['package']['components'].extend(rows)
        eye=copy.deepcopy(template); eye.update(name='current_pickup_allowance',group='suspension_pickup',owner='equipment',
            mass_kg=.5,center_m=pickup.tolist(),dimensions_m=[.06,.06,.06],rotation=np.eye(3).tolist(),
            shape='uniform_box_proxy',mass_basis='assumed-allocation',price=None,price_status='unquoted',
            source='Provisional overhead equivalent redirect/eye allocation; actual rope path, sheave and rated attachment unresolved')
        c['package']['components'].append(eye)
        mass,center=payload(c); new=np.array([center[0],.85,center[2]])
        if np.linalg.norm(new-pickup)<1e-12: break
        pickup=new
    else: raise ValueError('Pickup mass fixed point failed')
    records.extend(extra); c['outlet_assembly_m']=pickup.tolist(); refresh(c)
    model,_,state,info=a.build(c,backend='reference'); mm=model.mechanical
    person_com=np.array(state.drive.q[mm.size-8:mm.size-5]); EA=100000.
    columns=[]; stiffness=[]
    for b in branches:
        delta=b['eye']-b['anchor']; length=float(np.linalg.norm(delta)); u=delta/length
        columns.append(tuple(np.r_[u,np.cross(b['anchor']-person_com,u)])); stiffness.append(EA/length); b['length_m']=length
    solution=minimum_energy_nonnegative_wrench_solution(tuple(columns),tuple(stiffness),(0.,mm.person_mass*9.81,0.,0.,0.,0.))
    c['straps']=[]
    for b,tension in zip(branches,solution['tensions_n']):
        rest=float(b['length_m']/(1+tension/EA)); b['tension_N']=float(tension)
        c['straps'].append(dict(chassis_assembly_m=b['eye'].tolist(),person_local_m=(b['anchor']-body).tolist(),
            rest_m=rest,stiffness_N_m=EA/rest,damping_N_s_m=100.))
    c['gravity_m_s2']=[0.,-9.81,0.]
    c['cable']['initial_stretch']=1+(mass+.5*c['cable']['density_kg_m']*c['cable']['initial_length_m'])*9.81/c['cable']['ea_N']
    c['provenance']['geometry']+='; new current-inventory overhead suspension, explicit untrimmed member material; not old balanced-body layout'
    c['provenance']['person']='Unmoved rigid box plus existing harness mass; eight point straps on side surfaces, no skin/contact fit model'
    c['package']['limitations'].append('Overhead frame: assumed rigid joints and untrimmed material; 0.5 kg pickup allowance, actual route and fittings unresolved')
    refresh(c)
    hits=[]
    def screen(name,p,q,radius,allowed=(),check_body=True):
        for part in original['package']['components']:
            if part['owner']!='equipment' or part['group']=='pneumatic_gas':continue
            h=geom.segment_box(p,q,part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2,inflation=radius)
            if h and h['interior'] and part['name'] not in allowed: hits.append(dict(member=name,component=part['name'],**h))
        if check_body:
            h=geom.segment_box(p,q,body,np.eye(3),np.array(c['person']['dimensions_m'])/2,inflation=radius)
            if h and h['interior']: hits.append(dict(member=name,component='body',**h))
    for rec in records:
        screen(rec['name'],rec['start_m'],rec['end_m'],width/np.sqrt(2),intended.get(rec['name'].removeprefix('current_'),()))
    for b in branches:
        screen(b['name'],b['anchor'],b['eye'],.005,check_body=False)
        screen(b['name'],b['anchor'],b['eye'],0.,allowed=tuple(p['name'] for p in original['package']['components']))
    nonincident=[]
    paths=[(r['name'],r['start_m'],r['end_m'],width/np.sqrt(2)) for r in records]
    paths += [(b['name'],b['anchor'],b['eye'],.005) for b in branches]
    for i,(name,p,q,radius) in enumerate(paths):
        for other,u,v,rad in paths[i+1:]:
            if any(np.linalg.norm(x-y)<1e-10 for x in (p,q) for y in (u,v)):continue
            near=segments.closest(p,q,u,v)
            if near['distance_m'] < radius+rad:
                nonincident.append(dict(first=name,second=other,required_m=radius+rad,**near))
    body_hits=[]
    for p in c['package']['components']:
        if p['owner']!='equipment' or p['group']=='pneumatic_gas':continue
        sep=separation(body,np.eye(3),np.array(c['person']['dimensions_m'])/2,np.array(p['center_m']),np.array(p['rotation']),np.array(p['dimensions_m'])/2)
        if sep < -1e-9:body_hits.append(dict(component=p['name'],margin_m=sep))
    model,env,state,info=a.build(c,backend='reference'); n=model.mechanical.size
    q=np.array(state.drive.q);v=np.array(state.drive.v)
    M,mob,G,free,target=a.h.system(model,state.drive,env,())
    # Only world anchor plus the ideal spool brake. No carrier/person guides.
    fixed=(7,8,9); C=np.column_stack((G[:,1],np.eye(n)[:,fixed])); response=np.linalg.solve(M,C)
    loads=np.linalg.solve(C.T@response,np.r_[target[1],np.zeros(3)]-C.T@free)
    acceleration=free+response@loads
    body_indices=[*range(6),*range(n-8,n-2)]
    force=sum((s.evaluate(model.mechanical,q,v)[0] for s in env.springs),start=np.zeros(n))
    person_residual=force[n-8:n-2]+np.r_[model.mechanical.person_mass*np.array(model.mechanical.gravity),np.zeros(3)]
    checks=dict(person_unmoved=c['person']==original['person'],old_components_preserved=c['package']['components'][:len(original['package']['components'])]==original['package']['components'],
        positive_straps=min(solution['tensions_n'])>0,person_wrench=max(abs(person_residual))<1e-7,
        free_body_acceleration=max(abs(acceleration[body_indices]))<1e-6,
        brake_capacity=abs(loads[0])<145.,member_and_strap_clearance=not hits,body_clearance=not body_hits,
        nonincident_member_strap_clearance=not nonincident)
    result=dict(scope=__doc__,checks=checks,passed=all(checks.values()),frame_members=records,branches=branches,
        strap_wrench_solution=solution,clearance_hits=hits,body_hits=body_hits,nonincident_hits=nonincident,model_report=info,
        added_mass_kg=info['total_mass_kg']-(a.build(original,backend='reference')[3]['total_mass_kg']),
        pickup_assembly_m=pickup,payload_com_assembly_m=center,brake_reaction_Nm=float(loads[0]),
        anchor_reaction_N=loads[1:],free_body_acceleration=acceleration[body_indices],person_wrench_residual=person_residual,
        fixed_coordinates=list(fixed),member_section_assumptions=dict(width_m=width,wall_m=wall,density_kg_m3=2700.),
        hardware_qualified=False,full_mission_qualified=False,
        remaining=['actual rope redirect and guide route','joint/eye/fastener inventory and structure, incident member trimming','strap routing thickness near body and fitted-body contact','finite clutch/air joins','launch-to-hold transfer','dynamic clearance and stability'])
    return c,result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--halfspan',type=float,default=.32);x=p.parse_args()
    if x.output.exists():raise ValueError('Fresh output required')
    before=a.source_manifest(); c,r=build(halfspan=x.halfspan)
    r.update(source_manifest=before,sources_unchanged=before==a.source_manifest(),input_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        helper_hashes={str(Path(m.__file__).resolve()):hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in (tubes,geom,segments)},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    x.output.mkdir(parents=True)
    for name,value in (('input',c),('summary',r)):(x.output/(name+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
    print({k:r[k] for k in ('checks','added_mass_kg','pickup_assembly_m','brake_reaction_Nm','free_body_acceleration','clearance_hits')},flush=True)


if __name__=='__main__':main()
