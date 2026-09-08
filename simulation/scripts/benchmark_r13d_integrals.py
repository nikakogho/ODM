"""Exact fast/reference comparison and interleaved local timing benchmark."""
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim import r13_hybrid_traction as hybrid
from simulation.src.odm_sim.stage12a3_joined_cable import sources
from simulation.scripts.run_r13d_hybrid import fixture

if __name__=='__main__':
    out=ROOT/'results/r13d-integral-fast-path'; out.mkdir(parents=True,exist_ok=True)
    before=sources(); model,state,config,force=fixture(); q=np.array(state.mechanical.q)
    times={True:[],False:[]}; exact=True
    for i in range(40):
        results={}
        for flag in ((True,False) if i%2 else (False,True)):
            start=time.perf_counter(); results[flag]=m.integrals(model,q,fast=flag); times[flag].append(time.perf_counter()-start)
        exact=exact and np.array_equal(results[True][0],results[False][0]) and results[True][1]==results[False][1]
    fast=state
    for _ in range(5): fast=hybrid.step(model,fast,2e-6,config,force)
    original=m.integrals
    try:
        m.integrals=lambda model,q,**kwargs: original(model,q,fast=False,**kwargs)
        reference=state
        for _ in range(5): reference=hybrid.step(model,reference,2e-6,config,force)
    finally: m.integrals=original
    fast_time=statistics.median(times[True]); reference_time=statistics.median(times[False]); speedup=reference_time/fast_time
    gates={'integrals_exact':bool(exact),'five_evolving_steps_exact':fast==reference,'median_speedup_above_1_1':speedup>1.1,'sources_unchanged':before==sources()}
    report={'checkpoint':'R13.d exact integral optimization','R13_complete':False,'gates':gates,'passed':all(gates.values()),
            'median_fast_seconds':fast_time,'median_reference_seconds':reference_time,'speedup':speedup,'samples':{'fast':times[True],'reference':times[False]},
            'sources':before,'script_hash':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Local interleaved microbenchmark; speedup is not whole-runtime or real-time performance.'}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('passed','gates','speedup')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
