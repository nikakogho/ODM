"""Compare cable meshes at common material labels, not node indices."""
import argparse,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_winding as w


def sample(m,q,v,labels):
    q=np.asarray(q);v=np.asarray(v);w.validate(m,q,v);labels=np.asarray(labels)
    start=m.total_length-q[6]
    if labels.ndim!=1 or not np.all(np.isfinite(labels)) or np.min(labels)<start-1e-12 or np.max(labels)>m.total_length+1e-12:raise ValueError('Common labels must lie in deployed material')
    points=w.kinematics(m,q)[3];maps=w.kinematics(m,q)[4];x=[];velocity=[];tension=[];h=q[6]/m.cells
    for label in labels:
        xi=np.clip((label-start)/q[6],0.,1.);index=min(m.cells-1,int(xi*m.cells));z=xi*m.cells-index
        edge=points[index+1]-points[index];mapping=(1-z)*maps[index]+z*maps[index+1];mapping[:,6]+=(1-xi)*edge/h
        x.append((1-z)*points[index]+z*points[index+1]);velocity.append(mapping@v);tension.append(m.ea*max(0.,np.linalg.norm(edge)/h-1))
    return np.array(x),np.array(velocity),np.array(tension)


def compare(rows):
    if len(rows)!=2:raise ValueError('Two complete runs required')
    for r in rows:
        if not r.get('completed_horizon') or not r.get('source_unchanged'):raise ValueError('Completed source-frozen runs required')
    if rows[0]['source_manifest']!=rows[1]['source_manifest']:raise ValueError('Matching solver sources required for mesh comparison')
    configs=[dict(r['model']['mechanical']) for r in rows];counts=[p.pop('cells') for p in configs]
    if configs[0]!=configs[1] or counts[0]==counts[1]:raise ValueError('Only mesh count may differ in mechanical parameters')
    for key in ('controller_parameters','controller_period','receiver','adaptive_tolerances','adaptive','dt_scale'):
        if rows[0][key]!=rows[1][key]:raise ValueError('Matching controller, receiver and solver parameters required')
    environments=[{k:v for k,v in row['environment'].items() if k!='mechanical'} for row in rows]
    if environments[0]!=environments[1] or rows[0]['model']['electrical']!=rows[1]['model']['electrical']:raise ValueError('Matching environment and electrical model required')
    models=[w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in r['model']['mechanical'].items()}) for r in rows]
    states=[r['final_state']['hybrid']['drive'] for r in rows]
    if abs(states[0]['time']-states[1]['time'])>1e-10:raise ValueError('Matching physical horizon required')
    labels=np.linspace(max(m.total_length-s['q'][6] for m,s in zip(models,states)),models[0].total_length,65)
    sampled=[sample(m,s['q'],s['v'],labels) for m,s in zip(models,states)]
    errors={name:float(np.max(abs(sampled[0][i]-sampled[1][i]))) for i,name in enumerate(('cable_position_m','material_velocity_m_s','tension_n'))}
    # Shared non-cable coordinates retain their physical meaning across meshes.
    qv=[]
    for m,s in zip(models,states):
        indices=[*range(7),*range(7+3*m.cells,m.size)]
        qv.append((np.asarray(s['q'])[indices],np.asarray(s['v'])[indices]))
    errors.update(body_drive_coordinates=float(np.max(abs(qv[0][0]-qv[1][0]))),body_drive_rates=float(np.max(abs(qv[0][1]-qv[1][1]))))
    events=[[e for e in r['events'] if e['kind']=='capture'] for r in rows]
    errors['capture_time_s']=abs(events[0][0]['time']-events[1][0]['time']) if all(len(e)==1 for e in events) else None
    limits=dict(cable_position_m=.001,material_velocity_m_s=.05,tension_n=2.,body_drive_coordinates=.001,body_drive_rates=.05,capture_time_s=.0001)
    passed=all(errors[k] is not None and errors[k]<v for k,v in limits.items()) and max(r['max_energy_error'] for r in rows)<.05
    return dict(passed=passed,errors=errors,limits=limits,cells=counts,scope='Common material samples and endpoint state; two meshes alone do not establish asymptotic convergence')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('coarse',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    result=compare([json.loads(path.read_text()) for path in (a.coarse,a.fine)]);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
