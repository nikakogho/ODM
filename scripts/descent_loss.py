"""Compare an interrupted virtual return with the recorded uninterrupted descent."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import descent_loss_cases as cases, descent_refine as extra

trip,READ,ROOT = cases.trip,cases.READ,cases.ROOT
require,low = trip.require,trip.low
OUTPUT = 'project/descent-loss.json'


def sources():
    return {**extra.sources(),'scripts/descent_loss.py':sha256((ROOT/'scripts/descent_loss.py').read_bytes()).hexdigest()}


def load(path,hashes,identity):
    packet = READ(path)
    require(packet['plan']==cases.PLAN and packet['hashes']==hashes and packet['sources']==identity,
            'Unmatched run')
    record = READ(path.with_suffix('.audit'))
    require(record['raw']==sha256(path.read_bytes()).hexdigest(),'Changed raw results')
    with np.load(path.with_suffix('.json.npz'),allow_pickle=False) as fp:
        require(tuple(fp['columns'])==cases.pc.cases.COLUMNS and json.loads(str(fp['identity']))==packet['sources']
                and json.loads(str(fp['experiment']))==cases.pc.cases.PLAN
                and np.isfinite(fp['trace']).all(),'Changed trace')
        trace = dict(zip(cases.pc.cases.COLUMNS,fp['trace'].T,strict=True))
    return packet['raw'],READ(path.with_suffix('.loss')),record['probe'],trace


def check_trace(trace,at,dt):
    t = trace['time_s']
    require(np.array_equal(t,np.arange(len(t))*dt) and t[at]>=0 and trace['controller'][at]==1,
            'Incomplete control timeline')
    require(np.all(trace['fault'][:at]==0) and np.all(trace['fault'][at:]==1)
            and np.all(trace['eligible'][at:]==0),'Unexpected fault window')
    mean = (trace['request_left']+trace['request_right'])/2
    for side in ['left','right']:
        applied = trace['sent_'+side]
        expected = np.where(trace['eligible'],mean,trace['request_'+side])
        require(np.array_equal(applied[:-1],expected[:-1]) and np.all(applied[at:]==0),
                'Unexpected request')
    first = {}
    for key,limit in low.pulse.LIMITS.items():
        indices = np.flatnonzero(trace[key]>limit)
        if len(indices):
            # The ledger in each trace row is read just before that integration step.
            first[key] = round(float(t[indices[0]]-t[at]),8)
    return first


def measure(path,hashes,ref,refined=False):
    raw,log,points,trace = load(path,hashes,extra.sources() if refined else cases.sources())
    kg,dt,event = ref['kg'],ref['dt'],ref['peakDownS']
    tick = round(event/dt)
    require(raw['dt_s']==dt and raw['fault_requested']==cases.PLAN['event'] and
            raw['fault_time_s']==event==log['faultAt']==trace['time_s'][tick],'Changed interruption')
    require(raw['execution_completed'] and raw['failure'] is None,'Incomplete execution')
    frames = raw['frames']
    prior = [f for f in frames if f['elapsed_s']<event]
    require(low.DIGEST(prior)==ref['beforePeakHash'] and low.DIGEST(raw['inputs'])==ref['inputHash']
            and raw['inputs']['equipment']==dict(mass_kg=30,lower_fraction=.2),'Unmatched initial motion')
    before = log['before']
    require(before['phase']=='TARGET_SETTLE' and before['fault']=='NONE' and before['elapsed_s']==event
            and before['brake_fraction']==0 and raw['frames'][-1]==log['final'],'Unexpected starting state')
    crossed = check_trace(trace,tick,dt)
    summary = raw['summary']
    post = np.array(log['post'])
    t,y,vy,brake,spin,speed = post.T
    require(np.array_equal(t,trace['time_s'][tick:]) and t[-1]==frames[-1]['elapsed_s']
            and points['calls']==5*(len(trace['time_s'])-1)+1,'Incomplete observations')
    np.testing.assert_allclose([y[0]*1000,-vy[0],y[-1],spin[-1],speed[-1]],
        [ref['peakDownRiseMm'],ref['peakDownSpeed'],summary['achieved_rise_m'],
         summary['final_body_angular_speed_rad_per_s'],summary['final_com_speed_m_per_s']],atol=1e-9,rtol=0)
    drop = y[0]-y
    np.testing.assert_allclose(max(drop),summary['fault_descent_m'],atol=1e-10,rtol=0)
    for f in frames:
        if f['elapsed_s']>=event:
            j = f['tick']-tick
            np.testing.assert_allclose([y[j],vy[j]],[f['com_m'][1]-frames[0]['com_m'][1],
                                       f['com_velocity_m_per_s'][1]],atol=1e-9,rtol=0)
    outcome = low.nominal.baseline.compact(raw)
    earlier_dt = extra.PLAN['previous'] if refined else dt
    base, = [v for v in READ(trip.prior.OUTPUT)['rows'] if (v['kg'],v['sign'],v['dt'])==(kg,0,earlier_dt)]
    original = dict(name=raw['name'],kg=kg,dt_s=dt,input_hash=base['inputHash'],
                    initialization_hash=base['initialHash'],initial_frame_hash=low.DIGEST(frames[:1]))
    require(low.DIGEST(frames[0])==base['startHash'],'Changed first frame')
    checks = low.nominal.assess(outcome,original)
    checks.update(outcome['decision']['checks'])
    checks['points'] = points['missingAny']==0
    checks['duration'] = bool(t[-1]-event>=log['observationS']-1e-9)
    checks['quietLastSecond'] = bool(t[-1]-event>=1 and
        np.all((speed<=.015)&(spin<=.030)&(brake>=1-1e-9) | (t<t[-1]-1)))
    energy = {k:raw['energy'][k] for k in low.pulse.LIMITS}
    require(set(crossed)=={k for k,v in energy.items() if v>low.pulse.LIMITS[k]},'Different energy flags')
    peak = int(np.argmax(drop))
    full = np.flatnonzero(brake>=1-1e-9)
    plot = [[round(float(time-event),6),round(float(loss*1000),4)] for i,(time,loss) in
            enumerate(zip(t,drop,strict=True)) if i%round(.025/dt)==0 or i in [peak,len(t)-1]]
    return dict(kg=kg,dt=dt,triggerS=event,startMm=1000*y[0],startDownSpeed=-vy[0],endS=t[-1],
                minimumHeightMm=1000*min(y),dropMm=1000*drop[peak],dropAtS=t[peak]-event,
                finalDropMm=1000*drop[-1],finalSpeed=speed[-1],finalSpin=spin[-1],
                peakSpeed=max(speed),brakeFullS=float(t[full[0]]-event) if len(full) else None,
                terminal=summary['terminal_state'],fault=summary['fault_code'],energy=energy,
                peakTensionN=summary['maximum_tension_n'],firstExcessS=crossed,minPointN=min(points['minimumN']),
                minRowShare=summary['row_audit']['minimum_share'],evaluations=points['calls'],
                prefixHash=low.DIGEST(prior),framesHash=low.DIGEST(frames),postHash=low.DIGEST(log['post']),
                checks=checks,passed=all(checks.values()),plot=plot),outcome


def control(path,hashes):
    data,log,audit = READ(path),READ(path.with_suffix('.trip')),READ(path.with_suffix('.audit'))
    raw = data['raw']
    require(data['identities']==extra.sources() and data['hashes']==hashes and data['mode']=='shared'
            and audit['raw']==sha256(path.read_bytes()).hexdigest() and raw['execution_completed']
            and raw['dt_s']==extra.PLAN['dt'] and raw['fault_requested']=='none','Changed finer control')
    source = cases.reference(extra.PLAN['kg'],extra.PLAN['previous'])
    base, = [v for v in READ(trip.prior.OUTPUT)['rows'] if (v['kg'],v['sign'],v['dt'])==
             (source['kg'],0,source['dt'])]
    require(low.DIGEST(raw['inputs'])==source['inputHash'] and low.DIGEST(raw['frames'][0])==base['startHash']
            and low.DIGEST(raw['initialization'])==base['initialHash'],'Changed finer start')
    track = log['track']
    event = extra.PLAN['triggerS']
    point, = [v for v in track if v[0]==event]
    s = raw['summary']
    require(s['fault_code']=='NONE' and raw['passed_numerical_gates'] and audit['probe']['missingAny']==0
            and trip.held(track,log['top']['elapsed_s'],.5) and trip.held(track,track[-1][0],0)
            and point[1]=='TARGET_SETTLE','Finer control failed')
    peak = min(track,key=lambda v:v[5])
    return dict(kg=source['kg'],dt=raw['dt_s'],inputHash=source['inputHash'],peakDownS=event,
                peakDownSpeed=-point[5],peakDownRiseMm=point[3]*1000,observedPeakS=peak[0],
                framesHash=low.DIGEST(raw['frames']),returnErrorMm=s['achieved_rise_m']*1000,
                beforePeakHash=low.DIGEST([f for f in raw['frames'] if f['elapsed_s']<event]))


def compare(a,b,first,second):
    pair = low.nominal.baseline.pair(first,second)
    return dict(pair,steps=[a['dt'],b['dt']],dropDifferenceMm=abs(a['dropMm']-b['dropMm']),
                passed=pair['agreement'] and a['passed'] and b['passed'])


def report(folder,refinement):
    identity = sources()
    hashes,grid,_ = cases.pc.runs.inputs()
    rows,pairs = [],[]
    for kg in cases.PLAN['kg']:
        outcomes = []
        for dt in cases.PLAN['steps']:
            j, = [v for v in grid if v[1][1][:3]==(kg,0,dt)]
            result,outcome = measure(folder/cases.pc.runs.name(j),hashes,cases.reference(kg,dt))
            rows.append(result)
            outcomes.append(outcome)
        a,b = rows[-2:]
        pairs.append(compare(a,b,*outcomes))
    require(rows[-1]['kg']==extra.PLAN['kg'] and rows[-1]['dt']==extra.PLAN['previous']
            and not rows[-2]['checks']['numerical'],'Unexpected refinement basis')
    name = cases.pc.runs.name(extra.task()[1])
    ref = control(refinement/'control'/name,hashes)
    fine,outcome = measure(refinement/'loss'/name,hashes,ref,True)
    rows.append(fine)
    pairs.append(compare(rows[-2],fine,outcomes[-1],outcome))
    require(identity==sources() and hashes==cases.pc.runs.inputs()[0],'Changed files')
    return dict(sources=identity,plan=cases.PLAN,refinement=extra.PLAN,control=ref,limits=low.pulse.LIMITS,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','refinement','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.refinement)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
