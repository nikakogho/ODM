"""Bounded tolerance comparison; unchanged guide physics and output gates."""
from pathlib import Path
from scripts import artifact_json
from work.n09_route_development import rolling_probe as probe

for label,tol in [('base',1e-6),('time',1e-7)]:
    out=Path('work/n09-rolling-disturbance16-v5-'+label)
    if out.exists():raise ValueError('Fresh output required')
    try:row=probe.run(16,tolerance=tol)
    except Exception as error:row=dict(completed=False,passed=False,failure=repr(error))
    out.mkdir(parents=True);(out/'summary.json').write_text(artifact_json.dumps(row),encoding='utf-8')
    print({k:v for k,v in row.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
