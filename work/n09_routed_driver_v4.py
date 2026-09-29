"""Same-process method check and one bounded routed disturbance."""
import json,runpy,sys
from pathlib import Path
from scripts import artifact_json
from work.n09_route_development import rolling_probe as probe

sys.argv=['run_selected_regression','--tests','scripts.test_n09_held_tangent','scripts.test_n09_constraint_solve','scripts.test_n09_ledger_ports','scripts.test_n09_heat_retry','--output','work/n09-routed-tangent-regression-v4']
try:runpy.run_module('scripts.run_selected_regression',run_name='__main__')
except SystemExit as exit:
    if exit.code:raise
out=Path('work/n09-rolling-disturbance16-v4')
if out.exists():raise ValueError('Fresh output required')
row=probe.run(16);out.mkdir(parents=True);(out/'summary.json').write_text(artifact_json.dumps(row),encoding='utf-8')
print({k:v for k,v in row.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
raise SystemExit(0 if row['passed'] and row['sources_unchanged'] else 1)
