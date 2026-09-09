"""Source-bound experimental Radau pair comparison; never a full-window seal."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r1303_cable_field_audit import compare_fields
from simulation.scripts.run_regression import manifest


def compare(first,second,fixture_a,fixture_b,mesh,dt,second_dt):
    for report in (first,second):
        if report.get('sources_unchanged') is not True or report.get('fixture_unchanged') is not True:
            raise ValueError('Completed unchanged campaign required')
        if not report.get('source_manifest'): raise ValueError('Missing source binding')
    if first['physical_parameters']!=second['physical_parameters']: raise ValueError('Different physical parameters')
    selected=[]
    for report,fixture,h in ((first,fixture_a,dt),(second,fixture_b,second_dt)):
        rows=[r for r in report['rows'] if r['mesh']==mesh and r['dt']==h]
        fixtures=[f for f in fixture['rows'] if f['mesh']==mesh]
        if len(rows)!=1 or len(fixtures)!=1: raise ValueError('Unique case and fixture required')
        row=rows[0]
        if row['failure'] is not None or row['restart_exact'] is not True: raise ValueError('Successful exact replay required')
        if len(row['trace'])!=round(row['duration']/h): raise ValueError('Incomplete trace')
        if not 0<=row['maximum_root_residual_m_s']<=row['root_tolerance_m_s']: raise ValueError('Uncertified root')
        selected.append((row,fixtures[0]))
    (a,fa),(b,fb)=selected
    if (a['duration'],a['forcing_duration'])!=(b['duration'],b['forcing_duration']): raise ValueError('Different pulse or prefix')
    args=[]
    for row,f in selected: args.extend((row['final_positions'],row['final_velocity'],f['positions'],f['reference_lengths']))
    fields=compare_fields(*args)
    exact={key:np.array_equal(np.asarray(a[key]),np.asarray(b[key])) for key in
           ('final_positions','final_velocity','final_stage_guess','angle','omega','heat_J','shaft_work_J','external_work_J')}
    histories={}
    for key in ('angle_rad','omega_rad_s','heat_J','shaft_work_J','external_work_J','maximum_tension_N'):
        x=np.array([p[key] for p in a['trace']]); y=np.array([p[key] for p in b['trace']])
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)): raise ValueError('Nonfinite trace')
        aligned=np.interp([p['time'] for p in a['trace']],[p['time'] for p in b['trace']],y)
        histories[key]=float(max(abs(x-aligned))/max(float(max(abs(y))),1e-20))
    return dict(qualified_window=False,local_fields=fields,trajectory_relative_errors=histories,
                exact_final_fields=exact,all_listed_final_fields_exact=all(exact.values()),
                compared_methods=[first['method'],second['method']],duration=a['duration'],forcing_duration=a['forcing_duration'],
                scope='Experimental pair only. Does not establish spatial or root convergence, independent physical validation, or full-pulse qualification.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--first',type=Path,required=True); p.add_argument('--second',type=Path,required=True)
    p.add_argument('--mesh',type=int,required=True); p.add_argument('--dt',type=float,required=True)
    p.add_argument('--second-dt',type=float,required=True); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    snapshots={}; reports=[]; fixtures=[]; before=manifest()
    for path in (a.first,a.second):
        raw=path.read_bytes(); snapshots[path]=raw; report=json.loads(raw)
        fp=path.parent/'input-fixture.json'; fr=fp.read_bytes(); snapshots[fp]=fr
        if hashlib.sha256(fr).hexdigest()!=report['fixture_sha256']: p.error('Fixture hash mismatch')
        reports.append(report); fixtures.append(json.loads(fr))
    result=compare(*reports,*fixtures,a.mesh,a.dt,a.second_dt)
    result.update(source_manifest=before,sources_unchanged=before==manifest(),
                  inputs_unchanged=all(path.read_bytes()==raw for path,raw in snapshots.items()),
                  inputs={str(path.resolve()):hashlib.sha256(raw).hexdigest() for path,raw in snapshots.items()})
    if not result['sources_unchanged'] or not result['inputs_unchanged']: raise RuntimeError('Inputs changed')
    a.output.mkdir(parents=True); (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('source_manifest','inputs')},indent=2))


if __name__=='__main__': main()
