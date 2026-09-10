"""Exploratory evidence only; fixed gates precede promotion into the solver."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work.r09_closed_reel_prototype import *

rows=[]
for cells in (2,4,8,16):
    for dt in (1e-5,5e-6):
        m=Model(cells=cells);y=initial(m,stretch=1.01,speed=.1);e0=evaluate(m,y)[1]['accounted'];maximum=0.
        for tick in range(round(.02/dt)):
            y=step(m,y,dt,hook_force=(1.,0.,0.))
            r=evaluate(m,y);maximum=max(maximum,abs(r[1]['accounted']-e0))
        row=dict(cells=cells,dt=dt,model=asdict(m),final=y.tolist(),maximum_residual_j=float(maximum))
        rows.append(row);print(json.dumps({k:row[k] for k in ('cells','dt','maximum_residual_j')}),flush=True)
out=Path('work/r09-closed-reel-prototype.json')
if out.exists():raise ValueError('Refusing overwrite')
source=Path('work/r09_closed_reel_prototype.py')
out.write_text(json.dumps(dict(rows=rows,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                              promoted=False,scope='Exploratory interface, no integrated-world acceptance'),indent=2))
