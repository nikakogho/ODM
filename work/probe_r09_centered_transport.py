"""Same-state semidiscrete comparison, not a trajectory acceptance test."""
import json,sys
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work import r09_moving_carrier as material
rows=[]
for name in ('r14-closed-environment-half-step-v2','r14-spatial-contact-initial-v1'):
    report=json.loads((Path('work')/name/'summary.json').read_text());y=np.array(report['final_state']['mechanical'])
    for scheme in ('upwind','centered'):
        m=material.Model(cells=report['cells'],ea=6000.,transport=scheme)
        d,r=material.evaluate(m,y)
        errors={str(h):(material.evaluate(m,y+h*d)[1]['accounted']-material.evaluate(m,y-h*d)[1]['accounted'])/(2*h) for h in (1e-6,1e-7,1e-8)}
        rows.append(dict(run=name,scheme=scheme,energy_rate_error_w=errors))
out=Path('work/r09-centered-energy-probe-v1.json')
if out.exists():raise ValueError('Refusing overwrite')
out.write_text(json.dumps(rows,indent=2));print(rows)
