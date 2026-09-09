"""Compare saved displacement/velocity fields on a common material-coordinate grid."""
import numpy as np


def compare_fields(position_a,velocity_a,initial_a,rest_a,position_b,velocity_b,initial_b,rest_b):
    arrays=[]
    for p,v,x,r in ((position_a,velocity_a,initial_a,rest_a),(position_b,velocity_b,initial_b,rest_b)):
        p,v,x,r=(np.asarray(a,dtype=float) for a in (p,v,x,r))
        if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or v.shape!=p.shape or x.shape!=p.shape or r.shape!=(len(p)-1,) or np.any(r<=0) or any(np.any(~np.isfinite(a)) for a in (p,v,x,r)):
            raise ValueError('Finite matching field arrays and positive reference lengths required')
        material=np.r_[0.,np.cumsum(r)]; material/=material[-1]
        arrays.append((material,p-x,v))
    grid=np.unique(np.r_[arrays[0][0],arrays[1][0]]); errors={}
    for index,name in ((1,'displacement'),(2,'velocity')):
        fields=[np.column_stack([np.interp(grid,a[0],a[index][:,j]) for j in range(3)]) for a in arrays]
        absolute=float(np.max(np.linalg.norm(fields[0]-fields[1],axis=1)))
        scale=max(float(np.max(np.linalg.norm(fields[1],axis=1))),1e-9)
        errors[name]=dict(maximum_absolute_error=absolute,reference_scale=scale,relative_error=absolute/scale)
    return dict(errors=errors,passed=all(e['relative_error']<.01 for e in errors.values()),
                scope='Final displacement and velocity fields on the union of normalized material grids; displacement is measured from each prepared initial geometry. Not complete transient field-history validation.')


def main():
    import argparse
    import hashlib
    import json
    from pathlib import Path
    import sys
    root=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(root))
    from simulation.scripts.audit_r13_monolithic_campaign import audit
    from simulation.scripts.run_regression import manifest
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',required=True,type=Path); p.add_argument('reports',nargs='+',type=Path)
    args=p.parse_args()
    if args.output.exists(): p.error('Refusing overwrite')
    snapshots={path:path.read_bytes() for path in args.reports}; reports=[json.loads(snapshots[path]) for path in args.reports]
    aggregate=audit(reports)
    if not all(aggregate['gates'][key] for key in ('provenance','same_fixture_and_equations','unique_cases','all_rows_valid')):
        p.error('Valid complete source-bound rows with common equations required')
    if len({row['duration'] for report in reports for row in report['rows']})!=1: p.error('One common duration required')
    entries={}; before=manifest()
    for path,report in zip(args.reports,reports):
        fixture_path=path.parent/'input-fixture.json'; raw=fixture_path.read_bytes(); snapshots[fixture_path]=raw
        if hashlib.sha256(raw).hexdigest()!=report['fixture_sha256']: p.error('Fixture digest mismatch')
        fixtures={f['mesh']:f for f in json.loads(raw)['rows']}
        for row in report['rows']: entries[tuple(row[key] for key in ('mesh','dt','root_tolerance_m_s'))]=(row,fixtures[row['mesh']])
    comparisons=[]
    for pair in aggregate['comparisons']:
        arguments=[]
        for key in ('first','second'):
            row,f=entries[tuple(pair[key])]
            arguments.extend((row['final_positions'],row['final_velocity'],f['positions'],f['reference_lengths']))
        comparisons.append(dict(kind=pair['kind'],first=pair['first'],second=pair['second'],**compare_fields(*arguments)))
    unchanged=all(path.read_bytes()==raw for path,raw in snapshots.items())
    result=dict(passed=aggregate['passed'] and all(c['passed'] for c in comparisons) and unchanged and before==manifest(),
                aggregate_gates=aggregate['gates'],comparisons=comparisons,inputs_unchanged=unchanged,sources_unchanged=before==manifest(),
                source_manifest=before,inputs={str(path):hashlib.sha256(raw).hexdigest() for path,raw in snapshots.items()})
    args.output.mkdir(parents=True); (args.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('source_manifest','inputs')},indent=2))
    return 0 if result['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
