"""Same-source error-allocation experiment, with unchanged output gates."""
import runpy,sys,time
from pathlib import Path
from scripts import artifact_json,n09_rolling_compare as compare
from work.n09_route_development import rolling_probe as probe

out=Path('work/n09-rolling-error-scale-v7')
if out.exists():raise ValueError('Fresh output required')
out.mkdir(parents=True);began=time.perf_counter()
sys.argv=['run_selected_regression','--tests','scripts.test_n09_error_scales','scripts.test_n09_heat_retry','scripts.test_n09_dense_sampling','scripts.test_n09_rolling_compare','--output',str(out/'tests')]
try:runpy.run_module('scripts.run_selected_regression',run_name='__main__')
except SystemExit as exit:
    if exit.code:raise
rows={}
for label,n,tol,scale in [('uniform16',16,1e-6,'uniform'),('scaled16',16,1e-6,'held-guide-v1'),('scaled32',32,1e-6,'held-guide-v1'),('time32',32,1e-7,'held-guide-v1')]:
    if time.perf_counter()-began>1800:raise RuntimeError('Routed error-scale investigation review budget')
    try:r=probe.run(n,tolerance=tol,error_scale=scale)
    except Exception as error:r=dict(completed=False,passed=False,failure=repr(error))
    rows[label]=r;(out/(label+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
    print(label,{k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
checks={}
for label,x,y in [('method','uniform16','scaled16'),('space','scaled16','scaled32'),('time','scaled32','time32')]:
    try:checks[label]=compare.compare(rows[x],rows[y])
    except Exception as error:checks[label]=dict(passed=False,failure=repr(error))
(out/'summary.json').write_text(artifact_json.dumps(checks),encoding='utf-8');print(checks,flush=True)
