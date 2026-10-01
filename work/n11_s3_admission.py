"""Fail-closed admission for the continuous flexible-body mission.

Never replace a missing flexible-state join by exporting only its equilibrium
geometry into the old rigid N04 input, or relabel the supported witness.
"""
import argparse,copy,hashlib,json
from pathlib import Path
from scripts import artifact_json,n04_model as a


def assess(frame,release,geometry,runtime_join=False):
    checks=dict(actual_root_load_path=bool(frame['stiff_interface_supported_by_listed_frame']),
        nonlinear_disturbance_pair=bool(release['passed']),
        sampled_deformed_clearance=bool(geometry['passed']),
        continuous_flexible_state_join=bool(runtime_join))
    return dict(checks=checks,admitted=all(checks.values()),failed_checks=[k for k,v in checks.items() if not v],
        launch_started=False,old_supported_mission_reused_as_free=False,hardware_qualified=False)


def run(output):
    if output.exists():raise ValueError('Fresh S3 admission required')
    root=Path('work');paths=[root/'n11-existing-frame-interface-v1/summary.json',root/'n11-midpoint-release-v2/summary.json',root/'n11-release-geometry-v1/summary.json',root/'n11-light-sections-v1/50x3/input.json',Path(__file__),Path(a.__file__)]
    frame,release,geometry,c=[json.loads(p.read_bytes()) for p in paths[:4]]
    unsupported=copy.deepcopy(c);unsupported['elastic_support']={'schema':'n11-coupled-support-v1','free_coordinates':72}
    rejection=None
    try:a.build(unsupported,backend='reference')
    except ValueError as e:rejection=str(e)
    if rejection is None:raise RuntimeError('Runtime contract changed: review actual flexible-state support before admission')
    result=assess(frame,release,geometry,runtime_join=False)
    result.update(scope=__doc__,runtime_join_probe=dict(input_rejected=True,reason=rejection,omitted_coordinates_if_rigid_export=72),
        next_required_work=['Replace or reinforce the existing frame with explicitly owned material, interfaces and load paths',
            'Recompute coupled static and nonlinear-disturbance results for that actual structure',
            'Implement/validate flexible-state, force, inertia, energy and restart ownership in the mission runtime',
            'Only then run a fresh continuous launch/retrieve/stop/hold prefix and suffix'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['checks'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.output)
