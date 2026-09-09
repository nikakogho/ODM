"""Prepare and certify actual endpoint reaction in an authored static fixture."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_equilibrated_load import prepare
from simulation.scripts import r13_penalty_jacobian_probe as g
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',required=True,type=Path); p.add_argument('--target',type=float,default=40.)
    p.add_argument('--source',type=Path,default=ROOT/'simulation/results/r13-capstan-refined-leads/summary.json')
    p.add_argument('--force-tolerance',type=float,default=1e-7,help='Internal polish target in N; final 1e-6 N gate remains fixed'); a=p.parse_args()
    if not np.isfinite(a.target) or a.target<=0: p.error('Positive finite target required')
    if not np.isfinite(a.force_tolerance) or not 0<a.force_tolerance<=1e-6: p.error('Polish tolerance must be positive and no larger than the final 1e-6 N gate')
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    source=a.source; source_bytes=source.read_bytes(); fixtures=json.loads(source_bytes)['rows']
    a.output.mkdir(parents=True); before=manifest(); rows=[]
    (a.output/'input-fixture.json').write_bytes(source_bytes)
    for row in fixtures:
        start=time.perf_counter()
        try:
            x,rest,history=prepare(row['positions'],row['reference_lengths'],a.target,force_tolerance=a.force_tolerance)
            forces=g.evaluate(x,rest,2.5e6,1e9,.0325)[0]
            load=a.target*(x[-1]-x[-2])/np.linalg.norm(x[-1]-x[-2]); free=forces.copy(); free[-1]+=load
            residual=float(np.max(abs(free[1:])))
            if residual>1e-6: raise RuntimeError(f'Loaded free-node residual {residual:g} N exceeds gate')
            result=dict(mesh=row['mesh'],positions=x,reference_lengths=rest,endpoint_reactions=-forces[[0,-1]],
                        target_tail_force_N=a.target,internal_force_tolerance_N=a.force_tolerance,final_force_gate_N=1e-6,loaded_free_force_residual_N=residual,history=history,failure=None)
        except Exception as exc: result=dict(mesh=row['mesh'],failure=str(exc))
        result['elapsed_s']=time.perf_counter()-start; rows.append(result)
        print(dumps({k:v for k,v in result.items() if k not in ('positions','reference_lengths')}),flush=True)
    (a.output/'summary.json').write_text(dumps(dict(rows=rows,source_fixture_sha256=hashlib.sha256(source_bytes).hexdigest(),source_fixture_unchanged=source_bytes==source.read_bytes(),source_manifest=before,sources_unchanged=before==manifest(),scope='Static prepared-load fixture; endpoint moved, reference lengths unchanged. Not a dynamic pretensioning process.')))
