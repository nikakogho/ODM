"""Reduced controller algebra over parameters; not hardware feasibility."""
import argparse,hashlib,itertools,sys,platform
from pathlib import Path
import numpy as np
import scipy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import body_motion_controller as c,artifact_json


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    args.output.mkdir(parents=True);paths=(Path(__file__),Path(c.__file__),Path(artifact_json.__file__));sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};rows=[]
    for body,winch,stiffness,damping in itertools.product((60.,160.,240.),(20.,110.,440.),(1e4,1e5,1e6),(10.,100.,1000.)):
        p=c.Parameters(body,winch,stiffness,damping);a,b=c.plant(p);gain=c.gain(p);pole=float(max(np.real(np.linalg.eigvals(a-b@gain[None,:]))));residual=0.;force=0.
        for time in np.linspace(0,.4,81):
            state,rate,feed=c.reference(p,float(time));residual=max(residual,float(np.linalg.norm(a@state+b[:,0]*feed-rate,np.inf)/max(1.,np.linalg.norm(rate,np.inf))));force=max(force,abs(feed))
        rows.append(dict(parameters=vars(p),maximum_real_closed_loop_pole=pole,normalized_reference_residual=residual,peak_additional_feedforward_force_N=force,passed=bool(pole<0 and residual<1e-8)))
    report=dict(passed=all(r['passed'] for r in rows) and all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()),cases=rows,source_manifest=sources,runtime=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),scope='81 reduced linear parameter cases: stable unsaturated feedback and reference-equation consistency only. Force demands are reported, not assumed to satisfy current, hardware, nonlinear, contact or sensor constraints.')
    (args.output/'summary.json').write_text(artifact_json.dumps(report));print(dict(passed=report['passed'],cases=len(rows),maximum_residual=max(r['normalized_reference_residual'] for r in rows),peak_additional_force_N=max(r['peak_additional_feedforward_force_N'] for r in rows)));raise SystemExit(0 if report['passed'] else 1)
