"""Compare fixed-brake implicit endpoint with the retained explicit reference."""
import argparse,json
from pathlib import Path
import numpy as np


def assess(explicit,implicit):
    if explicit['model']!=implicit['model'] or implicit['duration']!=explicit['state']['time'] or implicit['initial_body_velocity']!=0.:raise ValueError('Identical model, duration and initial condition required')
    if 'brake_capacity_Nm' not in explicit or 'brake_capacity' not in implicit or explicit['brake_capacity_Nm']!=implicit['brake_capacity']:raise ValueError('Explicit identical brake command metadata required')
    error=float(np.max(abs(np.asarray(explicit['state']['physical'])-implicit['final_state'])))
    defect=abs(explicit['state']['numerical_defect']-implicit['numerical_defect'])
    return dict(passed=bool(error<1e-6 and defect<1e-8),physical_error=error,numerical_defect_error=defect,scope='Same physical equations; explicit absolute-gradient versus implicit increment-gradient evaluation, fixed brake only')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--explicit',type=Path,required=True);p.add_argument('--implicit',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    result=assess(json.loads(a.explicit.read_text()),json.loads(a.implicit.read_text()));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
