"""Bound the rigid frame-to-box gap over the simulated relative pitch range."""
import argparse
from hashlib import sha256
from heapq import heappop, heappush
import json
from math import cos, sin
from pathlib import Path

import numpy as np

from scripts import nine_row_frame as static, nine_row_motion_cases as cases

ROOT, require, read = static.ROOT, static.require, static.read
OUTPUT = 'project/nine-row-gap.json'
TOL = .002


def sources():
    return {**cases.sources(),'scripts/nine_row_gap.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def layout(frame, order, step, plane):
    boxes = static.rows.geometry(order,step)
    centres = np.array([v['centre'] for v in boxes])-[0.,0.,plane]
    sizes = np.array([v['mm'] for v in boxes])
    require(len(frame)==16 and len(boxes)==9 and [v['index'] for v in boxes]==list(range(9)),
            'Changed frame or boxes')
    # In the lower frame every box point turns about the shared x axis.
    # Radius times angular travel bounds displacement and hence gap change.
    radii = np.linalg.norm(abs(centres[:,1:])+sizes[:,1:]/2,axis=1)
    return frame,centres,sizes,float(max(radii))


def closest(parts, angle):
    fixed,centres,sizes,_ = parts
    c,s = cos(angle),sin(angle)
    spans = fixed @ np.array([[1,0,0],[0,c,s],[0,-s,c]])
    distances = [(*static.frame.levels.box_distance(a,z,centre,sizes[i]),k,i)
                 for k,(a,z) in enumerate(spans) for i,centre in enumerate(centres)]
    gap,t,k,i = min(distances)
    return dict(minBoxMm=gap,fraction=t,span=k,box=i,
                withinRadius=sum(d[0]<=static.frame.levels.LIMIT for d in distances))


def controls():
    archive = read(static.OUTPUT)
    _,fixed,R,_ = static.frame.frame()
    frame = fixed @ R.T
    errors = []
    require(len(archive['rows'])==21 and archive['radiusMm']==static.frame.levels.LIMIT,
            'Changed static controls')
    for row in archive['rows']:
        parts = layout(frame,row['order'],row['stepMm'],row['planeMm'])
        for key,ang in [('start','loadedRad'),('full','endRad')]:
            lower,upper = row[ang]
            check = closest(parts,lower-upper)
            errors.append(abs(row[key]['minBoxMm']-check['minBoxMm']))
            require(check['withinRadius']==row[key]['withinRadius'],'Changed envelope')
    require(max(errors)<1e-8,'Lost static endpoint registration')
    return frame, dict(staticEndpoints=len(errors), maxDifferenceMm=max(errors))


def bound(parts, angles, dt):
    angles = np.asarray(angles,dtype=float)
    require(angles.ndim==1 and len(angles)>0 and np.isfinite(angles).all() and dt>0,
            'Missing or invalid angle history')
    start,end = float(min(angles)),float(max(angles))
    radius = parts[-1]
    seen,work = {},[]
    def evaluate(a):
        if a not in seen:
            seen[a] = closest(parts,a)
        return seen[a]['minBoxMm']
    def bracket(lo,hi):
        # Every angle is at most half the interval from one of its ends.
        lower = min(evaluate(lo),evaluate(hi))-radius*(hi-lo)/2
        heappush(work,(max(0.,lower-1e-9),lo,hi))
    bracket(start,end)
    best = min((evaluate(a),a) for a in (start,end))
    while best[0]-work[0][0]>TOL:
        _,lo,hi = heappop(work)
        mid = (lo+hi)/2
        require(lo<mid<hi and len(seen)<10000,'Unresolved pitch interval')
        best = min(best,(evaluate(mid),mid))
        bracket(lo,mid)
        bracket(mid,hi)
    # A refined angle may lie strictly between observed solver ticks. Keep
    # the upper witness at a recorded tick and distinguish it from the bound.
    j = int(np.argmin(abs(angles-best[1])))
    _,i = min((evaluate(float(angles[k])),k)
              for k in (j,int(np.argmin(angles)),int(np.argmax(angles))))
    lower = work[0][0]
    return dict(samples=len(angles),lastSampleS=(len(angles)-1)*dt,
                rangeRad=[start,end],radiusBoundMm=radius,evaluations=len(seen),
                lowerMm=lower,upperMm=best[0],witness=dict(tick=i,s=i*dt,
                angleRad=float(angles[i]),**seen[float(angles[i])]),
                clearsRadius=lower>static.frame.levels.LIMIT)


def coverage(raw):
    dt = raw['dt']
    result = raw['result']
    if raw['ascent']['stop']:
        end,stop = raw['ascent']['end'],raw['ascent']['stop']
        stage = 'ascent'
    elif result['trip'] is None:
        end,stop,stage = 22.,result['noEstimate'],'reading'
        require(bool(stop),'Missing reason for rejected reading')
    else:
        trip = result['trip']
        end,stop = trip['end'],trip['stop']
        stage = 'complete' if not stop else ('after reading' if result['observed'] else 'before reading')
        require(stop or end==24.,'Truncated return')
    # A failed floor solve emits no angle for the failed tick.
    steps = round(end/dt)
    omitted = int(bool(stop and stop.startswith('Floor solve returned')))
    require(abs(steps*dt-end)<1e-9 and len(raw['rotationRad'])==steps+1-omitted,
            'Unmatched angle count')
    return dict(stage=stage,stop=stop,endS=end)


def analyze(folder, frame, case, dt):
    data = cases.filename(folder,case,dt).read_bytes()
    raw = json.loads(data)
    order,step = cases.CASES[case]
    plane = cases.PLANE
    require((raw['case'],raw['dt'],raw['order'],raw['stepMm'],raw['planeMm'])==
            (case,dt,order,step,plane),'Changed layout or timestep')
    old = read(static.OUTPUT)
    ref, = [r for r in old['rows'] if (r['order'],r['stepMm'],r['planeMm'])==(order,step,plane)]
    np.testing.assert_allclose(raw['body']['upperCentre'],[0.,*ref['upper']],atol=1e-10,rtol=0)
    require(raw['result']['job']==[60,'short',dt,1.9] and
            raw['result']['gearKg']==old['gearKg'],'Incorrect model')
    info = coverage(raw)
    angles = raw['rotationRad']
    parts = layout(frame,order,step,plane)
    lower,upper = ref['loadedRad']
    require(abs(angles[0]-(lower-upper))<1e-8,'Unexpected initial pitch')
    first = closest(parts,angles[0])
    require(abs(first['minBoxMm']-ref['start']['minBoxMm'])<1e-6,'Unexpected initial gap')
    return dict(case=case,dt=dt,order=order,stepMm=step,planeMm=plane,rawHash=sha256(data).hexdigest(),
                **info,startMm=first['minBoxMm'],**bound(parts,angles,dt))


def report(folder):
    pin = sources()
    require(json.loads((folder/'identity.json').read_bytes())==cases.sources(), 'Different solver inputs')
    frame,checks = controls()
    rows = [analyze(folder,frame,case,dt) for case in cases.CASES for dt in cases.STEPS]
    require(pin==sources(),'Changed inputs during analysis')
    return dict(sources=pin,kg=60,shape='short',gearKg=read(static.OUTPUT)['gearKg'],
                frameSegments=16,boxes=9,radiusMm=static.frame.levels.LIMIT,toleranceMm=TOL,
                **checks,rows=rows,
                scope='Fixed segment centrelines to rigid boxes at the shared joint. Bounds cover '
                      'every relative pitch between the observed minimum and maximum '
                      'in each available trace. The witness is a recorded tick. No extrapolation '
                      'past stops or outside the sampled angular range.',
                bodyClearance=None,flexibility=None,pricedDrive=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
