"""Preserve failed lower-ceiling replays without assuming a rebound or a stop."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import lower_stop as prior, small_stop_cases as cases, twenty_stop_cases as twenty
from scripts import small_brake as prices

cap,ROOT,read,require = prior.cap,prior.ROOT,prior.read,prior.require
OUTPUT = 'project/small-stop.json'
STEP = prior.run.STEP


def sources():
    pin = prior.sources()
    require(pin==read(prior.OUTPUT)['sources'] and prices.report()==read(prices.OUTPUT),
            'Prior controls or prices changed')
    files = [prior.OUTPUT,prices.OUTPUT,'scripts/small_stop.py','scripts/twenty_stop_cases.py']
    return {**pin,**cases.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def review(folder,limit,hashes,baseline,original):
    identity = prior.run.sources() if limit==prior.run.LIMIT else cases.sources()
    require(read(folder/'experiment.json')==dict(limitNm=limit,dt=STEP,sources=identity),
            'Changed ceiling identity')
    path = folder/(prior.NAME+'.json')
    raw = read(path)['raw']
    ref = cap.loss.cases.reference(120,STEP)
    completed = raw['execution_completed']
    if completed:
        row,_ = cap.loss.measure(path,hashes,ref)
        row.pop('plot')
    else:
        # The failed step requested torque, but there is no completed energy
        # step for it. Preserve the observed prefix without assigning a stop.
        raw,post,_,timeline = cap.loss.load(path,hashes,cap.loss.cases.sources())
        trigger = ref['peakDownS']
        tick = round(trigger/STEP)
        frames = [v for v in raw['frames'] if v['elapsed_s']<trigger]
        require(limit==16 and raw['failure']=='EnergyError: Finite line inventory exhausted; end-stop impact not modeled'
                and raw['dt_s']==STEP and raw['fault_time_s']==post['faultAt']==trigger
                and raw['fault_requested']==cap.loss.cases.PLAN['event']
                and cap.loss.low.DIGEST(raw['inputs'])==ref['inputHash'],'Unexpected failure')
        timeline_post = np.array(post['post'])
        require(np.array_equal(timeline_post[:,0],timeline['time_s'][tick:]),
                'Changed failed prefix')
        excess = cap.loss.check_trace(timeline,tick,STEP)
        require(bool(excess),'Check numerical status of the incomplete run')
        saved = [v for v in raw['frames'] if trigger<=v['elapsed_s']<=trigger+.60]
        require(len(saved)>=29 and saved[0]['tick']-tick<=80 and
                tick+round(.60/STEP)-saved[-1]['tick']<=80,'Missing frame checks')
        for v in saved:
            i = v['tick']-tick
            np.testing.assert_allclose(timeline_post[i,:3],
                [v['elapsed_s'],v['com_m'][1]-raw['frames'][0]['com_m'][1],
                 v['com_velocity_m_per_s'][1]],rtol=0,atol=1e-9)
        row = dict(kg=120,dt=STEP,triggerS=trigger,startMm=1000*timeline_post[0,1],
                   startDownSpeed=-timeline_post[0,2],prefixHash=cap.loss.low.DIGEST(frames),
                   postHash=cap.loss.low.DIGEST(post['post']),endS=timeline_post[-1,0],
                   dropMm=None,finalSpeed=None,passed=False,firstExcessS=excess,
                   energy={k:raw['energy'][k] for k in cap.loss.low.pulse.LIMITS},
                   checks=dict(completed=False,numerical=False,fault_descent=False))
    for key in ('kg','dt','triggerS','startMm','startDownSpeed','prefixHash'):
        require(row[key]==baseline[key],'Changed approach '+key)
    log = read(path.with_suffix('.loss'))
    t,y,vy,_,spin,speed = np.array(log['post']).T
    with np.load(path.with_suffix('.cap.npz'),allow_pickle=False) as data:
        trace = data['trace']
        clipped = data['clipped']
        require(tuple(data['columns'])==cap.energy.cases.COLUMNS and np.isfinite(trace).all()
                and json.loads(str(data['identity']))==cap.replay.sources()
                and str(data['raw'])==sha256(path.read_bytes()).hexdigest(),'Changed trace')
    event = round(row['triggerS']/STEP)
    first = round(clipped[0]/STEP)
    require(event<=first<len(trace) and np.array_equal(original[:first],trace[:first]) and
            np.array_equal(trace[event:,0],t[:-1] if completed else t),'Changed trajectory before limit or missing samples')
    if not completed:
        require(np.array_equal(clipped[-2:],np.repeat(len(trace)*STEP,2))
                and raw['last_tick']==len(trace)+1,'Unmatched failed step')
        clipped = clipped[:-2]
    require(np.array_equal(clipped,np.repeat(trace[first:,0],2)),'Unexpected limit changes')
    signals = dict(zip(cap.energy.cases.COLUMNS,trace.T,strict=True))
    audit = cap.energy.audit(signals,raw,STEP) if completed else None
    work = []
    for side in cap.energy.cases.SIDES:
        brake = signals[side+'_brake_work_j'][event:]
        angle = np.abs(signals[side+'_angle'][event:])
        friction = signals[side+'_motor_friction_j'][event:]
        require(max(abs(friction-1.728*angle))<1e-10 and min(brake)>=0,'Travel changed')
        err = brake-limit*angle
        require(max(err)<1e-9 and max(abs(err[first-event:]))<1e-9,'Unexpected brake work')
        work.append(float(brake.sum()))
    velocity = vy if completed else vy[:round(.60/STEP)+1]
    changed = np.flatnonzero((velocity[:-1]<0)&(velocity[1:]>=0))
    # Common window before the original support height and any numerical failure.
    end = round(.60/STEP)
    window = y[:end+1]
    require(len(window)==end+1 and min(window)>0 and all(v>.60 for v in row['firstExcessS'].values()),
            'Common window unavailable')
    drops = (y[0]-window)*1000
    crossed = np.flatnonzero(drops>150)
    require(bool(len(crossed))==bool(not row['checks']['fault_descent']),'Check drop criterion')
    return dict(limitNm=limit,dropSeriesMm=np.round(drops[::100],5).tolist(),
                completed=completed,failure=raw['failure'],
                over150S=float(crossed[0]*STEP) if len(crossed) else None,
                dropAt600Mm=float(drops[-1]),maxThrough600Mm=float(max(drops)),
                verticalAt600=float(vy[end]),firstLimitAfterS=round(clipped[0]-t[0],8),
                traceHash=sha256(trace.tobytes()).hexdigest(),maxAuditError=max(audit.values()) if completed else None,
                brakeJ=sum(work) if completed else None,firstReversalS=float(t[changed[0]+1]-t[0]) if len(changed) else None,
                finalVerticalSpeed=float(vy[-1]) if completed else None,failed=[k for k,v in row['checks'].items() if not v],
                **row)


def report(small,middle,archive,control):
    pin = sources()
    hashes,_,_ = cap.energy.cases.runs.inputs()
    baseline = read(prior.OUTPUT)['intervention']
    with np.load(archive/'loss'/(prior.NAME+'.energy.npz'),allow_pickle=False) as saved:
        original = saved['trace']
        require(sha256(original.tobytes()).hexdigest()==baseline['originalHash'],'Changed archive')
    spec = read(prices.OUTPUT)['rows']
    require([r['nm'] for r in spec[:3]]==[32,cases.LIMIT,twenty.LIMIT],'Changed comparisons')
    rows = [review(folder,limit,hashes,baseline,original) for folder,limit in
            [(control,32.),(middle,twenty.LIMIT),(small,cases.LIMIT)]]
    require(all(rows[0][k]==baseline[k] for k in
                ('traceHash','dropMm','peakTensionN','checks','postHash','energy','finalSpeed'))
            and abs(rows[0]['brakeJ']-baseline['brakeJ'])<1e-7,'Control mismatch')
    require(pin==sources(),'Sources changed')
    return dict(sources=pin,wearerKg=120,equipmentKg=30,dt=STEP,rows=rows,
                lowerCeilingGridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('small','middle','archive','control','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.small,args.middle,args.archive,args.control)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
