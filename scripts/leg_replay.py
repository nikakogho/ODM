"""Replay sampled leg crossings by source pose group, retaining aggregates only."""
from concurrent.futures import ThreadPoolExecutor
import json

from scripts import leg_conflicts as legs, rig_replay

PROJECT = legs.rig.PROJECT


def report():
    _, samples = rig_replay.sample()
    if len(samples) != 662:
        raise ValueError('Changed motion sample')
    frames = [(group, pose) for _, group, pose in samples]
    ratios = (1, 1.2, 1.3)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = pool.map(legs.worker, (dict(ratio=r, frames=frames) for r in ratios))
    data = dict(zip(map(str, ratios), results, strict=True))
    for entry in data.values():
        if len(entry['byGroup']) != 16 or legs.merge(list(entry['byGroup'].values())) != entry['all']:
            raise ValueError('Missing group or totals mismatch')
    ref = json.loads((PROJECT/'rig-bands.json').read_bytes())['sampled']
    base = data['1.2']['all']
    if base['n'] != ref['n'] or base['bands'] != ref['inward']['counts']['opposite']:
        raise ValueError('Earlier replay mismatch')
    for side in ('left', 'right'):
        if base[side]['total'] != ref['inward']['parts'][side[0].upper()+' thigh band']:
            raise ValueError('Earlier body counts changed')
    return data


if __name__ == '__main__':
    (PROJECT/'leg-replay.json').write_text(json.dumps(report(), indent=2)+'\n',
                                           encoding='utf-8', newline='\n')
