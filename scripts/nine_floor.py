"""Separate first lift, later contact loss, and recovered support in the last second."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_pause as pause

f = pause.f
b,require = f.b,f.require
OUTPUT = 'project/nine-floor.json'


def sources():
    return {**pause.sources(),'scripts/nine_floor.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def gaps(events,first,dt,end):
    """Use solver mode changes, including intervals shorter than the saved plot spacing."""
    times = [round(e['s']/dt) for e in events]
    require(times==sorted(set(times)) and times[0]==0,'Unexpected event order')
    active = round(first/dt)
    window = active+round(.05/dt)
    intervals = []
    for i,e in enumerate(events):
        if e['mode']!='free' or times[i]<=active:
            continue
        stop = times[i+1] if i+1<len(times) else round(end/dt)
        intervals.append((times[i],stop))
    return dict(intervals=intervals,totalMs=1000*dt*sum(z-a for a,z in intervals),
                lateMs=1000*dt*sum(max(0,z-max(a,window)) for a,z in intervals))


def summarize(trip):
    dt = trip['dt']
    require(trip['prefixChecked']==481 and trip['method']=='second' and trip['gearKg']==30
            and trip['mu']==.3,'Different ascent or model')
    info = dict(endS=trip['end'],stop=trip['stop'],events=trip['events'],traceHash=f.h.entry.prior.DIGEST(trip['trace']),
                load=None,stats=trip['stats'])
    if trip['stop'] is not None:
        return info
    first,obs,pauseData = trip['firstTouch']['s'],trip['observation'],trip['pause']
    require(first<22 and [x['s'] for x in trip['samples']]==[22.,22.8] and
            trip['end']==24 and pauseData['count']==1+round(1/dt),'Incomplete approach or hold')
    loss = gaps(trip['events'],first,dt,trip['end'])
    require(abs(loss['lateMs']-1000*obs['freeAfterWindowS'])<1e-6,'Contact duration mismatch')
    initial = trip['initialLoadN']
    final = trip['trace'][-1]
    stats = trip['stats']
    error = max(abs(stats[k]-initial) for k in ('minHoldLoadN','maxHoldLoadN'))
    require(initial>0 and abs(error-pauseData['maxLoadErrorN'])<1e-8 and
            stats['minHoldLoadN']<=final['loadN']<=stats['maxHoldLoadN'],'Incorrect final support')
    a,z = trip['samples']
    info['load'] = dict(firstS=first,startN=initial,endN=final['loadN'],maxErrorN=error,
                        readings=trip['samples'],estimateChangeMm=z['targetMm']-a['targetMm'],
                        endPullN=final['pullN'],endShare=final['loadN']/trip['weightN'],
                        endFraction=final['loadN']/initial,weightN=trip['weightN'],endWallN=final['wallN'],
                        pause=pauseData,loss=loss,edgeShiftMm=obs['edgeShiftMm'],
                        maxLateGapMm=obs['maxGapAfterWindowMm'],first50msNs=obs['impulseNs'],
                        first50msPeakN=obs['peakN'],finalMm=final['riseMm'],
                        curve=[[round(x['s']*1000),round(x['loadN'],3)] for x in trip['trace']
                               if x['s']>=21])
    return info


def extract(folder,job,early):
    kg,shape,dt,branch = job
    path = f.filename(folder/'early' if early else folder,job)
    data = b.read(path)
    result = dict(dt=dt,rawHash=sha256(path.read_bytes()).hexdigest(),ascent=None,trip=None)
    if branch is None:
        f.verify(job,data)
        result['trip'] = summarize(data)
        return result
    require(data['job']==list(job),'Wrong experiment')
    up,trip = data['ascent'],data['trip']
    require((up['kg'],up['profile'],up['dt'])==job[:3] and up['gearKg']==30,'Incorrect input')
    if early:
        baseline = b.read(f.filename(folder,job))['ascent']
        require(baseline['trace'][:41]==up['trace'][:41] and
                up['trace'][40]['s']==1 and baseline['stop']=='ground returned','Changed first second')
    first = next((e['s'] for e in up['events'] if e['mode']=='free'),None)
    result['ascent'] = dict(endS=up['end'],stop=up['stop'],firstFreeS=first,events=up['events'],
                            traceHash=f.h.entry.prior.DIGEST(up['trace']),stats=up['stats'],
                            approach=[[round(x['s']*1000),round(x['gapMm'],6),round(x['loadN'],3)]
                                      for x in up['trace'] if .7<=x['s']<=1.5])
    if trip is None:
        require(up['stop'] is not None,'Missing trip')
    else:
        require(up['end']==12 and up['stop'] is None and len(up['trace'])==481,'Interrupted ascent')
        for x,y in zip(up['trace'][::4],trip['trace'][:121],strict=True):
            require(all(x[k]==v for k,v in y.items()),'Different approach')
        result['trip'] = summarize(trip)
    return result


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==f.sources() and
            b.read(folder/'early'/'identity.json')==pause.sources(),'Changed simulation')
    pairs = []
    for shape,kg in f.h.CORNERS:
        choices = [('old',None),('original',0.),('near',1.9)]
        if (shape,kg)==('short',120):
            choices.append(('earlier',1.9))
        for name,branch in choices:
            runs = [extract(folder,(kg,shape,dt,branch),name=='earlier') for dt in f.r.timed.STEPS]
            stops = [(r['trip'] or r['ascent'])['stop'] for r in runs]
            complete = stops==[None,None]
            pair = dict(shape=shape,kg=kg,name=name,branch=branch,runs=runs,complete=complete,
                        sameStop=stops[0]==stops[1],differences=None)
            if complete:
                a,z = [r['trip']['load'] for r in runs]
                pair['differences'] = {k:abs(a[k]-z[k]) for k in
                                       ('firstS','maxErrorN','endN','first50msNs','first50msPeakN')}
            print(shape,kg,name,stops,flush=True)
            pairs.append(pair)
    require(pin==sources(),'Changed source')
    return dict(sources=pin,pairs=pairs,gearKg=30,friction=.3,fullRange=None,armMotion=None,
                verifiedAdjustment=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(args.folder),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
