"""Independent, explicit cross-resolution gates for the fixed-fixture join."""
import argparse
import json
import math
from pathlib import Path

def compare(a,b):
    if not all(r.get('sources_unchanged') is True and r.get('numerical_gate') is True and r.get('transferred') is True for r in (a,b)):
        return dict(passed=False,reason='Both source-bound runs must pass their own gates')
    differences={k:abs(a['state'][k]-b['state'][k]) for k in ('x','paid','drive_work','clutch_heat','tail_heat')}
    differences['peak_tension_n']=abs(a['peak_tension_n']-b['peak_tension_n'])
    differences['capture_time_s']=abs(a['capture_time_s']-b['capture_time_s'])
    gates={k:math.isfinite(differences[k]) and differences[k]<=limit for k,limit in [('x',.002),('paid',.002),('peak_tension_n',2.),('capture_time_s',.001)]}
    # Only timestep may vary; cross-design comparisons are not refinement.
    ca={k:v for k,v in a['parameters'].items() if k!='dt'}
    cb={k:v for k,v in b['parameters'].items() if k!='dt'}
    gates['same_parameters']=ca==cb
    gates['same_duration']=abs(a['state']['tick']*a['parameters']['dt']-b['state']['tick']*b['parameters']['dt'])<=1e-10
    gates['actually_refined']=b['parameters']['dt']<a['parameters']['dt']
    gates['same_sources']=a['source_manifest']==b['source_manifest']
    return dict(passed=all(gates.values()),gates=gates,differences=differences,hardware_predictive=False)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--coarse',type=Path,required=True);p.add_argument('--fine',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    report=compare(json.loads(a.coarse.read_text()),json.loads(a.fine.read_text()))
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
