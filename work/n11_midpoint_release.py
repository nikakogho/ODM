"""Nonlinear midpoint alternative for bounded floating-structure releases.

Retains raw state differences AND physical endpoint/body errors. A small
physical-output error does not erase a failed raw-state gate. No mission pass.
"""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scripts import artifact_json
from work import n11_coupled_static as coupled,n11_floating_modes as floating,n11_floating_nonlinear as nonlinear,n11_stiff_stepper as stiff


class Stepper:
    def __init__(self,ode,A,h):self.ode=ode;self.h=h;self.A=A;self.LU=lu_factor(np.eye(len(A))-.5*h*A);self.evaluations=0;self.subdivisions=0
    def advance(self,y,depth=0):
        if not np.isfinite(y).all():raise RuntimeError('Nonfinite midpoint input; no state accepted')
        z=y.copy()
        for iteration in range(12):
            rhs=self.ode.rhs(0.,.5*(y+z));self.evaluations+=1
            if not np.isfinite(rhs).all():raise RuntimeError('Nonfinite midpoint RHS; no state accepted')
            residual=z-y-self.h*rhs;delta=lu_solve(self.LU,-residual);z+=delta
            if not np.isfinite(z).all():raise RuntimeError('Nonfinite midpoint iterate; no state accepted')
            if max(abs(delta))<1e-10:return z,iteration+1
        if depth>=8:raise RuntimeError('Midpoint iteration/subdivision limit; no state accepted')
        child=Stepper(self.ode,self.A,self.h/2);middle,i=child.advance(y,depth+1);end,j=child.advance(middle,depth+1)
        self.evaluations+=child.evaluations;self.subdivisions+=1+child.subdivisions
        return end,max(i,j)


def outputs(model,q,v):
    ode=nonlinear.Dynamics(model);points,rotors=ode.kinematics(q)
    speeds=np.array([J@v for mass,p,J in points]);positions=np.array([p for mass,p,J in points])
    actual=model.evaluate(q,False)
    return dict(positions=positions,velocities=speeds,tensions=actual['tensions'],slack=int(sum(actual['extensions']<=0)))


def run(source,output,duration=.2,method='midpoint',kt=1e8,kr=1e6):
    if output.exists():raise ValueError('Fresh midpoint output required')
    if not .1<=duration<=1. or abs(round(duration/.01)*.01-duration)>1e-10:raise ValueError('Bounded observation-aligned horizon')
    if method not in ('midpoint','sdirk'):raise ValueError('Explicit tested method required')
    stepper_class=Stepper if method=='midpoint' else stiff.Stepper
    c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes());s=coupled.Model(c,d,json.loads(coupled.route.DETAIL.read_bytes()),kt,kr);eq=s.solve()
    if not eq['passed']:raise ValueError('Passing declared nominal equilibrium required before dynamic release')
    model=floating.Model(s,eq);ode=nonlinear.Dynamics(model);lin=model.linearize();n=ode.size;M,_=ode.metric_bias(np.zeros(n),np.zeros(n));A=np.zeros((2*n+1,2*n+1));A[:n,n:2*n]=np.eye(n);A[n:2*n,:n]=-np.linalg.solve(M,lin['stiffness']);A[n:2*n,n:2*n]=-np.linalg.solve(M,lin['damping'])
    files=(source/'input.json',source/'design.json',Path(__file__),Path(nonlinear.__file__),Path(floating.__file__),Path(coupled.__file__),Path(stiff.__file__))
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};output.mkdir(parents=True);cases={}
    for name,index,speed in [('sideways',0,.05),('roll',5,.1)]:
        pairs=[]
        for label,h in [('normal',.0005),('tight',.00025)]:
            y=np.zeros(2*n+1);y[n+index]=speed;E0=ode.energy(y);stepper=stepper_class(ode,A,h);rows=[y.copy()];start=time.perf_counter();iterations=[];saved=None;error=None
            steps=round(duration/h);stride=round(.01/h)
            try:
                for j in range(steps):
                    if j==steps-stride:saved=y.copy()
                    y,it=stepper.advance(y);iterations.append(it)
                    if (j+1)%stride==0:rows.append(y.copy())
                    if (j+1)%(10*stride)==0:print(dict(case=name,pair=label,time_s=(j+1)*h,wall_s=time.perf_counter()-start),flush=True)
                    if time.perf_counter()-start>240.:raise RuntimeError('Bounded nonlinear run budget')
            except Exception as ex:error=repr(ex)
            replay=False
            if error is None:
                restarted=np.array(json.loads(artifact_json.dumps(saved)));again=stepper_class(ode,A,h)
                for _ in range(stride):restarted,_=again.advance(restarted)
                replay=bool(np.array_equal(restarted,y))
            energy=max(abs(ode.energy(row)-E0) for row in rows);physical=[outputs(model,row[:n],row[n:2*n]) for row in rows]
            r=dict(completed=error is None,error=error,rows=np.array(rows),physical=physical,step_s=h,replay_exact=replay,
                energy_error_J=energy,maximum_slack_count=max(p['slack'] for p in physical),maximum_strap_N=max(max(p['tensions']) for p in physical),
                evaluations=stepper.evaluations,subdivisions=stepper.subdivisions,maximum_iterations=max(iterations,default=0),wall_s=time.perf_counter()-start,
                passed=error is None and replay and energy<1e-4)
            (output/(name+'-'+label+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8');pairs.append(r)
            print({k:v for k,v in r.items() if k not in ('rows','physical')},flush=True)
        a,b=pairs;same=len(a['rows'])==len(b['rows']);state=np.max(abs(a['rows']-b['rows']),axis=0) if same else None
        errors={key:max(float(np.max(abs(x[key]-y[key]))) for x,y in zip(a['physical'],b['physical'])) for key in ('positions','velocities','tensions')} if same else None
        cases[name]=dict(individual_passes=[a['passed'],b['passed']],raw_coordinate_error=None if not same else max(state[:n]),raw_rate_error=None if not same else max(state[n:2*n]),physical_errors=errors,
            passed=same and a['passed'] and b['passed'] and max(state[:n])<1e-5 and max(state[n:2*n])<1e-3,
            physical_comparison_passed=same and errors['positions']<1e-5 and errors['velocities']<1e-3 and errors['tensions']<1.)
        print(dict(case=name,**cases[name]),flush=True)
    result=dict(scope=__doc__,method=method,root_translation_N_m=kt,root_rotation_Nm_rad=kr,cases=cases,passed=all(c['passed'] and c['physical_comparison_passed'] for c in cases.values()),source_hashes=before,
        sources_unchanged=before=={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},duration_s=duration,
        full_mission_qualified=False,deformed_clearance_review_pending=True)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.2);p.add_argument('--method',choices=('midpoint','sdirk'),default='midpoint');p.add_argument('--kt',type=float,default=1e8);p.add_argument('--kr',type=float,default=1e6);x=p.parse_args();run(x.source,x.output,x.duration,x.method,x.kt,x.kr)
