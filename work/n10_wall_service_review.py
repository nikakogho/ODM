"""Separate, source-bound review of an unchanged physical service receipt.

No trajectory is regenerated and the original receipt is never overwritten.
This does not convert a failed integration/mission into a passing one.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts import n10_scalar_release_window as window, artifact_json

ROOT = Path(__file__).resolve().parents[1]


def thermal_observations(result):
    p = result['model']['caliper_bank']
    gas, walls = [], []
    for row in result['frames']+result['samples']:
        g = p['supply']['caliper']
        cv = g['gas_constant']/(g['gamma']-1.)
        y = row['bank_state']
        # Owned ideal-gas stores: tank, manifold, then each chamber m/U pair.
        indices = [0, 2]+[5+8*i for i in range(p['supply']['count'])]
        values = []
        for i in indices:
            if not math_is_positive(y[i]) or not math_is_positive(y[i+1]):
                raise ValueError('Positive finite gas mass and internal energy required')
            values.append(y[i+1]/(y[i]*cv))
        gas.append(values)
        walls.append(row['bank']['wall_temperature_K'])
    gas, walls = np.asarray(gas), np.asarray(walls)
    if gas.size == 0 or walls.shape != (len(gas), 2) or not np.all(np.isfinite(gas)) or not np.all(np.isfinite(walls)):
        raise ValueError('Complete finite gas/wall observation history required')
    return dict(maximum_sampled_gas_K=gas.max(axis=0).tolist(), minimum_sampled_gas_K=gas.min(axis=0).tolist(),
        maximum_sampled_wall_K=walls.max(axis=0).tolist(), minimum_sampled_wall_K=walls.min(axis=0).tolist(),
        sampled_all_gas_below_373_15_K=bool(gas.max() <= 373.15),
        sampled_vessel_gas_within_263_15_to_373_15_K=bool(gas[:,:2].min() >= 263.15 and gas[:,:2].max() <= 373.15))


def math_is_positive(value):
    return type(value) in (int, float) and np.isfinite(value) and value > 0


def assess(original):
    result = copy.deepcopy(original)
    result['sampled_release_window'] = window.assess(original)
    result.update(thermal_observations(original))
    result['checks']['sampled_release_window'] = result['sampled_release_window']['passed']
    # Vessel rating is a physical acceptance gate. The all-caliper-gas limit
    # remains a conservative screen, NOT a known caliper assembly rating.
    result['checks']['sampled_vessel_temperature'] = result['sampled_vessel_gas_within_263_15_to_373_15_K']
    result['checks']['conservative_sampled_gas_temperature'] = result['sampled_all_gas_below_373_15_K']
    result['passed'] = bool(original['passed'] and original['failure'] is None and original['terminal'] is None and all(result['checks'].values()))
    result['hardware_qualified'] = False
    result['postprocessing_scope'] = __doc__
    return result


def run(source, output):
    if output.exists(): raise ValueError('Fresh review output required')
    data = source.read_bytes()
    original = json.loads(data)
    # No historical-source waiver for this review; every producing source must
    # still exist unchanged. Extra review sources are tracked independently.
    for name, digest in original['source_manifest'].items():
        p = Path(name); p = (p if p.is_absolute() else ROOT/p).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError('Changed or nonrepository physical receipt source: '+name)
    files = [Path(__file__), Path(window.__file__), Path(artifact_json.__file__)]
    before = {str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    result = assess(original)
    result.update(review_input=dict(path=str(source.resolve()), sha256=hashlib.sha256(data).hexdigest()), review_source_manifest=before)
    unchanged = source.read_bytes() == data and all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p,h in before.items())
    result['checks']['review_sources_unchanged'] = unchanged
    result['passed'] = result['passed'] and unchanged
    output.mkdir(parents=True)
    (output/'summary.json').write_text(artifact_json.dumps(result), encoding='utf-8')
    print(dict(passed=result['passed'], checks=result['checks']), flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('source', type=Path); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); raise SystemExit(0 if run(args.source, args.output)['passed'] else 1)
