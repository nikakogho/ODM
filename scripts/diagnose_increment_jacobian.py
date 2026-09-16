"""Reproduce the actual SciPy increment-Jacobian cancellation on stiff rope."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from scipy.integrate._ivp.common import num_jac
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ideal_supported_inventory as f,physical_increment_jacobian as physical


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh diagnostic output required')
    a.output.mkdir(parents=True);m,y,duty,_=f.initial(8);index=25;output=24+3*m.mechanical.cells+1
    def scalar(delta):
        state=y.copy();state[index]+=delta
        return f.current.evaluate(m,state,duty,(1000.,0.))[0][output]
    def rhs(t,z):
        if z.ndim==1:return np.array([scalar(z[0])])
        return np.array([[scalar(value) for value in z[0]]])
    zero=np.zeros(1);auto,factor=num_jac(rhs,0.,zero,rhs(0.,zero),1e-11,None)
    scaled=physical.evaluate(rhs,0.,zero,np.array([y[index]]));half=physical.evaluate(rhs,0.,zero,np.array([y[index]]),5e-7)
    report=dict(default_derivative=float(auto[0,0]),scaled_derivative=float(scaled[0,0]),half_step_derivative=float(half[0,0]),relative_scaled_discrepancy=float(abs(scaled[0,0]-half[0,0])/abs(half[0,0])),default_step_factor=float(factor[0]),physical_origin=float(y[index]),source_hashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in (Path(__file__),Path(f.__file__),Path(physical.__file__))})
    report['confirmed']=report['default_derivative']==0. and abs(report['scaled_derivative'])>1e6 and report['relative_scaled_discrepancy']<1e-6
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));raise SystemExit(0 if report['confirmed'] else 1)
