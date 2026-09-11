"""Retained averaged diode/current and bus-domain fault cases."""
import argparse,json,hashlib,sys,platform
from dataclasses import asdict
from pathlib import Path
import numpy as np
import scipy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import unpowered_bridge_circuit as solver
from scripts import artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(solver.__file__),Path(solver.port.__file__),Path(solver.quadrature.__file__),Path(solver.geared.__file__),Path('simulation/src/odm_sim/r08_circuit.py'),Path('simulation/src/odm_sim/stage12a2_energy_ports.py'));sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};rows=[];m=solver.geared.Model();bridge=solver.port.Bridge()
    cases=dict(negative_current=([-100.,0.,0.,0.,50.,50.],.005),positive_current=([100.,0.,0.,0.,50.,50.],.005),moderate_overspeed=([0.,1000.,0.,0.,50.,50.],.05),large_overspeed=([0.,1500.,0.,0.,50.,50.],.05))
    sources[str(Path(artifact_json.__file__).resolve())]=hashlib.sha256(Path(artifact_json.__file__).read_bytes()).hexdigest()
    for name,(initial,duration) in cases.items():
        for tolerance in (1e-8,1e-10):
            row=solver.simulate(m,bridge,initial,duration,tolerance=tolerance);row.update(name=name,initial=initial,requested_duration=duration,tolerance=tolerance,model=asdict(m),bridge=asdict(bridge));rows.append(row);(a.output/f'{name}-{tolerance}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('model','bridge','initial','final_state','ledgers')},flush=True)
    state_error=max(float(np.max(abs(np.asarray(x['final_state'])-y['final_state']))) for x,y in zip(rows[::2],rows[1::2]));time_error=max(abs(x['time']-y['time']) for x,y in zip(rows[::2],rows[1::2]))
    checks=dict(refinement=state_error<1e-5,event_time=time_error<1e-8,energy=max(abs(row['energy_error']) for row in rows)<1e-6,expected_bus_stop=all(row['domain_terminated']==(row['name']=='large_overspeed') for row in rows),current_returns_energy=all(row['final_state'][4]>50 and row['final_state'][0]==0 for row in rows if 'current' in row['name']),sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,state_error=state_error,time_error=time_error,source_manifest=sources,runtime=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),scope='Averaged off-state diode circuit only; large-overspeed domain stop is the expected fault, not a completed safe run or cable/ESC hardware validation')
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(report);raise SystemExit(0 if report['passed'] else 1)
