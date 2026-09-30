"""Read-only common-clock verification of the bounded warm-start diagnostic."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json


def assess(doc):
    if not doc['passed'] or not doc['sources_unchanged'] or doc['failure'] is not None:
        raise ValueError('Complete unchanged-source diagnostic required')
    cases=[]
    for case in doc['cases']:
        a,b=case['runs'];sa,sb=a['samples'],b['samples']
        if len(sa)!=len(sb) or [s['time'] for s in sa]!=[s['time'] for s in sb]:
            raise ValueError('Exact shared observation clocks required; no interpolation')
        errors={key:float(max(np.max(abs(np.array(x[key])-y[key]),initial=0.) for x,y in zip(sa,sb)))
                for key in ('q','v','circuit','bank_state','thermal_energy','thermal_export')}
        checks={key:value<=doc['protocol']['gates'][key] for key,value in errors.items()}
        # Exclude each first interval symmetrically; setup otherwise dominates.
        seconds=[sum(r['interval']['elapsed_s'] for r in run['rows'][1:]) for run in (a,b)]
        cases.append(dict(name=case['name'],checks=checks,errors=errors,clocks=len(sa),
            post_first_interval_seconds=seconds,post_first_interval_speed_ratio=seconds[0]/seconds[1],passed=all(checks.values())))
    return dict(cases=cases,passed=all(c['passed'] for c in cases),
        scope=__doc__,decision='Diagnostic only. Modest measured warm-running benefit; do not enable in service or extend scope from endpoint agreement alone.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh history receipt required')
    r=assess(json.loads(a.input.read_bytes()));r['input_sha256']=hashlib.sha256(a.input.read_bytes()).hexdigest()
    r['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();a.output.mkdir(parents=True)
    (a.output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8');print(r)
