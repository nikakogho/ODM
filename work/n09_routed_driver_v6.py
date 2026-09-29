"""Exact-profile regression then bounded complete rolling comparisons."""
import runpy,sys
from pathlib import Path
from scripts import artifact_json,n09_rolling_compare as compare
from work.n09_route_development import rolling_probe as probe

out=Path('work/n09-rolling-qualification-v6')
if out.exists():raise ValueError('Fresh output required')
out.mkdir(parents=True)
sys.argv=['run_selected_regression','--tests','scripts.test_n09_guide_profile','scripts.test_n09_rolling_guide','scripts.test_n09_held_tangent','scripts.test_n09_rolling_compare','--output',str(out/'tests')]
try:runpy.run_module('scripts.run_selected_regression',run_name='__main__')
except SystemExit as exit:
    if exit.code:raise
rows={}
for label,n,tol in [('base',16,1e-6),('time',16,1e-7),('space',32,1e-6)]:
    try:row=probe.run(n,tolerance=tol)
    except Exception as error:row=dict(completed=False,passed=False,failure=repr(error))
    rows[label]=row;(out/(label+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
    print(label,{k:v for k,v in row.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
checks={}
for label in ('time','space'):
    try:checks[label]=compare.compare(rows['base'],rows[label])
    except Exception as error:checks[label]=dict(passed=False,failure=repr(error))
(out/'summary.json').write_text(artifact_json.dumps(checks),encoding='utf-8');print(checks,flush=True)
