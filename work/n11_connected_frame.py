"""Connected replacement frame and outboard suspension, conditional core mount.

The four old bars are removed and four hollow beams added to the same elastic
network as the supports. Only ONE declared corner is connected to the carrier;
the other three corners are not independently clamped. The remaining core and
guide are still a rigid body. The single core-mount wrench is a demand for a
future physical connection, not an invented rated connection or mission pass.
"""
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json,n11_tube_inventory as tubes
from work import n11_coupled_static as coupled,n11_coupled_clearance as clearance,n11_frame_replacement_screen as replacement


def build(c,d,width,wall,corner,additional_pretension_N=0.,six_branch=False):
    if corner not in ('left_front','left_back','right_front','right_back'):raise ValueError('Named core interface required')
    if not np.isfinite(additional_pretension_N) or not 0<=additional_pretension_N<=100:raise ValueError('Bounded declared pretension redesign required')
    c=copy.deepcopy(c);d=copy.deepcopy(d);new=replacement.members(c,width,wall)
    c['package']['components']=[p for p in c['package']['components'] if not p['name'].startswith('frame_bar_')]
    for member in new:
        member['name']=member['name'].replace('frame_replacement_','light_frame_')
        c['package']['components'].extend(tubes.parts(member,c['package']['components'][0]))
    d['frame_members'].extend(new)
    root=next(m['start_m'] for m in d['frame_members'] if m['name']=='light_'+corner)
    d['root_positions_m']=[root];d['core_interface']=dict(corner=corner,position_m=root,
        status='Conditional rigid-core mount, stiffness sweep only; connection material/rating not supplied')
    d['pretension_redesign']=dict(additional_N=additional_pretension_N,
        recipe='Before solving, divide each original rest length by (1+additional_N/EA), retaining its EA. No post-solve rest-length fit.')
    for strap in c['straps']:
        EA=strap['stiffness_N_m']*strap['rest_m'];strap['rest_m']/=1+additional_pretension_N/EA;strap['stiffness_N_m']=EA/strap['rest_m']
    if six_branch:
        if len(c['straps'])!=8 or additional_pretension_N!=0. or corner!='left_front':raise ValueError('Six-branch candidate requires its declared eight-branch source and unretuned left-front design')
        # Fixed alternative derived from the recorded v1 left-front equilibrium,
        # not a dynamic rule that deletes an inconvenient branch during a run.
        keep=[0,1,2,3,5,6];d['strap_topology_redesign']=dict(retained_original_indices=keep,removed_original_indices=[4,7],
            scope='Six-branch comparison; original eight-branch all-taut failure remains retained')
        c['straps']=[c['straps'][j] for j in keep]
    c['provenance']['geometry']+='; old four frame bars replaced by explicit connected hollow beams; one declared core interface, not four independent clamps'
    coupled.design.heavy.refresh(c)
    return c,d


def run(source,output,preload_screen=False,six_branch=False):
    if output.exists():raise ValueError('Fresh connected-frame campaign required')
    c0=json.loads((source/'input.json').read_bytes());d0=json.loads((source/'design.json').read_bytes());detail=json.loads(coupled.route.DETAIL.read_bytes())
    files=[source/'input.json',source/'design.json',Path(__file__),Path(replacement.__file__),Path(coupled.__file__),Path(clearance.__file__),Path(tubes.__file__),coupled.route.DETAIL]
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};output.mkdir(parents=True);rows=[]
    cases=[(.05,'left_front',load) for load in (25.,50.,100.)] if preload_screen else [(w,corner,0.) for w,corner in ((.05,'left_front'),(.06,'left_front'),(.05,'left_back'),(.06,'left_back'))]
    if six_branch:
        if preload_screen:raise ValueError('Separate topology and pretension investigations')
        cases=[(.05,'left_front',0.)]
    for w,corner,preload in cases:
        c,d=build(c0,d0,w,.003,corner,preload,six_branch)
        # Same finite 1e5 interface profile already screened, now only at one
        # core mount. No claim that a physical joint supplies that stiffness.
        m=coupled.Model(c,d,detail,1e7,1e5);r=m.solve();cl=clearance.inspect(m,r['state']);r['checks']['deformed_clearance']=cl['passed'];r['passed']=all(r['checks'].values());r['clearance']=cl
        i=m.roots[0];u=r['state']['u'].reshape(-1,6)[i];wrench=-m.root_stiffness*u
        # Recover element-end elastic demands, without a yield/strength claim.
        endloads=[]
        for member in m.members:
            loads=member['local']@(member['T']@r['state']['u'][member['ids']])
            endloads.append(dict(name=member['spec']['name'],local_elastic_end_wrench=loads))
        r.update(scope=__doc__,core_interface_wrench=wrench,member_elastic_demands=endloads,
            root_translation_stiffness_N_m=1e7,root_rotation_stiffness_Nm_rad=1e5,
            physical_core_interface_qualified=False,actual_root_load_path_qualified=False,full_mission_qualified=False)
        name=f'{round(w*1000)}x3-{corner}'+(f'-preload{preload:g}' if preload_screen else '')+('-six' if six_branch else '');dest=output/name;dest.mkdir()
        for label,doc in (('input',c),('design',d),('summary',r)):(dest/(label+'.json')).write_text(artifact_json.dumps(doc),encoding='utf-8')
        row=dict(name=name,nominal_conditional_pass=r['passed'],checks=r['checks'],equipment_mass_kg=sum(p['mass_kg'] for p in c['package']['components']),
            maximum_displacement_m=r['maximum_node_displacement_m'],maximum_rotation_rad=r['maximum_node_rotation_rad'],
            minimum_strap_N=float(min(r['state']['tensions'])),maximum_strap_N=float(max(r['state']['tensions'])),
            core_force_N=float(np.linalg.norm(wrench[:3])),core_moment_Nm=float(np.linalg.norm(wrench[3:])),clearance_hits=cl['hits'],additional_pretension_N=preload)
        rows.append(row);print(row,flush=True)
    result=dict(scope=__doc__,cases=rows,source_hashes=before,sources_unchanged=before=={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        any_physical_core_interface_qualified=False,full_mission_admitted=False,
        limitations=['Remaining equipment and guide use the existing rigid-core reduction',
            'Only one finite-stiffness core interface, but its physical bracket/weld/fasteners and mass remain unresolved',
            'Ideal beam junctions, no local wall/joint deformation or strength certification',
            'Original or explicitly declared uniformly pre-shortened rest lengths; never refitted after the solve',
            'Static small-strain reference only; no new nonlinear release or launch mission'])
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--preload-screen',action='store_true');p.add_argument('--six-branch',action='store_true');x=p.parse_args();run(x.source,x.output,x.preload_screen,x.six_branch)
