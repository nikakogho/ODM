"""Paired warm contact-tangent operation benchmark, not a mission speedup."""
import hashlib,time
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import n09_held_tangent as tangent,artifact_json
from work.n09_route_development import rolling_probe as probe

out=Path('work/n09-local-tangent-benchmark-v1')
if out.exists():raise ValueError('Fresh output required')
source=probe.sources();_,m,e,s,fixed,_=probe.fixture(32);v=np.asarray(s.drive.v).copy();v[m.mechanical.guide_index]=3.
s=replace(s,drive=replace(s.drive,v=tuple(v)));p=tangent.Prepared(m,e,s.drive,fixed)
results={kind:tangent.mechanical_blocks(m,e,s.drive,fixed,p,guide_derivative=kind) for kind in ('finite','local')}
rows={kind:[] for kind in results}
for i in range(10):
    for kind in (('finite','local') if i%2==0 else ('local','finite')):
        start=time.perf_counter();tangent.mechanical_blocks(m,e,s.drive,fixed,p,guide_derivative=kind);rows[kind].append(time.perf_counter()-start)
error={key:float(np.linalg.norm(results['finite'][i]-results['local'][i])/max(np.linalg.norm(results['finite'][i]),1e-30)) for i,key in [(1,'K_relative'),(2,'C_relative')]}
r=dict(cells=m.mechanical.cells,local_cells=32,median_s={k:float(np.median(v)) for k,v in rows.items()},samples_s=rows,errors=error,
    sources=source,sources_unchanged=source==probe.sources(),scope=__doc__,benchmark_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
r['operation_ratio']=r['median_s']['finite']/r['median_s']['local'];out.mkdir(parents=True)
(out/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8');print({k:v for k,v in r.items() if k not in ('sources','samples_s')},flush=True)
