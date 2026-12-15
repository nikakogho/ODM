"""Compare a limited virtual stop with the original interruption at two time steps."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import limited_stop_cases as replay

energy,loss,require,read,ROOT = replay.energy,replay.loss,replay.require,replay.read,replay.ROOT
OUTPUT = 'project/limited-stop.json'


def sources():
    return {**replay.sources(),'scripts/limited_stop.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def first_low(log,row):
    post = read(log)['post']
    require(loss.low.DIGEST(post)==row['postHash'],'Changed vertical history')
    t,y,vy,*_ = np.array(post).T
    i = int(np.flatnonzero((vy[:-1]<0)&(vy[1:]>=0))[0])
    j = i if y[i]<y[i+1] else i+1
    return dict(timeS=float(t[j]-t[0]),dropMm=float((y[0]-y[j])*1000))


def measure(folder,archive,dt,hashes):
    fine = dt==loss.extra.PLAN['dt']
    name = f'120-0-{round(dt*1e6)}'
    path = (folder/'loss' if fine else folder)/(name+'.json')
    prior = (archive/'fine' if fine else archive)/'loss'/(name+'.energy.npz')
    baseline = read(loss.OUTPUT)
    ref = baseline['control'] if fine else loss.cases.reference(120,dt)
    original, = [r for r in baseline['rows'] if r['kg']==120 and r['dt']==dt]
    archived, = [r for r in read(energy.OUTPUT)['rows']
                 if r['mode']=='loss' and r['kg']==120 and r['dt']==dt]
    packet = read(path)
    raw = packet['raw']
    if not raw['execution_completed']:
        # A watchdog expiry before the event cannot provide any stopping data.
        old = read(prior.parent/(name+'.json'))['raw']
        frames = raw['frames']
        require(packet['hashes']==hashes and packet['sources']==(loss.extra.sources() if fine else loss.cases.sources())
                and packet['plan']==loss.cases.PLAN and raw['dt_s']==dt
                and raw['failure']=='TimeoutError: 10 minute case budget'
                and raw['last_tick']==frames[-1]['tick'] and frames[-1]['elapsed_s']<ref['peakDownS']
                and raw['fault_time_s']==ref['peakDownS'] and raw['inputs']==old['inputs']
                and raw['initialization']==old['initialization'] and frames==old['frames'][:len(frames)]
                and loss.low.DIGEST(old['frames'])==original['framesHash'],'Unexpected incomplete run')
        return dict(kg=120,dt=dt,triggerS=ref['peakDownS'],failure=raw['failure'],
                    matchedFrames=len(frames),endS=frames[-1]['elapsed_s'],lastTick=raw['last_tick'],
                    prefixHash=loss.low.DIGEST(frames),dropMm=None,passed=False),None
    row,outcome = loss.measure(path,hashes,ref,fine)
    require(original['prefixHash']==row['prefixHash'] and original['framesHash']==archived['framesHash'],
            'Unmatched approach')
    summary = raw['summary']
    require(not summary['mechanical_limiter_ever_tripped'] and not summary['clutch_unlock_occurred']
            and all(v['clutch_locked'] for f in raw['frames'] for v in f['lines'].values()),
            'Disconnected path would bypass the ceiling')
    with np.load(prior,allow_pickle=False) as saved:
        old = saved['trace']
        require(tuple(saved['columns'])==energy.cases.COLUMNS and
                sha256(old.tobytes()).hexdigest()==archived['traceHash'],'Stale baseline')
    with np.load(path.with_suffix('.cap.npz'),allow_pickle=False) as saved:
        new,times = saved['trace'],saved['clipped']
        require(json.loads(str(saved['identity']))==replay.sources() and float(saved['dt'])==dt
                and tuple(saved['columns'])==energy.cases.COLUMNS and np.isfinite(new).all()
                and str(saved['raw'])==sha256(path.read_bytes()).hexdigest(),'Unmatched energy trace')
    first = round(times[0]/dt)
    event = round(row['triggerS']/dt)
    require(first>=event and np.array_equal(times,np.repeat(new[first:,0],2)),
            'Expected both axes to reach and retain the ceiling')
    require(np.array_equal(old[:first],new[:first]),'Earlier change in motion or drive work')
    data = dict(zip(energy.cases.COLUMNS,new.T,strict=True))
    audit = energy.audit(data,raw,dt)
    interrupted = energy.window(data,dt,row['triggerS'],row['endS'])
    sides = {}
    for side in energy.cases.SIDES:
        work = data[side+'_brake_work_j'][event:]
        angle = data[side+'_angle'][event:]
        friction = data[side+'_motor_friction_j'][event:]
        require(np.all(angle<=0) and max(abs(friction-1.728*abs(angle)))<1e-12,
                'Recheck within-step travel')
        mismatch = work-replay.LIMIT*np.abs(angle)
        require(min(work)>=0 and max(mismatch)<1e-10 and max(abs(mismatch[first-event:]))<1e-10,
                'Brake work does not respect the ceiling')
        moving = np.flatnonzero(abs(angle)>1e-12)
        require(len(moving)>0 and moving[-1]>first-event,'No motion under the ceiling')
        sides[side] = dict(workJ=float(work.sum()),angleRad=float(-angle.sum()),
                          lastMotionS=float((moving[-1]+1)*dt),maxStepErrorJ=float(max(mismatch)))
    row['firstLow'] = first_low(path.with_suffix('.loss'),row)
    row['oldFirstLow'] = first_low(prior.parent/(name+'.loss'),original)
    row['requestFullS'] = row.pop('brakeFullS')
    row.update(unchangedSteps=first,firstLimitAfterS=float(times[0]-row['triggerS']),
               traceHash=sha256(new.tobytes()).hexdigest(),originalHash=archived['traceHash'],
               auditError=max(audit.values()),sides=sides,oldBrakeJ=archived['periods']['interrupted']['brakeJ'],
               brakeJ=interrupted['brakeJ'],batteryJ=interrupted['netBatteryJ'],
               changes={k:row[k]-original[k] for k in
                        ('dropMm','finalDropMm','dropAtS','peakTensionN','peakSpeed','minPointN')})
    return row,outcome


def report(folder,archive):
    pin = sources()
    hashes,_,_ = energy.cases.runs.inputs()
    results = [measure(folder,archive,dt,hashes) for dt in (.00025,.000125)]
    rows = [r for r,o in results if o is not None]
    incomplete = [r for r,o in results if o is None]
    require(rows,'No completed stops')
    pair = None if incomplete else loss.compare(*rows,*(o for r,o in results))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,limitNm=replay.LIMIT,rows=rows,incomplete=incomplete,pair=pair)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['folder','archive','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder,args.archive)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
