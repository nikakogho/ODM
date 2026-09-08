"""R01 owned passive-guide restart campaign."""
import hashlib
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r01_passive_world as m


def main():
    out=ROOT/'results/r01'; out.mkdir(parents=True,exist_ok=True)
    def x(s): return 1.03*s+.001*math.sin(math.pi*s)
    def span(lo,hi):
        h=(hi-lo)/32
        return m.g.a.State(lo,hi,tuple((x(lo+(i+1)*h)-x(lo+i*h))/h for i in range(32)),(0.,)*32,x(lo)-.516)
    direct=m.World.start(m.g.a.Material(),span(0,.5),span(.5,1),.00005); restarted=direct
    original_sources=m.sources(); seed=120101; rng=random.Random(seed); ticks=set(rng.sample(range(2400),100))
    equal=True; trace=[]
    for tick in range(2400):
        if tick in ticks: restarted=m.World.restore(json.loads(json.dumps(restarted.snapshot())))
        direct=direct.advance(); restarted=restarted.advance(); equal &= direct==restarted
        if tick%24==0: trace.append({'time':direct.time,'cut':direct.left.b,'reversals':direct.reversals,'numerical_defect':direct.numerical_defect})
    gates={'every_state_equal':equal,'two_autonomous_reversals':direct.reversals>=2,
        'all_residuals_below_1e_minus_10':max(direct.maximum_mass_error,direct.maximum_energy_error,direct.maximum_momentum_step_error,direct.maximum_guide_power,direct.maximum_guide_gap)<1e-10,
        'complete_tick_count':direct.tick==2400,'source_stability':m.sources()==original_sources}
    report={'checkpoint':'R01','passed':all(gates.values()),'gates':gates,'restart_seed':seed,'restart_count':100,
        'sources':original_sources,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'final_diagnostics':{k:v for k,v in m.asdict(direct).items() if k not in ('left','right')},'trace':trace,
        'physical_stop_at_exhaustion_modeled':False,'person_timeline_enabled':False,'hardware_predictive':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (out/'final-snapshot.json').write_text(json.dumps(direct.snapshot(),indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'restarts':100,'reversals':direct.reversals}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
