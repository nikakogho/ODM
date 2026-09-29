"""Guarded local/block derivative: tests, method parity and fine-mesh trial."""
import runpy,sys
from pathlib import Path
from scripts import artifact_json,n09_rolling_compare as compare
from work.n09_route_development import rolling_probe as probe

out=Path('work/n09-rolling-local-block-v8')
if out.exists():raise ValueError('Fresh output required')
out.mkdir(parents=True)
sys.argv=['run_selected_regression','--tests','scripts.test_n09_held_block','scripts.test_n09_rolling_tangent','scripts.test_n09_held_tangent','scripts.test_n09_routed_initial','scripts.test_n09_heat_retry','--output',str(out/'tests')]
try:runpy.run_module('scripts.run_selected_regression',run_name='__main__')
except SystemExit as exit:
    if exit.code:raise
rows={}
for label,n,derivative,tol in [('old16',16,'held',1e-6),('local16',16,'held-local',1e-6),('local32',32,'held-local',1e-6),('time32',32,'held-local',1e-7)]:
    try:r=probe.run(n,tolerance=tol,error_scale='held-guide-v1',mechanical_jacobian=derivative)
    except Exception as error:r=dict(completed=False,passed=False,failure=repr(error))
    rows[label]=r;(out/(label+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
    print(label,{k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
checks={}
for label,x,y in [('method','old16','local16'),('space','local16','local32'),('time','local32','time32')]:
    try:checks[label]=compare.compare(rows[x],rows[y])
    except Exception as error:checks[label]=dict(passed=False,failure=repr(error))
(out/'summary.json').write_text(artifact_json.dumps(checks),encoding='utf-8');print(checks,flush=True)
