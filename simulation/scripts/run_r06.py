"""Coupled dry-friction refinement, including the locked-rotor reduction."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r06_drive as m


def main():
    out=ROOT/'results/r06'; out.mkdir(parents=True,exist_ok=True)
    drive=m.Drive(); duration=.1; rows=[]
    for count in (64,128,256,512,1024,2048):
        state=m.State()
        for _ in range(count): state=m.step(drive,state,(.2,0,0),duration/count)
        exact=.2*duration/sum(drive.inertias)
        rows.append({'steps':count,'omega':state.omega,'locked_reference_error':max(abs(w-exact) for w in state.omega),
                     'splitting_heat_in_ideal_stick_case':state.clutch_heat+state.limiter_heat,
                     'energy_residual':m.energy(drive,state)+state.clutch_heat+state.limiter_heat+state.brake_heat-state.work})
    slip=[]
    for count in (64,128,256,512,8192):
        state=m.State(omega=(20.,0.,-5.))
        for _ in range(count): state=m.step(drive,state,(.1,0,-.2),.1/count,brake_fraction=.1)
        slip.append({'steps':count,'omega':state.omega,'heat':state.clutch_heat+state.limiter_heat+state.brake_heat})
    slip_errors=[max(abs(a-b) for a,b in zip(r['omega'],slip[-1]['omega'])) for r in slip[:-1]]
    gates={'locked_reduction_exact':all(r['locked_reference_error']<1e-10 for r in rows),
           'no_spurious_stick_heat':all(r['splitting_heat_in_ideal_stick_case']==0 for r in rows),
           'slip_refinement':slip_errors[-1]<slip_errors[0]*.2,
           'energy_balance':max(abs(r['energy_residual']) for r in rows)<1e-10}
    report={'checkpoint':'R06','passed':all(gates.values()),'gates':gates,'refinement':rows,'slip_refinement':slip,'slip_errors':slip_errors,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/odm_sim/r06_drive.py')},
            'warning':'common locked branch solved exactly; partial-slip switching still requires timestep refinement'}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
