"""Source-pinned nonlinear floating support release and restart check."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import artifact_json
from work import n11_floating_modes as floating,n11_floating_nonlinear as nonlinear,n11_coupled_static as coupled


def run(source,output,duration=.2):
    if output.exists():raise ValueError('Fresh nonlinear output required')
    if not .1<=duration<=1. or abs(round(duration/.1)*.1-duration)>1e-10:raise ValueError('Bounded horizon on 0.1 s restart grid')
    c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes());m=coupled.Model(c,d,json.loads(coupled.route.DETAIL.read_bytes()),1e8,1e6);r=m.solve()
    model=floating.Model(m,r);ode=nonlinear.Dynamics(model);lin=model.linearize();n=model.size
    M,_=ode.metric_bias(np.zeros(n),np.zeros(n));K,D=lin['stiffness'],lin['damping'];A=np.zeros((2*n+1,2*n+1));A[:n,n:2*n]=np.eye(n);A[n:2*n,:n]=-np.linalg.solve(M,K);A[n:2*n,n:2*n]=-np.linalg.solve(M,D)
    paths=(source/'input.json',source/'design.json',Path(__file__),Path(nonlinear.__file__),Path(floating.__file__),Path(coupled.__file__))
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};output.mkdir(parents=True);cases={}
    for name,index,speed in [('sideways',0,.05),('roll',5,.1)]:
        pair=[]
        for label,tol,step in [('normal',1e-7,.002),('tight',1e-8,.001)]:
            y=np.zeros(2*n+1);y[n+index]=speed;E0=ode.energy(y);rows=[y.copy()];saved=None;began=time.perf_counter();details=[];error=None
            def advance(y):
                result=solve_ivp(ode.rhs,(0.,.1),y,method='Radau',jac=A,rtol=tol,atol=tol*.01,max_step=step,t_eval=np.linspace(.01,.1,10))
                if not result.success:raise RuntimeError(result.message)
                return result
            try:
                for j in range(round(duration/.1)):
                    if j==round(duration/.1)-1:saved=y.copy()
                    solved=advance(y);rows.extend(solved.y.T);y=solved.y[:,-1];details.append(dict(nfev=solved.nfev,nlu=solved.nlu))
                    print(dict(case=name,pair=label,time_s=(j+1)*.1,wall_s=time.perf_counter()-began),flush=True)
                    if time.perf_counter()-began>300.:raise RuntimeError('Bounded local run budget exceeded')
            except Exception as ex:error=repr(ex)
            replay=False
            if error is None:replay=np.array_equal(advance(np.array(json.loads(artifact_json.dumps(saved)))) .y[:,-1],y)
            energies=[ode.energy(row) for row in rows];loads=[ode.force(row[:n],row[n:2*n])[2] for row in rows]
            result=dict(completed=error is None,error=error,replay_exact=replay,rows=np.array(rows),intervals=details,
                maximum_energy_error_J=max(abs(np.array(energies)-E0)),maximum_slack_count=max(sum(o['extensions']<=0) for o in loads),
                maximum_strap_N=max(max(o['tensions']) for o in loads),wall_s=time.perf_counter()-began,tolerance=tol,maximum_step_s=step,
                full_mission_qualified=False)
            result['passed']=result['completed'] and replay and result['maximum_energy_error_J']<1e-4
            (output/(name+'-'+label+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8');pair.append(result)
            print({k:v for k,v in result.items() if k not in ('rows','intervals')},flush=True)
        same=len(pair[0]['rows'])==len(pair[1]['rows']);difference=np.max(abs(pair[0]['rows']-pair[1]['rows']),axis=0) if same else None
        cases[name]=dict(passed=all(p['passed'] for p in pair) and same and max(difference[:n])<1e-5 and max(difference[n:2*n])<1e-3,
            maximum_coordinate_difference=None if not same else max(difference[:n]),maximum_rate_difference=None if not same else max(difference[n:2*n]),
            pair_checks=[p['passed'] for p in pair])
    result=dict(scope=__doc__,cases=cases,passed=all(c['passed'] for c in cases.values()),source_hashes=before,
        sources_unchanged=before=={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},duration_s=duration,
        full_mission_qualified=False,body_contact_review_pending=True,root_stiffness_unmeasured=True)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(cases,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.2);x=p.parse_args();run(x.source,x.output,x.duration)
