"""Swivel-housing/retained-kit screen across declared payout positions.

Geometry only: no modified dictionary here is a valid runtime input. Cable
partition, equilibrium, moments and drive state must be rebuilt for dynamics.
The missing replacement pivot/mount remains explicit, not clearance-qualified.
"""
from pathlib import Path
import argparse,copy,hashlib,json,time
import numpy as np
from scripts import artifact_json,n09_direct_package as package
from work import n09_swivel_layout_screen as layout


def geometry_at(config,free_span):
    baseline=package.reference(16,8.,free_cells=8);changed=package.reference(16,free_span,free_cells=8)
    before={r['name']:r for r in baseline['package']['components']};after={r['name']:r for r in changed['package']['components']};c=copy.deepcopy(config)
    for row in c['package']['components']:
        row['center_m']=(np.asarray(row['center_m'])+np.asarray(after[row['name']]['center_m'])-before[row['name']]['center_m']).tolist()
    c['rolling_guide']['center_assembly_m']=(np.asarray(c['rolling_guide']['center_assembly_m'])+np.asarray(changed['rolling_guide']['center_assembly_m'])-baseline['rolling_guide']['center_assembly_m']).tolist()
    return c


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--candidates',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh whole-travel geometry screen required')
    old=json.loads(args.fixture.read_text());candidates=json.loads(args.candidates.read_text())
    if candidates['fixture_sha256']!=hashlib.sha256(args.fixture.read_bytes()).hexdigest():raise ValueError('Identical base fixture required')
    for path,digest in candidates['sources'].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:raise ValueError('Unchanged candidate screening source required')
    lengths=[.6,1.,4.,8.,12.,16.];angles=list(range(-60,61,5));rows=[];began=time.perf_counter();args.output.mkdir()
    for shifts in candidates['survivors']:
        checks=[]
        for length in lengths:
            if time.perf_counter()-began>60:raise RuntimeError('Travel geometry investigation budget')
            c=layout.candidate(geometry_at(old['input'],length),shifts['outward_shift_m'],shifts['side_shift_m'])
            states=layout.inspect(c,angles)
            checks.append(dict(free_span_m=length,failures=[r for r in states if r['hits']],pose_count=len(states)))
        rows.append(dict(**shifts,checks=checks,sampled_housing_clear=not any(r['failures'] for r in checks)))
    result=dict(scope=__doc__,rows=rows,total_pose_count=len(rows)*len(lengths)*len(angles),
        survivors=[{k:r[k] for k in ('outward_shift_m','side_shift_m')} for r in rows if r['sampled_housing_clear']],
        continuous_swept_volume_qualified=False,complete_mount_qualified=False,dynamics_qualified=False,
        fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),candidates_sha256=hashlib.sha256(args.candidates.read_bytes()).hexdigest(),
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(package.__file__),Path(layout.__file__))},wall_s=time.perf_counter()-began)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(survivors=result['survivors'],total_pose_count=result['total_pose_count'],wall_s=result['wall_s'])))


if __name__=='__main__':main()
