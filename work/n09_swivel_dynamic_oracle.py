"""Ten-second finite-mass yaw limit against an independent pendulum period.

All other generalized coordinates are explicitly supported and stationary;
rope-guide contact is absent in this limiting case. The restricted machine
mass and potential generate the ODE. This is not the loaded routed mission.
"""
from pathlib import Path
from dataclasses import replace
import argparse,hashlib,time
import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import ellipk
from scripts import artifact_json,n09_swivel_body
from experiments import variational_winding as w


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh oracle output required')
    began=time.perf_counter();mass=.292;offset=.029;intrinsic=.0003;gravity=9.81;amplitude=.5;duration=10.
    m=w.Model(cells=1,guide_axial_inertia=.00002,swivel_mass=mass,swivel_center=(0.,0.,0.),swivel_pivot=(0.,-offset,0.),
        swivel_axis=(1.,0.,0.),swivel_inertia=(intrinsic,0.,0.,0.,.0004,0.,0.,0.,.00035),gravity=(0.,-gravity,0.))
    q,v=w.initial(m,.5);index=m.swivel_index;inertia=intrinsic+mass*offset**2
    for angle in np.linspace(-2.,2.,9):
        q[index]=angle
        if abs(w.mass(m,q)[index,index]-inertia)>1e-14:raise ValueError('Machine yaw inertia differs from independent rigid-body integral')
    def potential(angle):
        x=q.copy();x[index]=angle;return float(w.potential(m,x))
    def torque(angle):
        x=q.astype(complex);x[index]=angle+1e-25j;return -w.potential(m,x).imag/1e-25
    torque_error=max(abs(torque(angle)-mass*gravity*offset*np.sin(angle)) for angle in np.linspace(-2.,2.,41))
    if torque_error>1e-12:raise ValueError('Machine gravity moment differs from independent lever-arm torque')
    period=4*np.sqrt(inertia/(mass*gravity*offset))*ellipk(np.sin(amplitude/2)**2)
    clock=np.linspace(0,duration,2001);rows=[];histories=[]
    for tol,step_divisor in ((1e-7,20),(1e-9,40)):
        started=time.perf_counter();calls=0
        def fun(t,y):
            nonlocal calls
            calls+=1
            if time.perf_counter()-started>30:raise RuntimeError('Yaw limiting-case budget')
            return [y[1],torque(y[0])/inertia]
        def descending(t,y):return y[0]-np.pi
        descending.direction=-1
        result=solve_ivp(fun,(0.,duration),[np.pi+amplitude,0.],method='DOP853',rtol=tol,atol=tol*.01,max_step=period/step_divisor,events=descending,dense_output=True)
        states=result.sol(clock).T;energies=np.array([.5*inertia*speed**2+potential(angle) for angle,speed in states]);error=max(abs(energies-energies[0]))
        periods=np.diff(result.t_events[0]);period_error=max(abs(periods-period));histories.append(states)
        rows.append(dict(tolerance=tol,maximum_step_s=period/step_divisor,completed=result.success,calls=calls,steps=len(result.t)-1,cycles_measured=len(periods),max_period_error_s=float(period_error),
            max_energy_error_J=float(error),period_gate_s=1e-5,energy_gate_J=1e-6,passed=result.success and period_error<=1e-5 and error<=1e-6,wall_s=time.perf_counter()-started))
    difference=np.max(abs(histories[0]-histories[1]),axis=0)
    comparison=dict(angle_error_rad=float(difference[0]),rate_error_rad_s=float(difference[1]),angle_gate_rad=1e-5,rate_gate_rad_s=1e-4,passed=difference[0]<=1e-5 and difference[1]<=1e-4)
    record=dict(scope=__doc__,inertia_kg_m2=inertia,analytic_period_s=float(period),torque_check_max_error_Nm=float(torque_error),cases=rows,comparison=comparison,
        passed=all(r['passed'] for r in rows) and bool(comparison['passed']),wall_s=time.perf_counter()-began,
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(w.__file__),Path(n09_swivel_body.__file__))},routed_motion_qualified=False)
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(record),encoding='utf-8')
    (args.output/'trace.json').write_text(artifact_json.dumps(dict(time_s=clock,angle_rad=histories[-1][:,0],rate_rad_s=histories[-1][:,1])),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in record.items() if k not in ('sources','scope')}))


if __name__=='__main__':main()
