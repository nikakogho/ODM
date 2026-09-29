"""Explicit bounded assembly cases; no blanket qualification or hidden reruns."""
import argparse,hashlib,json,time
from pathlib import Path
from scripts import n09_supported_stress as stress,artifact_json


CASES={
    'stop8-time':dict(kind='stop',cells=8,duration=.5,tolerance=1e-9,maximum_step=.0005),
    'sway16':dict(kind='sway',cells=16,duration=1.),
    'release8':dict(kind='brake_release',cells=8,duration=.5),
    'release16':dict(kind='brake_release',cells=16,duration=.5),
    'sway8-held':dict(kind='sway',cells=8,duration=1.,mechanical_jacobian='held'),
    'sway16-held':dict(kind='sway',cells=16,duration=1.,mechanical_jacobian='held'),
    'sway32-held':dict(kind='sway',cells=32,duration=1.,mechanical_jacobian='held'),
    'sway16-held-time':dict(kind='sway',cells=16,duration=1.,mechanical_jacobian='held',tolerance=1e-9,maximum_step=.00025),
    'release8-radau':dict(kind='brake_release',cells=8,duration=.5,method='Radau',interval=.01),
    'release16-radau':dict(kind='brake_release',cells=16,duration=.5,method='Radau',interval=.01),
}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cases',nargs='+',choices=tuple(CASES),required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists() or len(set(args.cases))!=len(args.cases):raise ValueError('Fresh output and unique cases required')
    args.output.mkdir(parents=True);rows=[];start=time.perf_counter();source=stress.sources()
    manifest=dict(cases={name:dict(method='BDF',interval=.05,budget=600.) | CASES[name] for name in args.cases},
        sources=source,driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False))
    for name in args.cases:
        if time.perf_counter()-start>1800:raise RuntimeError('Investigation budget reached; completed files retained')
        print('Starting '+name,flush=True)
        result=stress.run(**manifest['cases'][name]);path=args.output/(name+'.json')
        path.write_text(json.dumps(artifact_json.normalize(result),separators=(',',':'),allow_nan=False))
        rows.append(dict(case=name,completed=result['completed'],conservation_pass=bool(result['conservation_pass']),
            sources_unchanged=result['sources_unchanged'],failure=result['failure'],wall_s=result['wall_s'],artifact_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(rows[-1],flush=True)
    summary=dict(cases=rows,wall_s=time.perf_counter()-start,sources_unchanged=source==stress.sources(),scope='Individual simulations; comparisons and gates remain separate')
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
    raise SystemExit(0 if summary['sources_unchanged'] and all(r['completed'] and r['conservation_pass'] and r['sources_unchanged'] for r in rows) else 1)
