"""Centre changes in matched virtual drawings with the wearer and other equipment held fixed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import pack_frames, frame_trials, carried_mass

ROOT = pack_frames.ROOT


def hashes():
    files = ('scripts/pack_offset.py','project/pack-frames.json')
    return {**pack_frames.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def dimensions():
    viewer = np.array(json.loads((ROOT/'project/block-volume.json').read_bytes())['viewerMm'])
    deep = np.array(json.loads((ROOT/'project/block-fit.json').read_bytes())['turned']['mm'])
    _,rise,depth = (deep-viewer)/2
    if min(rise,depth)<=0:
        raise ValueError('Changed control')
    return float(rise),float(depth)


def fractions(ledger):
    carried = ledger['driveAndPowerKg']
    result = {}
    for v in ledger['scenarios']['retained']:
        if abs(v['equipmentKg']-ledger['retainedKg'])>1e-7 or abs(
                v['combinedKg']-v['personKg']-v['equipmentKg'])>1e-7:
            raise ValueError('Changed mass scope')
        result[str(v['personKg'])] = carried/v['combinedKg']
    return result


def stats(a):
    return dict(zip(('min','median','p95','max'),np.percentile(a,[0,50,95,100]).round(5).tolist(),strict=True))


def components(a):
    return dict(right=stats(a[:,0]),up=stats(a[:,1]),rear=stats(-a[:,2]),
                forwardCount=int(np.sum(a[:,2]>1e-7)))


def check(vectors,rise,depth):
    mid,top = vectors[:,0],vectors[:,1]
    delta = top-mid
    if not np.isfinite(vectors).all() or max(np.max(np.abs(np.linalg.norm(mid,axis=1)-depth)),
        np.max(np.abs(np.linalg.norm(delta,axis=1)-rise)),
        np.max(np.abs(np.sum(mid*delta,axis=1))))>1e-7:
        raise ValueError('Unexpected axes or scale')
    return delta


def summarize(data):
    before,_,tags,grids = data
    if before!=frame_trials.hashes():
        raise ValueError('Changed sources')
    study = json.loads((ROOT/'project/pack-frames.json').read_bytes())
    ledger = carried_mass.report()
    rise,depth = dimensions()
    f = fractions(ledger)
    out = dict(sources=hashes(),groupKg=ledger['driveAndPowerKg'],retainedKg=ledger['retainedKg'],
               localMm=dict(rise=rise,depth=depth),standing={},motion={})
    for mass,ratio in f.items():
        out['standing'][mass] = dict(fraction=round(ratio,9),up=round(ratio*rise,5),rear=round(ratio*depth,5))
    for mode in pack_frames.MODES:
        def offsets(grid):
            return np.asarray([v[mode][3:5] for group in grids[grid].values() for v in group],dtype=float)
        v = offsets('28')
        if len(v)!=study['grids']['28']['all']['n'] or v.shape!=(13*len(tags),2,3):
            raise ValueError('Missing motion')
        delta = check(v,rise,depth)
        other = offsets('56')
        check(other,rise,depth)
        diff = np.max(np.abs(other-v))
        if diff>1e-7:
            raise ValueError('Inspect grid dependence')
        out['motion'][mode] = dict(n=len(v),maxGridDifference=round(float(diff),10),
                                   larger=components(v[:,0]),alignment=components(delta),combined=components(v[:,1]))
        if mode=='pivot':
            pivot = v.copy()
        else:
            out['disagreementMm'] = stats(np.linalg.norm(pivot[:,1]-v[:,1],axis=1))
    return out


def report():
    before = hashes()
    result = summarize(frame_trials.compute())
    if hashes()!=before:
        raise ValueError('Changed sources')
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
