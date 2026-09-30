"""Independent weakly tensioned Kelvin-Voigt toy with analytic recovery.

Same tension-only activation/clipped viscous law as the rope, but one
translational mass and constant applied load. Tests whether numerical error
allocation alone can corrupt a tiny-extension equilibrium. Not the coupled
cable, no source changes or permission to waive failed routed simulations.
"""
from pathlib import Path
import argparse,hashlib,time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import artifact_json


def exact(t,mass,k,c,force,x0,v0):
    acceleration=force/mass;vreturn=np.sqrt(v0*v0-2*acceleration*x0)
    cross=(-v0+vreturn)/acceleration
    if t<=cross:return np.array([x0+v0*t+.5*acceleration*t*t,v0+acceleration*t])
    # The ensuing branch remains stretched with positive total tension for
    # the declared parameters; check that independently in the campaign.
    disc=np.sqrt(c*c-4*mass*k);slow=-2*k/(c+disc);fast=-(c+disc)/(2*mass)
    equilibrium=force/k;A=(vreturn+fast*equilibrium)/(slow-fast);B=-equilibrium-A;dt=t-cross
    return np.array([equilibrium+A*np.exp(slow*dt)+B*np.exp(fast*dt),slow*A*np.exp(slow*dt)+fast*B*np.exp(fast*dt)])


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh weak-cell oracle required')
    args.output.mkdir();mass=.015*.005;k=250000./.005;c=20./.005;force=1e-4;x0=4e-12;v0=-1e-4;duration=.001
    clock=np.unique(np.r_[np.linspace(0,duration,1001),.00015+np.geomspace(1e-10,1e-4,100)])
    truth=np.array([exact(t,mass,k,c,force,x0,v0) for t in clock]);return_time=(-v0+np.sqrt(v0*v0-2*force/mass*x0))/(force/mass)
    after=truth[clock>return_time];admissible=bool(np.all(after[:,0]>=0) and np.all(k*after[:,0]+c*after[:,1]>=0))
    if not admissible:raise ValueError('Declared analytic branch is not admissible')
    rows=[]
    for name,rtol,atol in [('existing-allocation',1e-6,[1e-8,1e-6]),('branch-resolved',1e-9,[1e-14,1e-10])]:
        began=time.perf_counter();calls=0;failure=None;last=None
        def fun(t,state):
            nonlocal calls,last
            calls+=1;last=t
            if calls>30000 or time.perf_counter()-began>10:raise RuntimeError('Weak-cell toy review budget')
            x,v=state;load=max(0.,k*x+c*v) if x>0 else 0.
            return [v,(force-load)/mass]
        def jac(t,state):
            x,v=state;on=x>0 and k*x+c*v>0
            return np.array([[0.,1.],[-k/mass if on else 0.,-c/mass if on else 0.]])
        row=dict(name=name,rtol=rtol,atol=atol)
        try:
            answer=solve_ivp(fun,(0,duration),[x0,v0],method='Radau',rtol=rtol,atol=atol,jac=jac,max_step=.0001,dense_output=True)
            values=answer.sol(clock).T;error=np.max(abs(values-truth),axis=0);final=answer.y[:,-1]
            row.update(completed=answer.success,steps=len(answer.t)-1,maximum_extension_error_m=float(error[0]),maximum_speed_error_m_s=float(error[1]),
                final_extension_m=float(final[0]),final_speed_m_s=float(final[1]),final_extension_error_m=float(abs(final[0]-truth[-1,0])),
                final_equilibrium_relative_error=float(abs(final[0]-force/k)/(force/k)),
                late_negative_samples=int(np.sum(values[clock>return_time+1e-5,0]<0)))
        except Exception as exc:failure=repr(exc);row['completed']=False
        row.update(failure=failure,calls=calls,last_trial_time_s=last,wall_s=time.perf_counter()-began);rows.append(row)
    result=dict(scope=__doc__,parameters=dict(mass_kg=mass,stiffness_N_m=k,damping_N_s_m=c,force_N=force,x0_m=x0,v0_m_s=v0,duration_s=duration),
        equilibrium_extension_m=force/k,analytic_return_time_s=return_time,analytic_active_branch_admissible=admissible,
        cases=rows,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),routed_slack_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps(result))


if __name__=='__main__':main()
