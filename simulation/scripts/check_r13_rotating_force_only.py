"""Exact value equivalence before changing implicit line-search evaluation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_rotating_implicit_forces as full
from simulation.scripts import r13_rotating_implicit_values as values
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite force-only checks')
    a.output.mkdir(parents=True); rng=np.random.default_rng(13131); rows=[]
    for mesh in (32,64,128):
        path=ROOT/('simulation/results/r13-capstan-refined-128/summary.json' if mesh==128 else 'simulation/results/r13-capstan-refined-leads/summary.json')
        fixture=next(r for r in json.loads(path.read_text())['rows'] if r['mesh']==mesh)
        x=np.array(fixture['positions']); rest=np.array(fixture['reference_lengths'])
        for index in range(12):
            delta=rng.normal(size=x.shape)*10.**rng.uniform(-9,-5); spin=float(rng.uniform(-1e-3,1e-3)); epsilon=10.**rng.uniform(-8,-3)
            args=(x,delta,spin,rest,1e9,.0325,.2,epsilon,.000125)
            reference=full.evaluate(*args)[:3]; candidate=values.evaluate(*args)
            rows.append({'mesh':mesh,'case':index,'force_exact':np.array_equal(reference[0],candidate[0]),'torque_exact':reference[1]==candidate[1],'heat_exact':reference[2]==candidate[2]})
        timings={}
        for name,function in (('full',full.evaluate),('values',values.evaluate)):
            start=time.perf_counter()
            for _ in range(100): function(*args)
            timings[name]=(time.perf_counter()-start)/100
        print(dumps({'mesh':mesh,'seconds_per_call':timings}),flush=True)
        rows[-1]['seconds_per_call']=timings
    (a.output/'summary.json').write_text(dumps({'rows':rows,'passed':all(r['force_exact'] and r['torque_exact'] and r['heat_exact'] for r in rows),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'full_sha256':hashlib.sha256(Path(full.__file__).read_bytes()).hexdigest(),
        'values_sha256':hashlib.sha256(Path(values.__file__).read_bytes()).hexdigest(),'scope':'Pure force-evaluation equivalence; no changed physics or integrator.'}))
