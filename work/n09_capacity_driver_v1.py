"""First bounded finite-stop and reversal run; no comparison credit by itself."""
from pathlib import Path
from scripts import n09_capacity as probe,artifact_json

out=Path('work/n09-capacity8-v1')
if out.exists():raise ValueError('Fresh output required')
try:r=probe.run(8)
except Exception as error:r=dict(completed=False,passed=False,failure=repr(error))
out.mkdir(parents=True);(out/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8')
print({k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
