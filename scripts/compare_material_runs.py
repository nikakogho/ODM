"""Frozen-limit comparison for saved material-fixture runs."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def compare(a,b,require_hold=False):
    af,bf=a['frames'][-1],b['frames'][-1]
    if not np.isfinite(af['time']) or not np.isfinite(bf['time']) or abs(af['time']-bf['time'])>1e-12:raise ValueError('Compare the same finite absolute endpoint time')
    values=dict(paid_difference_m=abs(af['paid']-bf['paid']),
                hook_difference_m=float(np.linalg.norm(np.asarray(af['nodes'][-1])-bf['nodes'][-1])),
                tension_difference_n=abs(af['tension']-bf['tension']))
    gates=dict(payout=values['paid_difference_m']<=.002,hook=values['hook_difference_m']<=.002,
               tension=values['tension_difference_n']<=2.,
               energy_a=a['max_energy_error']<.05,energy_b=b['max_energy_error']<.05,
               sources_a=a['sources_unchanged'] is True,sources_b=b['sources_unchanged'] is True,
               completion_a=a.get('completed',True) is True,completion_b=b.get('completed',True) is True)
    if 'capture_time' in a and 'capture_time' in b:
        if a['capture_time'] is None or b['capture_time'] is None:gates['capture']=False
        else:
            values['capture_time_difference_s']=abs(a['capture_time']-b['capture_time'])
            gates['capture']=values['capture_time_difference_s']<=.0001
    if require_hold:
        gates['hold_a']=a['controller_state']['hold_time'] is not None
        gates['hold_b']=b['controller_state']['hold_time'] is not None
    return dict(values=values,gates=gates,passed=all(gates.values()),
                scope='Bounded fixture comparison, not full R checkpoint or physical validation')


def main():
    p=argparse.ArgumentParser();p.add_argument('a',type=Path);p.add_argument('b',type=Path)
    p.add_argument('--output',required=True,type=Path);p.add_argument('--require-hold',action='store_true');args=p.parse_args()
    if args.output.exists():p.error('Refusing overwrite')
    raw=[path.read_bytes() for path in (args.a,args.b)]
    report=compare(*(json.loads(r) for r in raw),args.require_hold)
    report['input_sha256']=[hashlib.sha256(r).hexdigest() for r in raw]
    report['comparator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2));print(report)
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
