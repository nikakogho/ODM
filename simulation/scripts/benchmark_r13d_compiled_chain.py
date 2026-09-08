"""Whole force-evaluation and RK-step comparison; same physical inputs."""
from dataclasses import replace, asdict
import hashlib
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_storage_chain import fixture
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    out=ROOT/'results/r13d-compiled-hermite/chain-benchmark'; out.mkdir(parents=True,exist_ok=True)
    before=manifest(); model,state=fixture(); rows=[]; rng=np.random.default_rng(139110)
    for cells in (1,2,4,8):
        current,s=m.refine_spans(model,state,cells) if cells>1 else (model,state)
        s=m.consistent_state(current,s.q,rng.normal(size=len(s.q))*.001)
        fast=replace(current,numerical_backend='compiled'); m.evaluate(fast,s)
        for operation in ('evaluate','step'):
            times={'reference':[],'compiled':[]}; differences=[]
            for repeat in range(4):
                results={}
                for name,config in ((('reference',current),('compiled',fast)) if repeat%2==0 else (('compiled',fast),('reference',current))):
                    start=time.perf_counter()
                    result=m.evaluate(config,s) if operation=='evaluate' else m.step(config,s,1e-6)
                    times[name].append(time.perf_counter()-start)
                    results[name]=result['acceleration'] if operation=='evaluate' else np.r_[result.q,result.v,result.work,result.constraint_work]
                differences.append(float(np.max(abs(results['reference']-results['compiled']))))
            medians={k:float(np.median(v)) for k,v in times.items()}
            row={'cells':cells,'coordinates':len(s.q),'operation':operation,'median_s':medians,'speedup':medians['reference']/medians['compiled'],
                 'maximum_difference':max(differences),'raw_times':times,'model':asdict(current),'initial_state':asdict(s)}
            rows.append(row); print(dumps({k:row[k] for k in ('cells','operation','speedup','maximum_difference')}),flush=True)
    report={'scope':'Closed material force and RK step only; not full powered runtime or useful-duration feasibility.',
            'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report['passed']=report['sources_unchanged'] and max(r['maximum_difference'] for r in rows)<1e-8
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({'passed':report['passed']})); raise SystemExit(0 if report['passed'] else 1)
