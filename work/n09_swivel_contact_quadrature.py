"""Saved-state contact/friction diagnosis; no altered physical trajectory.

Compare 8/16/32 contact integration at identical physical coordinates. Separate
elastic and friction yaw torque, rather than inferring contact accuracy from
small net owner-force differences. This is not a dynamic mesh acceptance.
"""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import replace
import numpy as np
from scripts import artifact_json,n09_rolling_guide as guide
from work import n09_swivel_local_candidate as candidate


def run(static,paths,output):
    if output.exists():raise ValueError('Fresh contact diagnosis required')
    output.mkdir();began=time.perf_counter();result=dict(scope=__doc__,completed=False,passed=False,cases=[],budget_s=300)
    sources={**candidate.base.probe.initial.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*paths,*[static/(str(n)+'.json') for n in (16,28,52)]]}
    result.update(sources=sources,inputs=inputs);(output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        for n,path in zip((16,28,52),paths):
            m,e,s,fixed=candidate.load(static,n);mm=m.mechanical;d=json.loads(path.read_bytes());rows=[]
            if not d['completed'] or not d['energy_passed']:raise ValueError('Accepted physical trajectory required')
            for state in d['samples']:
                if time.perf_counter()-began>300:raise RuntimeError('Contact quadrature diagnosis budget')
                q=np.array(state['drive']['q']);v=np.array(state['drive']['v']);orders=[]
                for order in (8,16,32):
                    f,h,u,meta=guide.evaluate(mm,q,v,e.guide,order);elastic=guide.evaluate(mm,q,v,replace(e.guide,friction=0.),order)[0]
                    orders.append(dict(order=order,yaw_torque_Nm=float(f[mm.swivel_index]),elastic_yaw_torque_Nm=float(elastic[mm.swivel_index]),friction_yaw_torque_Nm=float((f-elastic)[mm.swivel_index]),
                        owner_force_N=meta['owner_reaction_N'],heat_W=h,potential_J=u,penetration_m=meta['penetration_m'],active_samples=meta['active_samples']))
                rows.append(dict(time_s=state['drive']['time'],yaw_rate=state['drive']['v'][mm.swivel_index],orders=orders))
            comparisons=[]
            for a,b in ((0,1),(1,2)):
                keys=('yaw_torque_Nm','elastic_yaw_torque_Nm','friction_yaw_torque_Nm','heat_W','potential_J')
                comparisons.append(dict(orders=[rows[0]['orders'][i]['order'] for i in (a,b)],errors={k:max(abs(r['orders'][a][k]-r['orders'][b][k]) for r in rows) for k in keys}))
            row=dict(cells=n,comparisons=comparisons,observations=rows);result['cases'].append(row);print(dict(cells=n,comparisons=comparisons),flush=True)
        result['completed']=True
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**sources,**inputs}.items()),elapsed_s=time.perf_counter()-began)
    result['passed']=result['completed'] and result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('static',type=Path);p.add_argument('paths',type=Path,nargs=3);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.static,a.paths,a.output)['passed'] else 1)
