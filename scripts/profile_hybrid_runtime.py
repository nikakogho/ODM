"""Warm deterministic runtime profile; not a physics acceptance test."""
import argparse,cProfile,io,json,pstats,sys,time,os
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cells',type=int,default=8);a=p.parse_args()
    if a.output.exists():p.error('Fresh directory required')
    a.output.mkdir(parents=True);m=d.Model(w.Model(cells=a.cells,ea=6000.,dry_mass=40.,person_mass=120.),d.electrical.from_inputs(reference()),'compiled');s=h.State(d.initial(m,length=.3,stretch=1.001));environment=e.Environment(m.mechanical);s=h.step(m,s,1e-6,environment=environment)
    profile=cProfile.Profile();profile.enable();start=time.perf_counter()
    for _ in range(100):s=h.step(m,s,1e-6,environment=environment);h.accounted(m,s)
    elapsed=time.perf_counter()-start;profile.disable();stream=io.StringIO();pstats.Stats(profile,stream=stream).sort_stats('cumtime').print_stats(35)
    (a.output/'profile.txt').write_text(stream.getvalue());(a.output/'summary.json').write_text(json.dumps(dict(elapsed=elapsed,steps=100,cells=a.cells,openblas_threads_environment=os.environ.get('OPENBLAS_NUM_THREADS'),final_state=asdict(s),scope='Instrumented warm free-port hybrid fixture, not lifecycle benchmark'),indent=2));print(stream.getvalue())
