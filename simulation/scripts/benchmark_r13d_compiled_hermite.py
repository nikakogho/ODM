"""Interleaved same-input reference/compiled integration microbenchmark."""
import hashlib
from pathlib import Path
import platform
import sys
import time
import numpy as np
import numba
import llvmlite
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_compiled_hermite as fast
from simulation.src.odm_sim import r13_hermite_span as reference
from simulation.src.odm_sim import r13_storage_chain as chain
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_storage_chain import fixture
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    out=ROOT/'results/r13d-compiled-hermite/benchmark'; out.mkdir(parents=True,exist_ok=True)
    before=manifest(); model,state=fixture(); rows=[]; rng=np.random.default_rng(139010)
    data=chain.span_data(model,np.array(state.q),'feed'); begin=time.perf_counter(); fast.integrals(*data,.2,100.); cold=time.perf_counter()-begin
    for cells in (1,2,4,8):
        current,s=chain.refine_spans(model,state,cells) if cells>1 else (model,state)
        data=chain.span_data(current,np.array(s.q),'feed'); v=rng.normal(size=len(s.q))
        for name,velocity in (('matrix',None),('scalar',v)):
            timings={'reference':[],'compiled':[]}; errors=[]
            for repeat in range(12):
                results={}
                for label,method in ((('reference',reference.integrals),('compiled',fast.integrals)) if repeat%2==0 else (('compiled',fast.integrals),('reference',reference.integrals))):
                    start=time.perf_counter(); results[label]=method(*data,.2,100.,velocity=velocity); timings[label].append(time.perf_counter()-start)
                errors.append(max(float(np.max(abs(np.asarray(a)-b))) for a,b in zip(results['reference'],results['compiled'])))
            median={k:float(np.median(v)) for k,v in timings.items()}
            rows.append({'cells':cells,'coordinates':len(s.q),'kind':name,'median_s':median,'speedup':median['reference']/median['compiled'],
                         'maximum_difference':max(errors),'raw_times_s':timings})
    report={'scope':'Integration microbenchmark only; not full solver or real-time speedup. No fast math.',
            'cold_dispatch_or_cache_load_s':cold,'rows':rows,'versions':{'python':platform.python_version(),'numpy':np.__version__,'numba':numba.__version__,'llvmlite':llvmlite.__version__},
            'source_manifest':before,'sources_unchanged':before==manifest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report['passed']=report['sources_unchanged'] and max(r['maximum_difference'] for r in rows)<1e-9
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({'passed':report['passed'],'cold_s':cold,'rows':[{k:r[k] for k in ('cells','kind','speedup','maximum_difference')} for r in rows]}))
    raise SystemExit(0 if report['passed'] else 1)
