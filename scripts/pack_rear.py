"""Summarize rearward displacement at the highest position. Count each survey model once."""
import argparse
from hashlib import sha256
from math import ceil, isfinite
from pathlib import Path
import json
from scripts import pack_adjustment as adjust, rear_motion as motion

ROOT = motion.ROOT
prior,rise = adjust.prior,adjust.rise


def hashes():
    files = ('project/pack-adjustment.json','scripts/pack_rear.py')
    return {**motion.hashes(),**adjust.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def sweep(rows):
    limits = {}
    for row in rows:
        for k,l,h in row:
            if not isfinite(l) or not isfinite(h) or l>=0 or h<=0 or h>rise.LIMIT:
                raise ValueError('Check for new or persistent overlaps')
            limits[k] = max(limits.get(k,0),h)
    threshold = max(limits.values(),default=0)
    mm = ceil(threshold)
    steps = sorted({*range(13),mm,max(mm-1,0)})
    remaining = [v for v in rows if v]
    return dict(n=len(rows),thresholdMm=round(threshold,6),firstMm=mm,
            byNameMm={k:round(v,6) for k,v in sorted(limits.items())},
            cases={str(k):rise.measure(remaining,k) for k in steps})


def survey(data):
    before,grids = data
    report = json.loads((ROOT/'project/pack-adjustment.json').read_bytes())
    reference = json.loads((ROOT/'project/pack-challenge.json').read_bytes())
    if before!=motion.rear_trials.hashes() or report['sources']!=adjust.hashes() or reference['sources']!=prior.hashes():
        raise ValueError('Changed survey controls')
    if set(grids)!={'28','56'} or any(set(grid)!={*reference['poses'],*rise.run.SURVEY}
            or any(len(v)!=5428 for v in grid.values()) for grid in grids.values()):
        raise ValueError('Incomplete survey')
    for k,control in reference['poses'].items():
        rows = prior.pooled([grid[k] for grid in grids.values()])
        if rise.measure(rows,0)!=control['139.3']:
            raise ValueError('Pose mismatch')
    out = {}
    for label,keys in adjust.variants(grids['28']).items():
        groups = [grid[k] for grid in grids.values() for k in keys]
        rows = prior.pooled(groups)
        result = out[label] = sweep(rows)
        result['byMotion'] = {mode:sweep([[v for group in records for v in group[mode]]
                                          for records in zip(*groups,strict=True)]) for mode in rise.MODES}
        for mode in rise.MODES:
            if result['byMotion'][mode]['cases']['0']!=report['estimates'][label]['byMotion'][mode]['atHighest']:
                raise ValueError('Changed motion count')
        if result['cases']['0']!=report['estimates'][label]['atHighest']:
            raise ValueError('Changed joint count')
    return out


def summarize(data):
    group,replay = data
    study = survey(group)
    before,grids = replay
    control = json.loads((ROOT/'project/pack-frames.json').read_bytes())
    if before!=motion.hashes() or set(grids)!={'28','56'} or control['sources']!=rise.pack_frames.hashes():
        raise ValueError('Changed replay')
    results = {}
    for n,rows in grids.items():
        if len(rows)!=102830:
            raise ValueError('Incomplete replay')
        results[n] = {}
        for mode in rise.MODES:
            cases = [v[mode] for v in rows]
            rise.check_control(cases,control['grids'][n]['all'][mode]['bottom'],0)
            results[n][mode] = sweep(cases)
    gap = max([study['both']['firstMm']]+[m['firstMm'] for g in results.values() for m in g.values()])
    ledger = json.loads((ROOT/'project/pack-offset.json').read_bytes())
    return dict(sources=hashes(),survey=study,recorded=results,firstMm=gap,
        standingRearMm={k:round(v['fraction']*gap,5) for k,v in ledger['standing'].items()})


def report():
    before = hashes()
    result = summarize((motion.rear_trials.compute(),motion.compute()))
    if before!=hashes():
        raise ValueError('Changed inputs')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
