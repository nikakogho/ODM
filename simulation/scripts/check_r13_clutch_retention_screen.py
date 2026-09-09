"""Static-retention design screen; no tooth-strength or vendor rating claim."""
import argparse
from dataclasses import asdict,replace
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_positive_clutch_reference as m
from simulation.scripts.probe_r13_positive_clutch import retained_state
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite retention screen')
    a.output.mkdir(parents=True); before=manifest(); rows=[]
    for width in (.03,.005):
        parameters=replace(m.Parameters(),flank_width_rad=width)
        for torque in (1.,20.,50.,100.,-50.):
            row={'flank_width_rad':width,'torque_Nm':torque,'model_retention_limit_Nm':m.retention_limit_Nm(parameters)}
            try:
                state=retained_state(parameters,torque); initial=state
                loads=lambda t,q,v:(torque,-torque,0.)
                result=m.evaluate(parameters,state.q,state.v,loads(0.,state.q,state.v))
                for _ in range(1000): state=m.step(parameters,state,1e-6,loads)
                row.update(stable_equilibrium=True,normalized_overlap=initial.q[2]/parameters.travel_m,
                           contact_force_N=result['contact_force_N'],force_balance_residual=float(np.max(abs(result['force']))),
                           position_drift=float(np.max(abs(np.array(state.q)-initial.q))),maximum_final_speed=float(np.max(np.abs(state.v))))
            except m.EnergyError as exc: row.update(stable_equilibrium=False,reason=str(exc))
            rows.append(row)
    supported=[r for r in rows if r['stable_equilibrium']]
    gates={'computed_equilibria_hold':all(r['force_balance_residual']<1e-6 and r['position_drift']<1e-9 and r['maximum_final_speed']<1e-6 for r in supported),
           'original_profile_rejects_50Nm':not next(r for r in rows if r['flank_width_rad']==.03 and r['torque_Nm']==50)['stable_equilibrium'],
           'steeper_profile_retains_50Nm':next(r for r in rows if r['flank_width_rad']==.005 and r['torque_Nm']==50)['stable_equilibrium']}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'base_parameters':asdict(m.Parameters()),'source_manifest':before,'sources_unchanged':before==manifest(),
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Pure reduced-model retention inequality and local static dynamics. A stable equilibrium is not tooth strength, fatigue, impact or manufacturing qualification.'}
    (a.output/'summary.json').write_text(dumps(report)); print(dumps(report))
