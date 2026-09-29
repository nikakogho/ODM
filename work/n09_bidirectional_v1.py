"""Complete straight transport checks on the shared RHS, without guide claims."""
import time
from pathlib import Path
from scripts import n09_transport as t,n09_compare as compare,artifact_json

out=Path('work/n09-bidirectional-v1')
if out.exists():raise ValueError('Fresh output required')
out.mkdir(parents=True);began=time.perf_counter();rows={};checks={}
for kind in ('straight_payout','straight_retrieval'):
    for label,n,tol,step in [('space16',16,1e-7,.0001),('space32',32,1e-7,.0001),('time32',32,1e-8,.00005)]:
        if time.perf_counter()-began>1800:raise RuntimeError('Bidirectional investigation review budget')
        r=t.run(kind,n,duration=.2,tolerance=tol,maximum_step=step,budget=600,viscosity=20.,integration_method='DOP853')
        rows[label]=r;(out/(kind+'-'+label+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
        print(kind,label,{k:v for k,v in r.items() if k not in ('samples','last_accepted','config','model','package','sources')},flush=True)
    for label,x,y in [('space','space16','space32'),('time','space32','time32')]:
        try:checks[kind+'-'+label]=compare.compare(rows[x],rows[y])
        except Exception as error:checks[kind+'-'+label]=dict(passed=False,failure=repr(error))
    (out/'summary.json').write_text(artifact_json.dumps(checks),encoding='utf-8');print(checks,flush=True)
