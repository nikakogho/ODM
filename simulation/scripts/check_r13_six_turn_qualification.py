"""Declared numerical gates for the fixed-carrier six-turn torque experiment.

One-percent observable targets are local numerical qualification criteria,
not hardware design limits or physical-validation claims. Failed comparisons
must be retained; do not widen targets to fit a result.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]


def metrics(row):
    trace=row['trace']
    return {'angle':abs(row['angle']),'final_spin':abs(row['omega']),
            'peak_spin':max(abs(r['omega_rad_s']) for r in trace),
            'peak_displacement':max(r['maximum_displacement_m'] for r in trace),
            'heat':trace[-1]['heat_J'],'work':trace[-1]['shaft_work_J']}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--campaigns',nargs='+',default=['r13-six-turn-rotor-fixed-pins','r13-six-turn-rotor-refinement','r13-six-turn-rotor-128'])
    p.add_argument('--temporal-mesh',type=int,default=128); p.add_argument('--temporal-dts',type=float,nargs=2,default=[.000125,.0000625])
    p.add_argument('--spatial-meshes',type=int,nargs=2,default=[64,128]); p.add_argument('--spatial-dt',type=float,default=.0000625); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite qualification evidence')
    names=a.campaigns
    rows=[]; hashes={}
    for name in names:
        path=ROOT/'simulation/results'/name/'summary.json'
        if not path.exists(): raise SystemExit(f'Campaign incomplete: {name}')
        hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest(); rows+=json.loads(path.read_text())['rows']
    a.output.mkdir(parents=True)
    complete=all(r['failure'] is None and r['restart_exact'] and abs(r['trace'][-1]['time']-r['duration'])<1e-12 for r in rows)
    comparisons=[]
    for kind,key1,key2 in (('temporal',(a.temporal_mesh,a.temporal_dts[0]),(a.temporal_mesh,a.temporal_dts[1])),('spatial',(a.spatial_meshes[0],a.spatial_dt),(a.spatial_meshes[1],a.spatial_dt))):
        first=next(r for r in rows if r['mesh']==key1[0] and r['dt']==key1[1] and r['amplitude_Nm']==5)
        second=next(r for r in rows if r['mesh']==key2[0] and r['dt']==key2[1] and r['amplitude_Nm']==5)
        m1=metrics(first); m2=metrics(second)
        errors={key:abs(m1[key]-m2[key])/max(abs(m2[key]),1e-20) for key in m1}
        comparisons.append({'kind':kind,'first':key1,'second':key2,'relative_observable_differences':errors,'passed':all(value<.01 for value in errors.values())})
    symmetry=[]
    for mesh in (32,64):
        for dt in (.0005,.00025):
            plus=next(r for r in rows if r['mesh']==mesh and r['dt']==dt and r['amplitude_Nm']==5)
            minus=next(r for r in rows if r['mesh']==mesh and r['dt']==dt and r['amplitude_Nm']==-5)
            symmetry.append(max(abs(plus['angle']+minus['angle']),abs(plus['omega']+minus['omega']),abs(metrics(plus)['heat']-metrics(minus)['heat'])))
    gates={'campaign_completion_and_restarts':complete,'temporal_one_percent':comparisons[0]['passed'],'spatial_one_percent':comparisons[1]['passed'],
           'reversal_symmetry':max(symmetry)<1e-7,
           'discrete_energy_identity':all(abs(t['energy_closure_J']-t['quadrature_J'])<1e-7 for r in rows for t in r['trace']),
           'quadrature_small_relative_to_work':all(abs(r['trace'][-1]['quadrature_J'])<1e-4*max(abs(r['trace'][-1]['shaft_work_J']),1e-12) for r in rows),
           'passive_friction':all(t['heat_J']>=-1e-14 for r in rows for t in r['trace'])}
    report={'gates':gates,'passed':all(gates.values()),'comparisons':comparisons,'reversal_errors':symmetry,'source_hashes':hashes,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':'Fixed carrier and cylinder axis only; no supported-body or real-data validation.'}
    (a.output/'summary.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
