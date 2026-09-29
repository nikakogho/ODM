"""Spatial and temporal end-stop qualification against a retained baseline."""
import json
from pathlib import Path
from scripts import n09_capacity as probe,n09_capacity_compare as compare,artifact_json

out=Path('work/n09-capacity-qualification-v2')
if out.exists():raise ValueError('Fresh output required')
out.mkdir(parents=True);rows={'space8':json.loads(Path('work/n09-capacity8-v1/summary.json').read_text())}
for label,n,tol,step in [('space16',16,1e-6,.0005),('space32',32,1e-6,.0005),('time16',16,1e-7,.00025)]:
    try:r=probe.run(n,tolerance=tol,maximum_step=step)
    except Exception as error:r=dict(completed=False,passed=False,failure=repr(error))
    rows[label]=r;(out/(label+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
    print(label,{k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
checks={}
for name,x,y in [('space8-16','space8','space16'),('space16-32','space16','space32'),('time16','space16','time16')]:
    try:checks[name]=compare.compare(rows[x],rows[y])
    except Exception as error:checks[name]=dict(passed=False,failure=repr(error))
(out/'summary.json').write_text(artifact_json.dumps(checks),encoding='utf-8');print(checks,flush=True)
