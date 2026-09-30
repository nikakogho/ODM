"""Member-only load screen for current overhead suspension; joints not rated.

The sole fixed beam node is the cable pickup. Its reaction moment is checked
against zero, so a hidden clamp couple cannot make an unbalanced frame pass.
Old carrier gravity enters via two explicit existing-frame interfaces, with
equal force/moment allocation, an assumption not a qualified old-frame model.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json
from work import n11_current_suspension as design
from simulation.src.odm_sim import stage09b2_static_yoke_hardware_3d as beam


def run(source,output):
    if output.exists():raise ValueError('Fresh beam screen required')
    c=json.loads((source/'input.json').read_bytes());r=json.loads((source/'summary.json').read_bytes())
    if not r['passed']:raise ValueError('Passing suspension geometry required')
    nodes={};loads={};members=[];index={}
    def node(p):
        key=tuple(np.round(p,11))
        if key not in index:
            name=f'n{len(nodes)}';index[key]=name;nodes[name]=tuple(p);loads[name]=np.zeros(6)
        return index[key]
    pickup=node(r['pickup_assembly_m'])
    for member in r['frame_members']:
        start=node(member['start_m']);end=node(member['end_m'])
        members.append(beam.Member(member['name'],start,end,'Assumed rigid junction; untrimmed material'))
        for name in (start,end):loads[name][1]-=member['mass_kg']*9.81/2
    loads[pickup][1]-=.5*9.81
    for b in r['branches']:
        p=np.array(b['eye']);u=(np.array(b['anchor'])-p)/b['length_m'];loads[node(p)][:3]+=b['tension_N']*u
    original=json.loads(design.SOURCE.read_bytes())['input'];old_mass,old_com=design.payload(original)
    person=[(original['person']['mass_kg'],np.array(original['person']['center_assembly_m']))]
    person += [(p['mass_kg'],np.array(p['center_m'])) for p in original['package']['components'] if p['owner']=='person_harness']
    mass=old_mass-sum(m for m,p in person);com=(old_mass*old_com-sum(m*p for m,p in person))/mass
    for side in ('left','right'):
        bar=next(p for p in original['package']['components'] if p['name']==f'frame_bar_{side}')
        p=np.array(bar['center_m']);p[2]=-.24130774505123978
        name=node(p);F=np.array([0.,-mass*9.81/2,0.]);loads[name][:3]+=F;loads[name][3:]+=np.cross(com-p,F)
    net_force=sum(v[:3] for v in loads.values());net_moment=sum(np.cross(np.array(nodes[k])-np.array(nodes[pickup]),v[:3])+v[3:] for k,v in loads.items())
    section=r['member_section_assumptions'];section=beam.square_hollow_section(section['width_m'],section['wall_m'],69e9,.33,section['density_kg_m3'])
    cases={}
    for scale in (1.,3.):
        solved=beam.beam_solve(nodes,tuple(members),{k:tuple(v*scale) for k,v in loads.items()},section,
                               constrained_dofs=tuple((pickup,j) for j in range(6)))
        cases[str(scale)]=solved
    result=dict(scope=__doc__,cases=cases,applied_force_N=net_force,applied_moment_about_pickup_Nm=net_moment,
        no_hidden_clamp_couple=max(abs(net_moment))<1e-6,only_pickup_fixed=True,old_carrier_interface_mass_kg=mass,
        finite_material_or_joint_rating=False,complete_frame_qualified=False,
        assumptions=['69 GPa elastic modulus, Poisson 0.33, density 2700 kg/m3; not measured material','Ideal rigid joints and untrimmed uniform tubes','Consistent end-lumped member gravity','Old carrier weight and moment split equally between two interfaces','3x proportional load is one screen, not a complete load envelope'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',source/'summary.json',design.SOURCE,Path(__file__),Path(design.__file__),Path(beam.__file__))})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(no_hidden_clamp_couple=result['no_hidden_clamp_couple'],moment_Nm=net_moment,cases={k:{n:v[n] for n in ('maximum_von_mises_pa','maximum_displacement_m','maximum_free_dof_residual')} for k,v in cases.items()}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
