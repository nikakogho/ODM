"""Does independent placement per drawing evade the common-volume rejection?"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_map_bound as limit

ROOT, read, require = limit.ROOT, limit.read, limit.require
OUTPUT = 'project/nine-map-adjust.json'


def sources():
    pin = limit.sources()
    require(pin==read(limit.OUTPUT)['sources'],'Changed fractional test')
    for k in (limit.OUTPUT,'scripts/nine_map_adjust.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report(folder):
    pin = sources()
    study = read(limit.OUTPUT)
    stamp = limit.inputs()
    first,_ = limit.grid.samples()
    extra = limit.transfer.records()
    keys = {k:limit.transfer.digest([p['pose'] for p in extra if p['clip']==k])
            for k in limit.transfer.CLIPS}
    keys['original'] = limit.transfer.digest(first)
    shapes = limit.transfer.SHAPES
    step = study['refinedStepMm']
    masks = {s:{'openTube':set(),'guarded':set()} for s in (*shapes,'common')}
    origins = {r['shape']:r['originMm'] for r in read(limit.grid.OUTPUT)['rows']}
    for shape in shapes:
        for key,digest in keys.items():
            part = json.loads((folder/(shape+'-'+key+'.json')).read_bytes())
            r = part['row']
            require(r['shape']==shape and r['originMm']==origins[shape] and part['key']==digest
                    and part['stamp']==stamp and set(r['byMesh'])=={'28','56'},'Mismatched comparison')
            for v in r['byMesh'].values():
                require(set(v['openTube'])<=set(v['blocked']),'Missing body hits')
                masks[shape]['openTube'].update(v['openTube'])
                masks[shape]['guarded'].update(v['blocked'])
        for k,hits in masks[shape].items():
            masks['common'][k].update(hits)

    rows = []
    for shape,records in masks.items():
        for name,hits in records.items():
            result = limit.bound(limit.FINE,hits)
            whole = limit.grid.solve(limit.FINE,hits,step)['box']
            mask = format(sum(1<<n for n in hits),'x')
            if shape=='common':
                ref, = [r for r in study['rows'] if r['mask']==name and r['cohort']=='combined'
                        and r['dims']==limit.FINE]
                require(ref['blockedHex']==mask and all(ref[k]==v for k,v in result.items()),
                        'Lost common reference')
            rows.append(dict(shape=shape,mask=name,blockedHex=mask,**result,
                             maxLitres=result['maxCells']*step**3/1e6,
                             wholeCells=whole['cells'],wholeL=whole['litres']))
    require(pin==sources(),'Changed evidence')
    return dict(sources=pin,rows=rows,dims=limit.FINE,stepMm=step,nominalL=study['nominalL'],
                installedVolume=None,adjustmentVerified=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,allow_nan=False,indent=2)
        f.write('\n')
