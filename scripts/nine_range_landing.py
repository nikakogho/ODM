"""Integrate all floor contacts on the unchanged 32 m tall return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from itertools import groupby
from math import fsum
from pathlib import Path
from unittest.mock import patch

from scripts import nine_range_motion as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
stock = prior.stock
OUTPUT = 'project/nine-range-landing.json'
WINDOWS = (10,25,50,100,150,200,250,500)


def record(job):
    folder,dt,ref = job
    floor = stock.study.r.floor
    advance = floor.advance
    # The model runs an independent 12 s prefix before its complete replay.
    tick = -round(12/dt)-1
    rows = []
    def capture(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        require(step==dt,'Different step')
        if tick>=round(12/dt):
            rows.append([tick,r['mode'],r['floor'],r['rear'],r['front'],r['wall'],
                         r['gap']*1000,r['work'],r['pull'],r['com'],v[0],paid])
        tick += 1
        return out,r
    with patch.object(floor,'advance',capture):
        bounds = prior.simulate((folder,dt,ref))
    require(tick==round(24/dt)+1,'Different duration')
    with (folder/f'floor-{round(1e6*dt)}.json').open('x',encoding='utf8') as out:
        json.dump(rows,out,allow_nan=False,separators=(',',':'))
    return bounds


def generate(path):
    data = read(prior.OUTPUT)
    require(data['sources']==prior.sources(),'Different carry case')
    ref = data['static']
    folder = path/str(prior.KG)
    folder.mkdir(parents=True)
    (path/'static.json').write_text(json.dumps(ref,allow_nan=False),encoding='utf8')
    jobs = [(folder,dt,ref) for dt in sorted(stock.cases.STEPS)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        bounds = list(pool.map(record,jobs,timeout=1200))
    (path/'bounds.json').write_text(json.dumps(bounds,allow_nan=False),encoding='utf8')


def sources():
    pin = prior.sources()
    require(read(prior.OUTPUT)['sources']==pin,'Changed reference')
    for name in (prior.OUTPUT,'scripts/nine_range_landing.py','scripts/landing_check.py'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pin.setdefault(name,digest)==digest,'Changed source '+name)
    return pin


def integrate(samples,dt,start,end):
    # Each solved force represents the following interval. The terminal
    # sample is useful for comparison only, never as an extra time step.
    require(start<end and end in samples,'Invalid window')
    values = [samples[i] for i in range(start,end)]
    peak = max(values,key=lambda r:r[2])
    impulse = fsum(r[2]*dt for r in values)
    zero = [r for r in values if r[5]==0.]
    return dict(startTick=start,endTick=end,ms=(end-start)*dt*1000,
                impulseNs=impulse,meanN=impulse/((end-start)*dt),
                peakN=peak[2],peakTick=peak[0],firstStepNs=values[0][2]*dt,
                minWallN=min(r[5] for r in values),zeroWallMs=len(zero)*dt*1000,
                rearNs=fsum(r[3]*dt for r in values),frontNs=fsum(r[4]*dt for r in values),
                freeMs=sum(r[1]=='free' for r in values)*dt*1000,
                workJ=fsum(r[7] for r in values))


def summarize(folder,ref):
    dt = ref['dt']
    path = folder/str(prior.KG)
    raw = (path/f'floor-{round(1e6*dt)}.json').read_bytes()
    data = json.loads(raw)
    points = {r[0]:r for r in data}
    t12,t22,t23,t24 = [round(t/dt) for t in (12,22,23,24)]
    require([r[0] for r in data]==list(range(t12,t24+1)),'Missing tick')
    require(all(abs(r[2]-r[3]-r[4])<1e-8 and r[2]>=-1e-8 for r in data),'Sole sum')
    summary = ref['summary']
    original = summary['landing']
    first = next(r[0] for r in data if r[2]>1e-7)
    require(first==original['first']['tick'] and points[first][2]==original['first']['loadN'],
            'Different first touch')
    last = first+round(.5/dt)
    require(last<t22 and all(r[1]!='free' for r in data if r[0]>=last),'Later gap')
    for event in ref['events']:
        tick = round(event['s']/dt)
        if tick>=t12:
            require(points[tick][1:3]==[event['mode'],event['loadN']],'Different event')
    def tick(ms):
        return first+round(ms/1000/dt)
    def span(i,j):
        return integrate(points,dt,i,j)
    windows = [span(first,tick(ms)) for ms in WINDOWS]
    bins = [span(tick(ms),tick(ms+50)) for ms in range(0,250,50)]
    before = windows[WINDOWS.index(50)]
    require(abs(before['impulseNs']-original['impulseNs'])<1e-11
            and before['peakN']==original['peakN']
            and abs(before['workJ']-original['windowFloorWorkJ'])<1e-12,'Changed early landing')
    contacts,gaps = [],[]
    for free,seq in groupby(range(first,last),key=lambda i:points[i][1]=='free'):
        indices = list(seq)
        a,z = indices[0],indices[-1]+1
        if free:
            gaps.append([a,z])
        else:
            contacts.append(span(a,z))
    require(gaps==summary['gaps'] and abs(windows[-1]['freeMs']-summary['freeMs'])<1e-10,
            'Changed interruptions')
    require(max(r[2] for r in data)==ref['stats']['peakReturnLoadN'],'Changed peak')
    require(points[t22][2]==summary['footN'] and
            min(points[i][5] for i in range(t23,t24+1))==ref['pause']['minWallN'],
            'Changed reading or hold')
    def snapshot(i):
        r = points[i]
        return dict(tick=i,s=i*dt,mode=r[1],floorN=r[2],rearN=r[3],frontN=r[4],
                    wallN=r[5],gapMm=r[6],pullN=r[8],paidM=r[11])
    snapshots = [snapshot(i) for i in [tick(ms) for ms in range(0,251,50)]+[last,t22,t23,t24]]
    transfer = span(t22,t23)
    peak = transfer['peakTick']
    # Separate diagnostic on the later peak observed in the coarse run.
    # A change in sole-edge load can occur without any floor interruption.
    def edges(i):
        return tuple(x>1e-7 for x in points[i][3:5])
    changes = [i for i in range(t22+1,t23) if edges(i)!=edges(i-1)]
    wall_gaps = []
    for free,seq in groupby(range(first,t24),key=lambda i:points[i][5]==0.):
        if free:
            indices = list(seq)
            wall_gaps.append([indices[0],indices[-1]+1])
    return dict(dt=dt,rawHash=ref['rawHash'],floorHash=sha256(raw).hexdigest(),summary=summary,
                pause=ref['pause'],firstTick=first,lastTick=last,gaps=gaps,contacts=contacts,
                windows=windows,bins=bins,snapshots=snapshots,floorN=[points[i][2] for i in range(first,last)],
                resumed=span(tick(250),last),toReading=span(first,t22),
                support=[transfer,span(t23,t24)],edgeChangeTicks=changes,wallGaps=wall_gaps,
                peakSamples=[snapshot(i) for i in range(peak-3,peak+4)],
                transferWindow=span(round(22.75/dt),round(22.80/dt)))


def report(folder,control):
    pin = sources()
    repeated = prior.report(folder,control)
    require(json.loads(json.dumps(repeated))==read(prior.OUTPUT),'Unmatched replay or controls')
    rows = [summarize(folder,r) for r in repeated['rows']]
    require([r['dt'] for r in rows]==[.00025,.0005] and pin==sources(),'Grid or sources changed')
    return dict(sources=pin,rows=rows,physicalFit=None,peakConverged=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--control',type=Path,default=ROOT/'tmp/tall-533')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.folder and args.output:
        result = report(args.folder,args.control)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
