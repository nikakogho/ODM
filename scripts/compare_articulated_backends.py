"""Strict same-source/physics check allowing only the named backend to differ."""
import argparse,copy,json
from pathlib import Path
import numpy as np


def compare(a,b):
    for row in (a,b):
        if not row['completed'] or not row['sources_unchanged']:raise ValueError('Complete unchanged sources required')
    for key in ('sources','receiver','schedule','case','dt','duration','energy_reference'):
        if a[key]!=b[key]:raise ValueError('Only backend may differ')
    models=[copy.deepcopy(r['model']) for r in (a,b)];backends=[m['mechanical'].pop('backend') for m in models]
    if set(backends)!={'reference','compiled'} or models[0]!=models[1]:raise ValueError('Same physical model and distinct backends required')
    states=[r['final_state'] for r in (a,b)];errors={k:float(np.max(abs(np.asarray(states[0]['hybrid']['drive'][k])-states[1]['hybrid']['drive'][k]))) for k in ('q','v','circuit')}
    for k in ('crossed','failed','anchor','events'):
        if states[0][k]!=states[1][k]:raise ValueError('Matching receiver topology and events required')
    return dict(passed=max(errors.values())<1e-9 and max(a['max_energy_error'],b['max_energy_error'])<1e-6,errors=errors,limit=1e-9,energy_limit=1e-6,scope='Backend equivalence at this fixture, not independent physical validation')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('compiled',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    result=compare(*[json.loads(path.read_text()) for path in (a.reference,a.compiled)]);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
