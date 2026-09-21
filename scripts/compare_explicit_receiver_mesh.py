"""Recorded-state spatial audit of independently gated explicit trajectories."""
import argparse,copy,hashlib,json,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_affine_mesh as affine,receiver_initial_state as initial
from scripts import receiver_design_inputs as inputs,finite_transfer_metrics as metrics,artifact_json
from scripts.run_selected_regression import sources


def same_initial_problem(coarse,first,fine,second):
    a=artifact_json.normalize(asdict(coarse));b=artifact_json.normalize(asdict(fine))
    n=coarse.base.drive.mechanical.cells;m=fine.base.drive.mechanical.cells
    b['base']['drive']['mechanical']['cells']=n
    if a!=b or n>=m:raise ValueError('Same physical model and strictly finer mesh required')
    left=initial.describe(coarse,first);right=initial.describe(fine,second)
    for key in initial.FIELDS:
        if key in ('cable_gradients','cable_material_velocity_m_s'):
            expected,_=affine.affine_samples(left[key],m)
            if np.max(abs(expected-np.array(right[key])))>1e-12:
                raise ValueError('Same assumed affine initial field required')
        elif left[key]!=right[key]:raise ValueError('Identical non-cable initial values required')
    return True


def observations(manifest,case,sampled):
    if sampled:
        steps=manifest['steps'];interval=manifest['observation_interval_s']
        if type(steps) is not int or steps<1 or type(interval) not in (int,float) or not np.isfinite(interval) or interval<=0:
            raise ValueError('Explicit bounded observation clock required')
        rows=case['samples']
        if len(rows)!=steps+1:raise ValueError('Complete observation sequence required')
        expected=np.arange(steps+1)*interval
    else:
        expected=[0.,manifest['duration_s']]
        rows=[dict(physical=case['initial'],time=0.,modes=None),case['state']]
    if any(type(row['time']) not in (int,float) or not np.isfinite(row['time']) or abs(row['time']-t)>1e-12 for row,t in zip(rows,expected)):
        raise ValueError('Every original observation clock must match its declared schedule')
    if sampled and any(row.get('events') != [] for row in rows):
        raise ValueError('This sampled spatial gate requires explicit empty event histories; event timing needs a separate gate')
    return rows,float(expected[-1])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--runs',type=Path,nargs=2,required=True)
    p.add_argument('--designs',type=Path,nargs=2,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--sampled',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[*a.designs,*[folder/name for folder in a.runs for name in ('manifest.json','summary.json','1e-08.json')]]
    before={**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    models=[inputs.parse(f.read_bytes())[0] for f in a.designs]
    manifests=[json.loads((f/'manifest.json').read_text()) for f in a.runs]
    summaries=[json.loads((f/'summary.json').read_text()) for f in a.runs]
    cases=[json.loads((f/'1e-08.json').read_text()) for f in a.runs]
    if not all(s.get('passed') is True and s['checks']['sources_unchanged'] is True for s in summaries):
        raise ValueError('Two independently passing frozen temporal/split gates required')
    for model,manifest in zip(models,manifests):
        if artifact_json.normalize(asdict(model))!=manifest['model']:raise ValueError('Exact saved physical model required')
    traces=[];horizons=[]
    for manifest,case in zip(manifests,cases):
        rows,horizon=observations(manifest,case,a.sampled);traces.append(rows);horizons.append(horizon)
    if manifests[0]['command']!=manifests[1]['command'] or horizons[0]!=horizons[1] or len(traces[0])!=len(traces[1]):
        raise ValueError('Same command/topology and horizon required')
    # Bookkeeping/test additions may differ; actual existing physics code may not.
    skipped=('run_selected_regression.py','run_rotating_regression.py',Path(__file__).name)
    common=set(manifests[0]['sources'])&set(manifests[1]['sources'])
    physical=[f for f in common if Path(f).suffix=='.py' and not Path(f).name.startswith('test_') and Path(f).name not in skipped]
    if not physical or any(manifests[0]['sources'][f]!=manifests[1]['sources'][f] or hashlib.sha256(Path(f).read_bytes()).hexdigest()!=manifests[0]['sources'][f] for f in physical):
        raise ValueError('Unchanged common physics implementation required')
    same_initial_problem(models[0],traces[0][0]['physical'],models[1],traces[1][0]['physical'])
    errors={key:0. for key in metrics.LIMITS};comparisons=[]
    for first,second in zip(*traces):
        row=metrics.compare_states(models[0].base.drive.mechanical,first['physical'],models[1].base.drive.mechanical,second['physical'])
        errors={key:max(value,row[key]) for key,value in errors.items()}
        comparisons.append(dict(time_s=first['time'],dimensional_errors=row))
    checks={key:value<metrics.LIMITS[key] for key,value in errors.items()}
    checks.update(same_clock=all(abs(x['time']-y['time'])<1e-12 for x,y in zip(*traces)),
        same_modes=all(x['modes']==y['modes'] for x,y in zip(*traces)),
        sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in before.items()))
    report=dict(passed=all(checks.values()),checks=checks,dimensional_errors=errors,source_manifest=before,
        shared_unchanged_implementation_files=len(physical),cells=[m.base.drive.mechanical.cells for m in models],
        horizon_s=horizons[0],compared_observations=len(comparisons),comparisons=comparisons,
        scope='Same affine fresh physical problem with separate temporal/split gates. Spatial agreement at the recorded observations only; not an unsampled continuous-time bound, asymptotic order, equilibrium or hardware validation.')
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8')
    print({k:v for k,v in report.items() if k!='source_manifest'})
    if not report['passed']:raise RuntimeError('Explicit endpoint spatial gate failed')
