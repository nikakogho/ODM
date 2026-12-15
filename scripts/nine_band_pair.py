"""Retest a single lower pair after adding the seven observed thigh band frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_offset_guard as guard, nine_offset_cut as cut

prior = guard.prior
base = prior.base
ROOT,read,require = guard.ROOT,guard.read,guard.require
OUTPUT = 'project/nine-band-pair.json'


def selection(records):
    original = read(base.OUTPUT)
    previous = read(guard.OUTPUT)
    hits = [r for r in previous['rows'] if r['shape']=='tall'][0]['rows']
    require(len(hits)==2 and hits[0]['events']==hits[1]['events'],'Changed failures')
    keys = [(e['clip'],e['frame']) for e in hits[0]['events']]
    require(keys==[('01_02',i) for i in cut.FRAMES],'Changed clock')
    poses = [r['pose'] for r in records if (r['clip'],r['frame']) in keys]
    require(len(poses)==7,'Missing records')
    data, = [s for s in original['rows'] if s['shape']=='common' and s['mask']=='guarded']
    before = int(data['blockedHex'],16)
    mask = before
    surface = int(next(r['blockedHex'] for r in original['rows']
                       if r['shape']=='common' and r['mask']=='surface'),16)
    individual = {r['shape']:int(r['blockedHex'],16) for r in original['rows']
                  if r['mask']=='guarded' and r['shape']!='common'}
    additions = {k:0 for k in ('body','gear','harness')}
    details = []
    for shape in base.transfer.SHAPES:
        args = base.args_for(shape,poses)
        extra = json.loads(subprocess.check_output(['node','-e',base.WORKER],cwd=ROOT,text=True,
                                                   input=json.dumps(args,allow_nan=False),timeout=30))
        require(extra['shape']==shape and set(extra['byMesh'])=={'28','56'},'Missing drawing')
        for n,v in extra['byMesh'].items():
            bits = int(base.encode(v['blocked']),16)
            mask |= bits
            added = {}
            individual[shape] |= bits
            for k in additions:
                hit = int(base.encode(v[k]),16)
                surface |= hit
                additions[k] |= hit&~before
                added[k] = (hit&~before).bit_count()
            details.append(dict(shape=shape,mesh=int(n),newCells=(bits&~before).bit_count(),**added))
    require(mask==individual['short']|individual['middle']|individual['tall'] and not surface&~mask,
            'Changed shared exclusion')
    data['blockedHex'] = format(mask,'x')
    pair = prior.pair(original,'guarded')
    return dict(pair=pair,blockedHex=data['blockedHex'],details=details,newCells=(mask&~before).bit_count(),
                gridPoses=original['poses']+7,individual={k:format(v,'x') for k,v in individual.items()},
                surfaceHex=format(surface,'x'),newByPart={k:v.bit_count() for k,v in additions.items()},
                newGuardOnly=(mask&~before&~surface).bit_count())


def sources():
    pin = cut.sources()
    require(read(cut.OUTPUT)['sources']==pin,'Changed band comparison')
    for k in (cut.OUTPUT,'scripts/nine_band_pair.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    source = read(base.OUTPUT)
    old = read(prior.OUTPUT)
    records = prior.records()
    require(all(k not in base.MISSED for k in [('01_02',i) for i in cut.FRAMES]),
            'Overlapping extra samples')
    result = selection(records)
    before, = [r for r in old['rows'] if r['mask']=='guarded']
    original = prior.pair(source,'guarded')
    require(all(before[k]==v for k,v in original.items()),'Original pair changed')
    litres = result['pair']['litres']
    inventory = read(cut.space.OUTPUT)['rows']
    comparisons = []
    for row in inventory:
        entry = dict(basis=row['basis'])
        for k in ('sampled','covered','lighter'):
            need = 2*row[k+'Ml']/1000
            entry[k+'L'] = need
            entry[k+'RoomMl'] = (litres-need)*1000
        comparisons.append(entry)
    labels = [v for v in comparisons if v['basis']!='ideal']
    threshold = min(v['sampledL'] for v in labels)
    require(len(labels)==3 and litres<threshold and litres<min(v['coveredL'] for v in labels),
            'Comparison no longer stops before the full replay')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,**result,**base.settings(),dims=source['dims'],offsets=source['offsets'],
                priorL=original['litres'],extraClip='01_02',extraFrames=cut.FRAMES,
                comparisons=comparisons,lowestSampledL=threshold,
                fullReplay=None,actualPacking=None,physicalFit=None,
                scope='Shared x-reflected whole-cell boxes in the original pelvis grid. '
                      'The largest pair fell below every 10 m catalogue comparison. '
                      'No further pose replay or relocation was attempted.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
