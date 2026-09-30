"""Seal the current reduced supported witness while retaining the failed free-body result."""
import argparse,hashlib,json
from pathlib import Path
from scripts import n06_seal as launch,n07_seal as mission,artifact_json


def run(output):
    if output.exists():raise ValueError('Fresh reduced checkpoint seal required')
    root=Path('work');normal=root/'n10-relocated-supported-v1';tight=root/'n10-relocated-supported-tight-v1'
    repeats=[root/'n10-relocated-hold-replay-v1',root/'n10-relocated-motion-replay-v1']
    sources={str(Path(x.__file__).resolve()):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest() for x in (launch,mission)}
    sources[str(Path(__file__).resolve())]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    files=[normal/'summary.json',tight/'summary.json',root/'n10-current-mission-regression-v2/summary.json',
        root/'n10-released-prefix-check-v1/summary.json',root/'n10-relocated-supported-body-review-v1/summary.json',root/'n10-relocated-free-v1/summary.json']
    docs=[json.loads(p.read_bytes()) for p in files]
    ref=mission.refinement(normal,tight);replay={p.name:mission.continuation(normal,p) for p in repeats}
    eng={p.name:mission.engineering(p) for p in (normal,tight)}
    launch_pair=launch.refinement(root/'n10-relocated-launch-v1',root/'n10-relocated-launch-tight-v1')
    checks=dict(supported_runs=docs[0]['passed'] and docs[1]['passed'],supported_refinement=ref['passed'],
        same_physical_replays=all(r['passed'] for r in replay.values()),engineering=all(all(v.values()) for v in eng.values()),
        initial_and_supported_body_clearance=docs[4]['no_proxy_overlap'],focused_regression=docs[2]['passed'],
        free_rejection_prefix_refined=docs[3]['numerical_comparison_passed'] and not docs[3]['body_geometry_passed'],
        free_mission_not_promoted=not docs[5]['passed'],launch_tolerance_pair=launch_pair['passed'])
    for p in [*repeats,normal,tight,root/'n10-relocated-launch-v1',root/'n10-relocated-launch-tight-v1']:
        for name in ('summary.json','config.json','final-restart.json'):
            f=p/name
            if f.exists():files.append(f)
    result=dict(scope=__doc__,checks=checks,reduced_checkpoint_passed=all(checks.values()),supported_refinement=ref,
        replays=replay,engineering=eng,launch_tolerance_pair=launch_pair,launch_maximum_step_was_not_halved=True,
        mission_refinement_shares_same_launch_prefix=True,
        input_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},tool_sources=sources,
        free_mission_passed=False,complete_actuator_join=False,whole_device_qualified=False,hardware_qualified=False,
        limits='Explicitly supported one-cell/sealed-air/ideal-actuator witness plus verified free-body geometry rejection. Not N09/N10/N11 completion or final machine feasibility.')
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(checks=checks,reduced_checkpoint_passed=result['reduced_checkpoint_passed']),flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.output);raise SystemExit(0 if r['reduced_checkpoint_passed'] else 1)
