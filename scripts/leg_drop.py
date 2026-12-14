"""Compare paired drawings. Never write recorded marker trajectories."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import numpy as np

from scripts import hand_replay as hand

PROJECT = hand.ROOT / 'project'


def summarize(rows, reference='current'):
    out = dict(n=len(rows))
    for name in rows[0]:
        result = out[name] = {}
        for key, value in rows[0][name].items():
            pairs = [(r[reference][key], r[name][key]) for r in rows]
            if isinstance(value, bool):
                result[key] = dict(total=sum(b for a,b in pairs),
                                   added=pairs.count((False,True)), cleared=pairs.count((True,False)))
            else:
                result[key] = dict(zip(('median','p95','max'),
                    np.percentile([b for a,b in pairs], [50,95,100]).round(5).tolist(), strict=True))
                result[key]['increased'] = sum(b>a+1e-7 for a,b in pairs)
    return out


def report():
    samples = [r for r in hand.inputs() if r.get('scheduled')]
    poses = json.loads(hand.replay.POSES.read_bytes())['poses']
    builds = json.loads((PROJECT/'rig-profiles.json').read_bytes())['profiles']
    frames = ['standing', *poses, *[dict(pose=s['pose'],arms=s['arms']) for s in samples]]
    batches = [frames[i:i+60] for i in range(0,len(frames),60)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = pool.map(lambda batch: hand.worker(batch, Path(__file__).with_suffix('.js')), batches)
        rows = [row for part in parts for row in part]
    if len(rows) != len(frames) or len(samples) != 662:
        raise ValueError('Incomplete motion replay')
    def flat(groups):
        return [case for frame in groups for case in frame]
    offset = 1+len(poses)
    motion = rows[offset:]
    rechecks = []
    for cases,sample in zip(motion,samples,strict=True):
        for p,row in zip(builds,cases,strict=True):
            checks = row.pop('recheck', None)
            if checks is None:
                continue
            for key,entry in checks['original']['28'].items():
                if entry['harness']!=row[key]['harness'] or bool(entry['hits'])!=row[key]['hipBody']:
                    raise ValueError('Hip attribution mismatch')
            rechecks.append(dict(build=p['id'],group=sample['group'],checks=checks))
    result = dict(standing=summarize(rows[0]), typical=summarize(flat(rows[1:offset])),
                  sampled=summarize(flat(motion)),
                  byBuild={p['id']:summarize([r[i] for r in motion]) for i,p in enumerate(builds)},
                  byClip={k:summarize(flat([r for r,s in zip(motion,samples,strict=True) if s['clip']==k]))
                          for k in sorted({s['clip'] for s in samples})},
                  newHipChecks=rechecks)
    result['matchedVsUnchangedSize'] = {
        key:summarize(flat(motion),reference=key)[key+'Matched'] for key in ('quarter','half')}
    for key in ('quarter','half','quarterMatched','halfMatched'):
        if sum(bool(r['checks']['original']['28'][key]['hits']) for r in rechecks)!=result['sampled'][key]['hipBody']['added']:
            raise ValueError('Missing new hip cases')
    baseline = json.loads((PROJECT/'rig-bands.json').read_bytes())
    for stage, group in [('standing','standing'), ('typical','pooled'), ('sampled','sampled')]:
        prev = baseline[group]['inward']['counts']
        for key, old in [('harness','any'),('opposite','opposite'),('panelBody','body'),
                         ('anyBandBody','band'),('overlap','overlap'),('degenerate','degenerate')]:
            if result[stage]['current'][key]['total'] != prev[old]:
                raise ValueError((stage,key,'Changed reference'))
    legs = json.loads((PROJECT/'leg-replay.json').read_bytes())['1.2']['all']
    current = result['sampled']['current']
    if current['pelvis']['total'] != legs['pelvis'] or current['gear']['total'] != 0:
        raise ValueError('Changed pelvis or gear counts')
    return result


if __name__ == '__main__':
    (PROJECT/'leg-drop.json').write_text(json.dumps(report(), indent=2, allow_nan=False)+'\n',
                                       encoding='utf-8', newline='\n')
