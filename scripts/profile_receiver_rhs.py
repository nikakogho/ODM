"""Warm-kernel profiling of the actual saved receiver/person force operator."""
import argparse,cProfile,pstats,json,hashlib,sys,time
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,carrier_person_backend as backend

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--case',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    model,_=inputs.parse(a.design.read_bytes());case=json.loads(a.case.read_text());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=case['cells']))))
    y=np.array(case['samples'][-1]['physical']);duty=case['samples'][-1]['command']['duty'];evaluate=inputs.receiver.evaluator(backend.evaluator())
    evaluate(model,y,duty);a.output.mkdir(parents=True);profile=cProfile.Profile();start=time.perf_counter()
    profile.enable()
    for _ in range(100):evaluate(model,y,duty)
    profile.disable();elapsed=time.perf_counter()-start
    with (a.output/'profile.txt').open('w') as out:pstats.Stats(profile,stream=out).strip_dirs().sort_stats('cumulative').print_stats(35)
    files=[Path(__file__),a.design,a.case];result=dict(repetitions=100,profiled_elapsed_s=elapsed,sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},scope='Warm-kernel cProfile overhead included. Repeated identical saved state; not a solver throughput benchmark or numerical verification.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result)
