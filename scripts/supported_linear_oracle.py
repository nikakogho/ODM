"""Independent low-frequency two-endpoint rod reduction, not full cable truth."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.linalg import expm


def response(model,duration,velocity,length=1.):
    mechanical=model['mechanical'];rho=mechanical['material']['density'];ea=mechanical['material']['ea'];environment=model['environment']
    if duration<0 or length<=0 or not np.isfinite(duration+velocity+length):raise ValueError('Finite oracle inputs')
    carrier=mechanical['dry_mass']+rho*(mechanical['total_length']-length);line=rho*length
    mass=np.diag([carrier,mechanical['hook_mass']])+line/6*np.array([[2.,1.],[1.,2.]])
    stiffness=ea/length*np.array([[1.,-1.],[-1.,1.]])+np.diag([0.,environment['stiffness']]);damping=np.diag([0.,environment['damping']])
    operator=np.block([[np.zeros((2,2)),np.eye(2)],[-np.linalg.solve(mass,stiffness),-np.linalg.solve(mass,damping)]])
    initial=np.array([0.,0.,velocity,0.]);final=expm(duration*operator)@initial
    energy=lambda y:float(.5*y[:2]@stiffness@y[:2]+.5*y[2:]@mass@y[2:])
    return final,dict(initial_energy=energy(initial),final_energy=energy(final),mass=mass.tolist(),stiffness=stiffness.tolist())


def assess(row):
    m=row['model'];mechanical=m['mechanical'];length=1.;rho=mechanical['material']['density'];ea=mechanical['material']['ea'];gravity=-mechanical['gravity'][1]
    carrier=mechanical['dry_mass']+rho*(mechanical['total_length']-length);initial_hook=length*(1+gravity*(carrier+.5*rho*length)/ea)
    expected,details=response(m,row['duration'],row['initial_body_velocity']);y=row['final_state'];actual=np.array([y[1],y[9]-initial_hook,y[4],y[12]]);difference=abs(actual-expected)
    return dict(passed=bool(max(difference[:2])<1e-6 and max(difference[2:])<1e-5),position_error_m=float(max(difference[:2])),velocity_error_m_s=float(max(difference[2:])),expected=expected.tolist(),actual=actual.tolist(),details=details,scope='Small axial fixed-brake motion; linear rod endpoint reduction with consistent distributed mass. Low-frequency sanity check, not a replacement for spatial refinement.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    result=assess(json.loads(a.input.read_text()));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
