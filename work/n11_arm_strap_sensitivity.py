"""One-pass arm-deflection sensitivity, not a coupled flexible equilibrium."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json


def evaluate(c,r,beam,scale='1.0'):
    offsets=[]
    for arm in beam['arms']:
        case=arm['cases'][scale];index=case['node_order'].index('eye')
        offsets.append((np.array(arm['nodes']['eye']),np.array(case['displacements'][6*index:6*index+3])))
    body=np.array(c['person']['center_assembly_m']);human=[(c['person']['mass_kg'],body)]+[(p['mass_kg'],np.array(p['center_m'])) for p in c['package']['components'] if p['owner']=='person_harness']
    mass=sum(m for m,p in human);com=sum(m*p for m,p in human)/mass;wrench=np.r_[mass*np.array(c['gravity_m_s2']),np.zeros(3)];branches=[]
    for j,s in enumerate(c['straps']):
        eye=np.array(s['chassis_assembly_m']);anchor=body+s['person_local_m'];matches=[delta for pos,delta in offsets if np.linalg.norm(pos-eye)<1e-10]
        if len(matches)!=1:raise ValueError('Exactly one owned eye displacement required')
        d=eye+matches[0]-anchor;length=np.linalg.norm(d);u=d/length
        T=max(0.,s['stiffness_N_m']*(length-s['rest_m']));F=T*u;wrench+=np.r_[F,np.cross(anchor-com,F)]
        branches.append(dict(index=j,original_tension_N=r['solution']['tensions_n'][j],one_pass_tension_N=T,eye_displacement_m=matches[0]))
    return dict(branches=branches,person_force_residual_N=wrench[:3],person_moment_residual_Nm=wrench[3:],
        maximum_tension_change_N=max(abs(b['one_pass_tension_N']-b['original_tension_N']) for b in branches),
        slack_branches=[b['index'] for b in branches if b['one_pass_tension_N']==0.],
        maximum_one_pass_tension_N=max(b['one_pass_tension_N'] for b in branches),
        equilibrium_or_failure_prediction=False)


def run(source,output):
    if output.exists():raise ValueError('Fresh sensitivity receipt required')
    result=dict(scope=__doc__,cases={},hardware_qualified=False);paths=[source/'summary.json',Path(__file__)]
    for row in json.loads((source/'summary.json').read_bytes())['rows']:
        folder=source/row['name'];files=[folder/(name+'.json') for name in ('input','summary','beam')];paths.extend(files)
        c,r,b=[json.loads(p.read_bytes()) for p in files]
        if b is None:continue
        result['cases'][row['name']]=evaluate(c,r,b)
    result['source_hashes']={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({name:{k:r[k] for k in ('maximum_tension_change_N','slack_branches','maximum_one_pass_tension_N')} for name,r in result['cases'].items()},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
