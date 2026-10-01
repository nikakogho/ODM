"""Linear outboard-arm screen; root reactions are loads owed to the old frame.

Four independent clamped-root L-members. The clamps represent old-frame
interfaces, NOT fictitious supports allowed in the free-body dynamics. Root
moments are reported, not required to vanish or hidden as a qualified joint.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json
from simulation.src.odm_sim import stage09b2_static_yoke_hardware_3d as beam


def assess(c,r,design):
    g=np.array(c['gravity_m_s2']);arms=[]
    for member in design['frame_members']:
        if member['name'].endswith('_drop'):continue
        drop=next(m for m in design['frame_members'] if m['name']==member['name']+'_drop')
        A,B,C=map(np.array,(member['start_m'],member['end_m'],drop['end_m']))
        nodes=dict(root=tuple(A),elbow=tuple(B),eye=tuple(C));loads={k:np.zeros(6) for k in nodes}
        loads['root'][:3]+=.5*member['mass_kg']*g;loads['elbow'][:3]+=.5*(member['mass_kg']+drop['mass_kg'])*g
        loads['eye'][:3]+=(.5*drop['mass_kg']+.025)*g
        matching=[b for b in r['branches'] if np.linalg.norm(np.array(b['eye'])-C)<1e-10]
        if len(matching)!=2:raise ValueError('Exactly two actual branches per eye required')
        for b in matching:loads['eye'][:3]+=b['tension_N']*(np.array(b['anchor'])-C)/b['length_m']
        force=sum(v[:3] for v in loads.values());moment=sum(np.cross(np.array(nodes[k])-A,v[:3])+v[3:] for k,v in loads.items())
        members=(beam.Member('arm','root','elbow','assumed rigid junction'),beam.Member('drop','elbow','eye','assumed rigid junction'))
        section=beam.square_hollow_section(member['outer_width_m'],member['wall_m'],69e9,.33,2700.)
        cases={}
        for scale in (1.,3.):
            case=beam.beam_solve(nodes,members,{k:tuple(v*scale) for k,v in loads.items()},section,constrained_dofs=tuple(('root',j) for j in range(6)))
            # Independent summed force/moment check against the solver's global reactions.
            global_moment=moment+np.cross(A,force)
            case['force_resultant_error_N']=abs(case['support_force_resultant_n']-scale*np.linalg.norm(force))
            case['moment_resultant_error_Nm']=abs(case['support_moment_resultant_n_m']-scale*np.linalg.norm(global_moment))
            cases[str(scale)]=case
        arms.append(dict(name=member['name'],nodes=nodes,loads=loads,force_into_old_frame_N=force,moment_into_old_frame_at_root_Nm=moment,cases=cases))
    checks=dict(residuals=all(q['maximum_free_dof_residual']<1e-7 for arm in arms for q in arm['cases'].values()),
        resultant_crosscheck=all(max(q['force_resultant_error_N'],q['moment_resultant_error_Nm'])<1e-7 for arm in arms for q in arm['cases'].values()))
    return dict(scope=__doc__,arms=arms,checks=checks,calculation_passed=all(checks.values()),
        maxima={scale:{key:max(arm['cases'][scale][key] for arm in arms) for key in ('maximum_von_mises_pa','maximum_displacement_m')} for scale in ('1.0','3.0')},
        complete_frame_qualified=False,material_or_joint_rating=False,hardware_qualified=False,
        assumptions=['69 GPa modulus, Poisson 0.33, 2700 kg/m3; not a measured material',
            'Linear rigid joints, uniform untrimmed tubes; clamps stand for unresolved old-frame attachments',
            '3x proportional force/gravity is a screening coordinate, not a complete dynamic load envelope',
            'Member gravity split equally between ends; no coupled flexible-body equilibrium or body fit'])


def run(source,design,output):
    if output.exists():raise ValueError('Fresh arm screen required')
    c=json.loads((source/'input.json').read_bytes());r=json.loads((source/'summary.json').read_bytes())
    if not r['passed']:raise ValueError('Passing static tangent input required')
    result=assess(c,r,json.loads((design/'summary.json').read_bytes()))
    result['source_hashes']={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',source/'summary.json',design/'summary.json',Path(__file__),Path(beam.__file__))}
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('calculation_passed','maxima')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.design,x.output)
