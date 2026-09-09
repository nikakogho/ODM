"""Reconstruct one rejected pulse step; a diagnostic, not trajectory acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path,required=True); p.add_argument('--fixture',type=Path,required=True)
    p.add_argument('--mesh',type=int,required=True); p.add_argument('--dt',type=float,required=True)
    p.add_argument('--output',type=Path,required=True); p.add_argument('--budget',type=float,default=120.)
    args=p.parse_args()
    if args.output.exists(): p.error('Refusing overwrite')
    if not np.isfinite(args.budget) or args.budget<=0: p.error('Positive finite budget required')
    raw=args.report.read_bytes(); fixture_raw=args.fixture.read_bytes(); report=json.loads(raw)
    matches=[r for r in report['rows'] if r['mesh']==args.mesh and r['dt']==args.dt]
    if len(matches)!=1 or not matches[0]['failure']: p.error('One failed row required')
    row=matches[0]; fixtures=json.loads(fixture_raw)['rows']; f=next(f for f in fixtures if f['mesh']==args.mesh)
    rest=np.array(f['reference_lengths']); initial=np.array(f['positions']); mass=np.zeros(len(initial))
    mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
    # This reproduces only the declared fixed numerical benchmark, not arbitrary models.
    external=np.zeros_like(initial); external[-1]=40.*(initial[-1]-initial[-2])/np.linalg.norm(initial[-1]-initial[-2])
    model=Model(rest,mass,pinned=(0,),external_forces=external)
    if model.initial_force_residual(initial)>1e-6: p.error('Expected prepared 40 N benchmark')
    x=np.array(row['final_positions']); v=np.array(row['final_velocity'])
    index=len(row['trace']); torque=5.*np.sin(np.pi*((index+1)*args.dt)/row['duration'])**2
    previous=row.get('final_impulse_guess'); before=manifest(); start=time.perf_counter()
    outcome=dict(accepted=False,prior_impulse_available=previous is not None,step_index=index,torque_Nm=torque)
    try:
        result=step(model,x,v,row['angle'],row['omega'],args.dt,torque=torque,
                    tolerance=row['root_tolerance_m_s'],solver='banded',deadline=start+args.budget,impulse_guess=previous)
        outcome.update(accepted=True,residual=result.residual_m_s,omega=result.omega,energy_defect=result.energy_defect_J)
    except Exception as exc: outcome.update(failure=str(exc),witness=getattr(exc,'witness',None))
    outcome.update(elapsed_s=time.perf_counter()-start,source_manifest=before,sources_unchanged=before==manifest(),
                   report_sha256=hashlib.sha256(raw).hexdigest(),fixture_sha256=hashlib.sha256(fixture_raw).hexdigest(),
                   inputs_unchanged=raw==args.report.read_bytes() and fixture_raw==args.fixture.read_bytes(),
                   scope='Single-step diagnostic with benchmark defaults; absent prior impulses mean a cold guess, not exact failed-search reproduction.')
    args.output.mkdir(parents=True); (args.output/'diagnostic.json').write_text(dumps(outcome))
    print(dumps({k:v for k,v in outcome.items() if k not in ('source_manifest','witness')}))


if __name__=='__main__': main()
