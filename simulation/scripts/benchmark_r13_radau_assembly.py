"""Warm, alternating assembly-only comparison; no complete-run speed claim."""
import argparse
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',required=True,type=Path); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    before=manifest(); rows=[]; a.output.mkdir(parents=True)
    for f in json.loads((ROOT/'simulation/results/r13-capstan-refined-leads/summary.json').read_text())['rows']:
        x=np.array(f['positions']); rest=np.array(f['reference_lengths']); mass=np.zeros(len(x)); mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        model=Model(rest,mass,pinned=(0,len(x)-1)); y=np.r_[x.ravel(),np.zeros(x.size+4)]
        y[-3]=.1
        old=model.jac_reference(0.,y,lambda t:1.); new=model.jac(0.,y,lambda t:1.)
        exact=np.array_equal(old.toarray(),new.toarray()); samples={'reference':[],'direct':[]}
        for repeat in range(20):
            for name in (('reference','direct') if repeat%2==0 else ('direct','reference')):
                fun=model.jac_reference if name=='reference' else model.jac
                start=time.perf_counter(); fun(0.,y,lambda t:1.); samples[name].append(time.perf_counter()-start)
        row={'mesh':f['mesh'],'exact':exact,'samples_seconds':samples,'medians_seconds':{k:float(np.median(v)) for k,v in samples.items()}}; rows.append(row); print(dumps(row),flush=True)
    (a.output/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),'scope':'Warm Jacobian assembly only. Concurrent experiments may affect timings; not an end-to-end benchmark.'}))
