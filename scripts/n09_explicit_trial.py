"""Bounded alternate INTEGRATOR trial over the unchanged owned transport RHS.

The default transport driver is implicit Radau. This diagnostic substitutes
SciPy DOP853's stepper only, preserving all accepted/midpoint energy audits,
actual endpoint force calculations and the 600 s case guard. Jacobians are
not used by DOP853. No new physical model or constitutive regularization.
"""
import argparse,hashlib,json,time,warnings
from pathlib import Path
from unittest.mock import patch
from scipy.integrate import DOP853
from scripts import n09_transport as transport,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cells',type=int,default=32);p.add_argument('--tolerance',type=float,default=1e-7)
    p.add_argument('--maximum-step',type=float,default=.00005);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    began=time.perf_counter();source=transport.sources()
    # The superclass is looked up when run() defines its audited stepper.
    # Suppress only SciPy's expected unused-jacobian option warning.
    with patch.object(transport,'Radau',DOP853),warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='The following arguments have no effect for a chosen solver: `jac`.*',category=UserWarning)
        result=transport.run('slack_pickup',args.cells,duration=.4,viscosity=20.,tolerance=args.tolerance,maximum_step=args.maximum_step)
    result['solver_override']=dict(name='SciPy DOP853 audited integrator trial',physical_RHS_changed=False,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),sources_unchanged=source==transport.sources(),
        complete_wall_s=time.perf_counter()-began,jacobian_used=False)
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(result),separators=(',',':'),allow_nan=False))
    print({k:v for k,v in result.items() if k not in ('samples','last_accepted','config','model','package','sources')},flush=True)
    raise SystemExit(0 if result['passed'] and result['sources_unchanged'] else 1)
