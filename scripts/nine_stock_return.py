"""Reconstruct the flat-wall transition and landing gaps from retained records."""
import argparse
from hashlib import sha256
import json
from math import cos, sin
from pathlib import Path

from scripts.nine_inventory_runs import ROOT, read, require

OUTPUT = 'project/nine-stock-return.json'
MOTION = 'project/nine-stock-motion.json'
BODY = 'project/nine-stock-moments.json'
POSTURE = 'project/posture-path.json'


def sources():
    names = [MOTION,BODY,POSTURE,'project/nine-tall-motion.json','scripts/nine_stock_return.py',
             'scripts/nine_inventory_runs.py','scripts/nine_stock_motion.py','scripts/floor_return.py',
             'scripts/sole_slip.py','scripts/pitch_balance.py','scripts/nine_stance.py',
             'scripts/nine_expand_cases.py','scripts/nine_tall_motion.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}


def gaps(events):
    """Return closed free intervals after the first floor contact on descent."""
    require(all(a['s']<b['s'] for a,b in zip(events,events[1:])),'Nonmonotone events')
    landed = False
    result = []
    for i,e in enumerate(events):
        if e['s']<12:
            continue
        if e['mode']!='free':
            landed = True
        elif landed:
            require(i+1<len(events) and events[i+1]['mode']!='free','Open floor gap')
            result.append(round((events[i+1]['s']-e['s'])*1000,9))
    require(landed,'No return contact')
    return result


def forward(v,a):
    return v[-2]*sin(a)+v[-1]*cos(a)


def boundaries(m):
    # Flat rear coordinate at first compression. Moving the lower COM
    # translates both the tip and the joint, cancelling in this difference.
    return [m['wall']+m['sole'][0][1]+forward(m['lower'],m['flat'])-forward(t,m['flat'])
            for t in m['tips']]


def check(a,b):
    require(abs(a-b)<1e-8,'Different reconstruction')


def audit(path,record,m,expected):
    blob = path.read_bytes()
    require(sha256(blob).hexdigest()==record['rawHash'],'Changed archive')
    data = json.loads(blob)
    result = data['result']
    reading,trip = result['observed'],result['trip']
    dt = data['dt']
    require(result['job']==[120,'tall',dt,1.9] and dt==record['dt'] and
            reading==record['reading'] and result['events']==record['events']
            and data['body']==record['body'] and data['case']=='revised','Changed job')
    for key in ('lowerKg','upperKg','lowerInertia','upperInertia','upperCentre','lowerCentre'):
        value = data['body'][key]
        if isinstance(value,list):
            for a,b in zip(value,expected[key],strict=True):
                check(a,b)
        else:
            check(value,expected[key])
    actual,guess = reading['location'],reading['usedM']
    limits = boundaries(m)
    def force(x):
        return m['stiffness']*sum(max(0,x-v) for v in limits)
    flat, = [t for t in reading['targets'] if t['pose']['mode']=='flat']
    pose = flat['pose']
    check(pose['lower'],m['flat'])
    check(force(guess),sum(pose['rows']))
    pos = record['positionCheck']
    for group,x in [('actual',actual),('inferred',guess)]:
        target, = [t for t in pos[group] if t['mode']=='flat']
        check(force(x),target['wallN'])
        require(all(t['reasons']==['off wall'] for t in pos[group] if t['mode']=='rear'),
                'Rear branch changed')
    foot = pose['z']+pose['contact']
    span = m['sole'][1][1]-m['sole'][0][1]
    require(guess<foot<guess+span and abs(pose['horizontal'])<=.3*pose['ground']
            and abs(pose['upper']-pose['lower'])<m['limit'],'Different rejection')
    intervals = gaps(result['events'])
    summary = record['summary']
    check(sum(intervals),summary['freeMs'])
    stats = ('maxCurrentA','maxBusA','maxTrackMm')
    complete = None
    if trip is None:
        require(result['noEstimate']==summary['stop']=='No unique final equilibrium' and
                summary['endS']==22 and force(actual)==force(guess)==0,'Lost stopped control')
    else:
        pause = trip['pause']
        require(trip['stop'] is None and trip['end']==summary['endS']==24 and
                pause['count']==round(1/dt)+1 and pause['minWallN']>0,'Incomplete hold')
        obs = trip['observation']
        require(obs['windowS']==.05 and obs['first']['edge']=='front','Changed contact window')
        rear,front = obs['edgeShiftMm']
        check(rear,front)
        # The initial flat stance touches the first wall row. The saved
        # shift of both edges independently recovers the final sample.
        check(force(min(limits)+rear/1000),trip['trace'][-1]['wallN'])
        complete = dict(firstEdge=obs['first']['edge'],edgeShiftMm=rear,
                        first50msImpulseNs=obs['impulseNs'],first50msPeakN=obs['peakN'],
                        finalWallN=trip['trace'][-1]['wallN'],holdTicks=pause['count'],
                        maxGapAfterWindowMm=obs['maxGapAfterWindowMm'],
                        **{k:trip['stats'][k] for k in (*stats,'peakReturnLoadN','maxSlideMps',
                                                        'minHoldLoadN','maxHoldLoadN')})
    return dict(rawHash=record['rawHash'],locationM=actual,inferredM=guess,
                trueMarginMm=1000*(actual-min(limits)),inferredMarginMm=1000*(guess-min(limits)),
                trueWallN=force(actual),inferredWallN=force(guess),inferredRearMarginMm=1000*(foot-guess),
                inferredFrontMarginMm=1000*(guess+span-foot),loadedRootWallN=reading['roots'][0]['wallN'],
                gapsMs=intervals,freeMs=sum(intervals),firstTouchS=summary['firstS'],
                stop=summary['stop'],endS=summary['endS'],complete=complete,
                minHoldWallN=None if trip is None else trip['pause']['minWallN'],
                ascent={k:data['ascent']['stats'][k] for k in stats})


def report(original,trial):
    pin = sources()
    model, = [r['model'] for r in read(POSTURE)['cases'] if r['profile']=='tall' and r['kg']==120]
    launch = read(MOTION)
    rows = []
    for dt in (.00025,.0005):
        body, = [r for r in read(BODY)['rows'] if (r['kg'],r['shape'],r['stepMs'])==(120,'tall',dt*1000)]
        pair = {}
        for tag,folder,group in [('original',original,'control'),('lighter',trial,'rows')]:
            rec, = [r for r in launch[group] if r['dt']==dt and r['kg']==120]
            pair[tag] = audit(folder/'120'/f'revised-{round(dt*1e6)}.json',rec,model,body[tag])
        require(pair['original']['rawHash']==body['rawHash'],'Unmatched baseline')
        rows.append(dict(stepMs=dt*1000,**pair))
    require(pin==sources(),'Source changed')
    return dict(sources=pin,rows=rows,boundariesM=boundaries(model),stiffnessNPerM=model['stiffness'],
                physicalFit=None,rangeValidated=None,
                scope='Saved tall 120 kg jobs only. The flat target and the timed hold are distinct. '
                      'Old holds were never simulated. No intervention or additional solver runs.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original',type=Path,default=ROOT/'tmp/tall-533')
    parser.add_argument('--trial',type=Path,default=ROOT/'tmp/stock-motion/first')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.original,args.trial)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
