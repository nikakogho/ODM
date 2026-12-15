"""One centred 1.90 L sensitivity on the same omitted-frame clock as the earlier box."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess

from scripts import nine_box_frames as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-box-trim.json'
SCOPE = 'project/nine-stock-scope.json'
VOLUME = 1.90
SHAPES = ('short','middle','tall')


def sources():
    pin = prior.sources()
    require(read(prior.OUTPUT)['sources']==pin,'Changed omitted-frame comparison')
    for name,value in read(SCOPE)['sources'].items():
        require(pin.setdefault(name,value)==value,'Conflicting pin '+name)
    for name in (SCOPE,prior.OUTPUT,'scripts/nine_box_trim.py'):
        pin[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    for name,digest in pin.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest()==digest,'Changed input '+name)
    return pin


def trim(box,step):
    scale = (VOLUME/box['litres'])**(1/3)
    require(0<scale<1,'Expected a smaller box')
    inset = [(b-a)*(1-scale)/2 for a,b in zip(box['lo'],box['hi'],strict=True)]
    lo = [a+d for a,d in zip(box['lo'],inset,strict=True)]
    hi = [b-d for b,d in zip(box['hi'],inset,strict=True)]
    mm = [(b-a)*step for a,b in zip(lo,hi,strict=True)]
    require(abs(prod(mm)*1e-6-VOLUME)<1e-10,'Wrong volume')
    return dict(lo=lo,hi=hi,mm=mm,scale=scale,litres=VOLUME)


def scan(profiles,records,box):
    args = dict(tasks=profiles,turns=[r['pose'] for r in records],tests=dict(box=box))
    result = json.loads(subprocess.check_output(['node','-e',prior.WORKER],
        input=json.dumps(args,allow_nan=False),text=True,cwd=ROOT,timeout=100))
    for hit in result['unmatched']+([result['found']] if result['found'] else []):
        r = records[hit['index']]
        hit.update(clip=r['clip'],frame=r['frame'],poseDigest=prior.witness.field.transfer.digest(r['pose']))
    return result


def report():
    pin = sources()
    old = read(prior.OUTPUT)
    stock, = [r for r in read(SCOPE)['rows'] if r['carriedM']==10]
    sampled = max(stock['sampledL'][1:])
    covered = max(stock['boundedL'][1:])
    require(sampled<=covered<VOLUME and stock['allTicksUpperL'] is None,'Changed volume comparison')
    step = read(prior.witness.field.OUTPUT)['refinedStepMm']
    require(old['box']==read(prior.witness.OUTPUT)['box'],'Changed original placement')
    box = trim(old['box'],step)
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    rows = prior.records()
    require(len(rows)==old['eligible'] and prior.witness.field.transfer.digest(
        rows[old['found']['index']]['pose'])==old['found']['poseDigest'],'Different clock')
    result = scan([profiles[s] for s in SHAPES],rows,box)
    hit = result['found']
    screened = {name:len(rows) for name in SHAPES}
    if hit:
        screened[hit['shape']] = hit['index']+1
        for shape in SHAPES[SHAPES.index(hit['shape'])+1:]:
            screened[shape] = 0
        # A scaled, nested box must also have a crossing in its parent volume.
        single = [rows[hit['index']]]
        control = scan([profiles[hit['shape']]],single,old['box'])['found']
        require(control and set(hit['common'])<=set(control['common']) and
                control['poseDigest']==hit['poseDigest'],'Lost enclosing box control')
    else:
        control = None
    require(sources()==pin,'Changed inputs')
    return dict(sources=pin,originalL=old['box']['litres'],box=box,stepMm=step,comparisonM=10,
                largestSampledL=sampled,largestCoveredL=covered,remainingMl=1000*(VOLUME-covered),
                eligible=len(rows),screened=screened,**result,enclosingControl=control,
                scope='Body crossings only. Short, middle, tall in order. First positive interior '
                      'sample on the same body part at both resolutions ends the scan.',
                allTicksUpperL=None,physicalFit=None,loadedMotion=None,continuousClearance=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
