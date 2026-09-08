"""Interleaved full-tensor versus contracted derivative force evaluations."""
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
from simulation.src.odm_sim.stage12a3_joined_cable import sources
from simulation.tests.test_r13_storage_chain import fixture
out=ROOT/'results/r13d-contracted-inertia'; out.mkdir(parents=True,exist_ok=True)
before=sources(); rng=np.random.default_rng(131922); rows=[]
for cells in (1,2,4,8):
    model,s=fixture(); model,s=m.refine_spans(model,s,cells); s=m.consistent_state(model,s.q,rng.normal(size=len(s.q))*.01)
    times={'full':[],'contracted':[]}; differences=[]; power=[]
    for i in range(3):
        values={}
        for method in (('full','contracted') if i%2 else ('contracted','full')):
            start=time.perf_counter(); values[method]=m.evaluate(model,s,derivatives=method); times[method].append(time.perf_counter()-start)
        differences.append(float(np.max(abs(values['full']['acceleration']-values['contracted']['acceleration']))))
        power.append(abs(values['contracted']['energy_rate']-values['contracted']['constraint_power']))
    row={'cells':cells,'coordinates':len(s.q),'times':times,'median_speedup':statistics.median(times['full'])/statistics.median(times['contracted']),
         'maximum_acceleration_difference':max(differences),'maximum_power_error':max(power)}
    rows.append(row); print(json.dumps(row),flush=True)
gates={'acceleration_agreement_under_1e_7':max(r['maximum_acceleration_difference'] for r in rows)<1e-7,
       'power_under_1e_9_W':max(r['maximum_power_error'] for r in rows)<1e-9,'sources_unchanged':before==sources()}
report={'checkpoint':'R13.d contracted inertia derivatives','R13_complete':False,'rows':rows,'gates':gates,'passed':all(gates.values()),'sources':before,
        'script_hash':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':'Both paths use current optimized geometric quadrature; timings under concurrent verification load, not clean whole-runtime benchmarks.'}
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'gates':gates}),flush=True)
raise SystemExit(0 if report['passed'] else 1)
