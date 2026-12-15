"""Check two fixed-centre reductions of the height-specific storage volume."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import cbrt, prod
from pathlib import Path
import subprocess

from scripts import nine_band_replay as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-band-inset.json'
WORKER = prior.WORKER.split('function run(p){')[0]+(ROOT/'scripts/nine_band_inset.js').read_text()
LABEL = 'L / L hand'


def sources():
    pins = prior.sources()
    require(pins==read(prior.OUTPUT)['sources'],'Stale replay')
    for path in (prior.OUTPUT,'scripts/nine_band_inset.py','scripts/nine_band_inset.js'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def scaled(data,litres):
    ratio = cbrt(litres/data['litres'])
    require(0<ratio<1,'Not an inset')
    result = {}
    for name,boxes in data['chosen'].items():
        result[name] = [dict(centerMm=v['centerMm'],halfMm=[ratio*h for h in v['halfMm']]) for v in boxes]
        require(abs(sum(8*prod(v['halfMm']) for v in result[name])/1e6-litres)<1e-12,'Changed volume')
    return result


def group(name,chosen,rows):
    def one(shape):
        out = prior.compute(prior.args_for(shape,rows,chosen[shape]))['out']
        require(out['shape']==shape and out['tested']==1 and out['gearChecks']==18,'Lost test')
        require([v['mesh'] for v in out['rows']]==[28,56] and all(
                len(v['counts'])==30 and set(v['counts'].values())=={2} for v in out['rows']),'Lost surfaces')
        for e in out['events']:
            r = rows[e['index']]
            e.update(clip=r['clip'],frame=r['frame'],poseDigest=prior.DIGEST(r['pose']))
        return out
    with ThreadPoolExecutor(max_workers=3) as pool:
        result = list(pool.map(one,prior.SHAPES))
    stop = any(e['common'] or e['gear'] for r in result for e in r['events'])
    return dict(name=name,tested=1,rows=result,stop=stop)


def certificate(pair,row):
    args = prior.args_for('middle',[row],pair)
    result = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                                cwd=ROOT,text=True,timeout=30))
    require([v['mesh'] for v in result]==[28,56] and all(
        v['depthMm']>.134 and min(v['weights'])>=0 and abs(sum(v['weights'])-1)<1e-10
        for v in result),'Missing hand triangle')
    return result


def report():
    pin = sources()
    data = read(prior.OUTPUT)
    chosen,rows,_ = prior.setup()
    require(chosen==data['chosen'] and prior.DIGEST(rows)==data['omittedHash'],'Changed pose data')
    i = data['testedFrames']-1
    require(i==6765 and [(r['clip'],r['frame']) for r in rows[i:i+2]]==
            [('01_04',3817),('01_04',3818)],'Changed event window')
    control = group('control',chosen,[rows[i]])['rows']
    for now,old in zip(control,data['rows'],strict=True):
        require(now['shape']==old['shape'] and [dict(e,index=i) for e in now['events']]==old['events'],
                'Changed full-size crossing or new preceding event')
    cases = []
    for litres in (1.4,1.3):
        trial = scaled(data,litres)
        first = group('failure',trial,[rows[i]])
        require(not any(r['events'] for r in first['rows']),'Changed original hand check')
        second = group('remaining',trial,[rows[i+1]])
        require(second['stop'] and second['rows'][1]['events'][0]['common']==[LABEL],
                'Expected next-frame crossing was not reproduced')
        cases.append(dict(litres=litres,chosen=trial,groups=[first,second],stopped=True,clear=False))
    smaller = cases[-1]
    pair = smaller['chosen']['middle']
    proof = certificate(pair,rows[i+1])
    event = smaller['groups'][1]['rows'][1]['events'][0]
    require(min(event[k]['hits'][LABEL] for k in ('coarse','fine'))>.134,'Lost depth')
    demand, = [r for r in read(prior.adjust.LIMITS)['rows'] if r['carriedM']==10]
    minimum = min(demand['boundedL'][1:])
    # The longest half-axis recedes fastest when the dimensions scale together.
    longest = max(pair[0]['halfMm'])
    limit = smaller['litres']*(1-.134/longest)**3
    ceiling = 1.29523
    require(limit<ceiling<minimum<=1.29655,'No strict exclusion at the catalogue estimate')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,control=control,cases=cases,inheritedFrames=i,
                remainingUnchecked=len(rows)-i-2,gridUnchecked=data['gridPoses'],
                boundShape='middle',boundFrame=3818,handTriangles=proof,insetMm=.134,
                longestHalfMm=longest,ceilingL=ceiling,minimumL=minimum,targetL=1.29655,
                scope='Uniform scaling only. Fixed drawing-specific centres. First 6765 frames '
                      'inherit exclusion of surface and gear overlaps only. No inherited containment claim.',
                actualPacking=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
