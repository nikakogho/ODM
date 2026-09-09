"""Assemble explicitly selected, rechecked static meshes without hiding parents."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_penalty_jacobian_probe as g
from simulation.scripts.run_regression import manifest


def checked_row(report,mesh):
    if report.get('sources_unchanged') is not True or report.get('source_fixture_unchanged') is not True:
        raise ValueError('Completed source-bound preparation required')
    rows=[r for r in report['rows'] if r['mesh']==mesh]
    if len(rows)!=1 or rows[0].get('failure') is not None: raise ValueError('One successful selected mesh required')
    row=rows[0]; x=np.asarray(row['positions'],dtype=float); rest=np.asarray(row['reference_lengths'],dtype=float)
    if x.ndim!=2 or x.shape[1]!=3 or len(x)<3 or rest.shape!=(len(x)-1,) or not np.all(np.isfinite(x)) or not np.all(np.isfinite(rest)) or np.any(rest<=0): raise ValueError('Invalid prepared geometry')
    if row.get('target_tail_force_N')!=40.: raise ValueError('40 N prepared tail required')
    force=g.evaluate(x,rest,2.5e6,1e9,.0325)[0]; direction=x[-1]-x[-2]
    force[-1]+=40*direction/np.linalg.norm(direction)
    error=float(np.max(abs(force[1:])))
    if not np.isfinite(error) or error>1e-6: raise ValueError('Final force-balance gate failed')
    return dict(row,rechecked_loaded_free_force_residual_N=error)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,required=True); p.add_argument('--case',action='append',required=True,help='mesh=parent-summary.json')
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest(); rows=[]; parents=[]; snapshots={}; seen=set()
    for spec in a.case:
        key,name=spec.split('=',1); mesh=int(key)
        if mesh in seen: p.error('Duplicate selected mesh')
        seen.add(mesh); path=Path(name); raw=path.read_bytes(); snapshots[path]=raw
        rows.append(checked_row(json.loads(raw),mesh))
        parents.append(dict(mesh=mesh,path=str(path),sha256=hashlib.sha256(raw).hexdigest(),snapshot=f'parent-{mesh}.json'))
    if before!=manifest() or any(p.read_bytes()!=b for p,b in snapshots.items()): raise RuntimeError('Inputs changed during assembly')
    a.output.mkdir(parents=True)
    for parent in parents: (a.output/parent['snapshot']).write_bytes(snapshots[Path(parent['path'])])
    report=dict(rows=rows,parents=parents,source_manifest=before,sources_unchanged=True,inputs_unchanged=True,
                physical_parameters=dict(ea_N=2.5e6,line_normal_stiffness_N_m2=1e9,contact_radius_m=.0325,tail_force_N=40),
                scope='Explicit union of rechecked static meshes; parent failures retained. No dynamic accuracy claim.')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(meshes=sorted(seen),force_residuals_N=[r['rechecked_loaded_free_force_residual_N'] for r in rows])))


if __name__=='__main__': main()
