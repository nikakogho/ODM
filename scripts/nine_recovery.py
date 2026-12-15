"""Audit matched departures, actual supporting edge, and the full final hold."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_single_cases as single, nine_balance_return as balance

s,b,f,require = single.s,single.b,single.f,single.require
OUTPUT = 'project/nine-recovery.json'
digest = f.h.entry.prior.DIGEST


def sources():
    pin = single.sources()
    base = {k:v for k,v in pin.items() if k not in
            ('scripts/nine_stance_cases.py','scripts/nine_single_cases.py')}
    k = 'scripts/nine_balance_return.py'
    base[k] = sha256((b.ROOT/k).read_bytes()).hexdigest()
    require(b.read(balance.OUTPUT)['sources']==base,'Rebuild static comparisons')
    return {**pin,**base,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                            for k in (balance.OUTPUT,'scripts/nine_recovery.py')}}


def summary(data,prior,job):
    trip = data['trip']
    old = prior['trip']
    require(data['job']==list(job) and data['ascent']==prior['ascent'] and
            trip['prefixChecked']==481 and trip['trace'][:221]==old['trace'][:221] and
            trip['trace'][220]['s']==22 and trip['firstTouch']==old['firstTouch'],
            'Mismatched approach')
    require([e for e in trip['events'] if e['s']<=22]==[e for e in old['events'] if e['s']<=22],
            'Changed floor events')
    out = dict(stop=trip['stop'],endS=trip['end'],load=None,traceHash=digest(trip['trace']),
               prefixHash=digest(trip['trace'][:221]),eventsAfter=[e for e in trip['events'] if e['s']>22],
               last=trip['trace'][-1],stats=trip['stats'])
    if trip['stop'] is not None:
        return out
    dt = job[2]
    pause,stats,obs = trip['pause'],trip['stats'],trip['observation']
    start,final = trip['initialLoadN'],trip['trace'][-1]
    require(trip['end']==24 and final['s']==24 and pause['count']==1+round(1/dt) and
            start==old['initialLoadN'] and trip['weightN']==old['weightN'],'Incomplete hold')
    gap = s.ref.gaps(trip['events'],trip['firstTouch']['s'],dt,trip['end'])
    require(abs(gap['lateMs']-1000*obs['freeAfterWindowS'])<1e-6,'Changed gap duration')
    worst = max(abs(stats[k]-start) for k in ('minHoldLoadN','maxHoldLoadN'))
    require(abs(worst-pause['maxLoadErrorN'])<1e-7,'Inconsistent support')
    out['load'] = dict(endFraction=final['loadN']/start,endN=final['loadN'],initialN=start,
                       minFraction=stats['minHoldLoadN']/start,maxFraction=stats['maxHoldLoadN']/start,
                       errorN=worst,endWallN=final['wallN'],endPullN=final['pullN'],gap=gap,
                       edgeShiftMm=obs['edgeShiftMm'],pause=pause,
                       curve=[[round(1000*x['s']),round(x['loadN'],3)] for x in trip['trace'] if x['s']>=22])
    return out


def compare(folders,pair,row,static):
    job = s.case(pair,row)
    prior = balance.load(folders[0],pair,row)
    direct,observed = [b.read(f.filename(folder,job)) for folder in folders[1:]]
    before = prior['trip']['samples'][0]
    reading = observed['observed']
    reaction = direct['contact']
    require(reaction['mode']=='stick' and reading['loadN']==reaction['loadN']==before['loadN']
            and reading['paidMm']==before['paidMm'] and reading['pullN']==before['pullN']
            and observed['trip']['unusedEstimates'][0]==before and direct['trip']['samples']==[before],
            'Changed reading')
    require(abs(reaction['rearN']+reaction['frontN']-reaction['loadN'])<1e-7
            and reaction[reading['pivot']+'N']>0,'Wrong contact edge')
    cfg,m,_,_ = f.geometry(job)
    place = s.slip.location(m,dict(mode=reading['pivot'],lower=m.flat+reaction['angle'],z=reaction['z']))
    require(abs(place-reading['location'])<1e-9,'Changed observation')
    target = s.select(s.solve(m,cfg,place,.005))['paidMm']
    require(abs(target-reading['estimateMm'])<1e-7,'Unmatched static prediction')
    return dict(dt=job[2],observation=reading,reaction=reaction,
                previous=row['trip']['load']['endFraction'],previousErrorN=row['trip']['load']['maxErrorN'],
                locationDifferenceMm=1000*(place-static['position']),
                staticDifferenceMm=target-static['roots'][static['selected']]['paidMm'],
                singleTargetMm=before['targetMm'],single=summary(direct,prior,job),
                measured=summary(observed,prior,job))


def report(folders):
    pin = sources()
    expected = {k:v for k,v in pin.items() if k not in
                ('scripts/nine_balance_return.py',balance.OUTPUT,'scripts/nine_recovery.py')}
    require(b.read(folders[1]/'identity.json')==expected,'Changed single-reading inputs')
    del expected['scripts/nine_single_cases.py']
    require(b.read(folders[2]/'identity.json')==expected,'Changed stance inputs')
    rows = b.read(balance.OUTPUT)['rows']
    groups = {}
    for pair,row in s.baselines():
        ref, = [x for x in rows if (x['kg'],x['variant'],x['dt'])==(pair['kg'],pair['name'],row['dt'])]
        entry = compare(folders,pair,row,ref)
        groups.setdefault((pair['kg'],pair['shape'],pair['name']),[]).append(entry)
        print(pair['kg'],pair['name'],row['dt'],[(entry[k]['stop'],(entry[k]['load'] or {}).get('endFraction'))
              for k in ('single','measured')],flush=True)
    require(len(groups)==4 and all(len(v)==2 for v in groups.values()) and pin==sources(),
            'Incomplete comparisons')
    return dict(sources=pin,pairs=[dict(kg=kg,shape=shape,variant=variant,runs=runs)
                for (kg,shape,variant),runs in groups.items()],sensorVerified=None,fullRange=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','single','observed','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report((args.baseline,args.single,args.observed)),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
