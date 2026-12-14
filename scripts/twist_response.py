"""Check unchanged histories and diagnose rotation during the extended hold."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import twist_cases as cases
from scripts.roll_timing import compare, DIGEST, require

prior,ROOT,READ = cases.prior,cases.ROOT,cases.READ
OUTPUT = 'project/twist-response.json'
DEADLINE = cases.PLAN['originalS']
STEP = .005


def sources():
    return {**cases.sources(),'scripts/twist_response.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def prefix(before,reference,old,data,trace):
    """Only the first simulation ends at 14 s. Compare all pre-deadline actions."""
    a,b = before['raw'],data['raw']
    require(not old['passed'] and old['endS']==DEADLINE and old['executed'],'Unexpected old verdict')
    for key,field in [('inputs','inputHash'),('initialization','initialHash'),
                      ('samples','sensorsHash'),('frames','framesHash')]:
        require(DIGEST(a[key])==old[field],'Earlier '+key)
    require(a['frames'][-1]==a['frames'][-2] and a['frames'][-1]['elapsed_s']==DEADLINE,
            'Expected duplicate terminal frame')
    frames = a['frames'][:-1]
    require(frames==b['frames'][:len(frames)],'Changed motion')
    require(a['samples']==b['samples'][:len(a['samples'])],'Changed sensors')
    require(before['history']==data['history'][:len(before['history'])],'Changed controller')
    n = len(reference['time_s'])
    require(reference['time_s'][-1]==DEADLINE and len(trace['time_s'])>n,'Invalid extension')
    for key,x in reference.items():
        # The earlier run has no integration after its terminal observation.
        end = n-1 if key in ('sent_left','sent_right') else n
        require(np.array_equal(x[:end],trace[key][:end]),'Changed '+key)
    return dict(frames=len(frames),sensors=len(a['samples']),controller=len(before['history']),
                states=n,actions=n-1)


def hold(data,series):
    gates = READ(prior.SCENARIO)
    limit = gates['development_gates']['maximum_final_body_angular_speed_rad_per_s']
    duration = gates['runtime']['final_hold_duration']['value']
    require(STEP==gates['runtime']['controller_period']['value'],'Different controller')
    a = np.asarray(series,dtype=float)
    require(a.ndim==2 and a.shape[1]==10 and np.isfinite(a).all(),'Missing hold history')
    t = a[:,0]
    np.testing.assert_allclose(np.diff(t),STEP,rtol=0,atol=1e-10)
    require(t[0]<11 and t[-1]>DEADLINE and t[-1]==data['history'][-1]['t'],'Changed clock')
    raw = data['raw']
    for f in raw['frames']:
        if f['elapsed_s']<t[0]:
            continue
        k = round((f['elapsed_s']-t[0])/STEP)
        y = f['body_state_26']
        require(abs(t[k]-f['elapsed_s'])<1e-9 and
                np.array_equal(a[k,1:7],y[10:13]+y[23:26]),'State mismatch')
    spin = np.linalg.norm(a[:,1:7].reshape(-1,2,3),axis=2).max(1)
    lower,upper = a[:,2],a[:,5]
    yaw = np.maximum(abs(lower),abs(upper))
    ready = a[:,8].astype(bool)
    full = a[:,7]>=1-1e-9
    require(np.all(full[t>=11]) and not np.any(ready & ((spin>limit)|~full)),'Invalid hold timer')
    resets = np.maximum.accumulate(np.where(ready,-1,np.arange(len(t))))
    timer = (np.arange(len(t))-resets)*STEP
    np.testing.assert_allclose(a[:,9],timer,rtol=0,atol=1e-10)
    complete = raw.get('summary',{}).get('completed',False)
    require((timer[-1]>=duration)==complete and timer[:-1].max()<duration,'Completion mismatch')

    def section(start,stop):
        ticks = np.rint(t/STEP)
        active = (ticks>round(start/STEP))&(ticks<=round(stop/STEP))
        require(active.any(),'No hold observations')
        def peak(x):
            return float(np.max(abs(x[active])))
        return dict(startS=float(start),endS=float(stop),samples=int(active.sum()),spin=peak(spin),
                    yaw=peak(yaw),lower=peak(lower),upper=peak(upper),difference=peak(lower-upper),
                    yawFailures=int(np.sum(active & (yaw>limit))),
                    spinFailures=int(np.sum(active & (spin>limit))),
                    otherFailures=int(np.sum(active & (spin<=limit) & ~ready)),
                    bestHoldS=round(peak(timer),6))

    # Include every tick in each window, regardless of where maxima fall.
    windows = [section(i,min(i+1,t[-1])) for i in range(11,int(np.ceil(t[-1])))]
    early = section(11,DEADLINE)
    late = section(max(DEADLINE,t[-1]-3),t[-1])
    return dict(startS=float(t[0]),endS=float(t[-1]),limit=limit,duration=duration,
                early=early,late=late,finalSecond=section(t[-1]-1,t[-1]),windows=windows,completed=complete,
                bestHoldS=round(float(timer.max()),6),lastHoldS=round(float(timer[-1]),6),
                relativeVerticalRms=float(np.sqrt(np.mean((lower[t>DEADLINE]-upper[t>DEADLINE])**2))),
                seriesHash=DIGEST(series))


def report(folder,previous):
    identity = sources()
    inputs,tasks = cases.jobs()
    stamped = cases.sources()
    require(READ(folder/'plan.json')==dict(sources=stamped,plan=cases.PLAN,inputs=inputs),'Changed plan')
    mode = cases.PLAN['mode']
    base = READ(prior.OUTPUT)
    rows,groups,pairs = [],{},[]
    for task in tasks:
        kg,sign,dt = task[1][1][:3]
        old, = [r for r in base['rows'] if (r['kg'],r['sign'],r['dt'],r['mode'])==(kg,sign,dt,mode)]
        start, = [v for v in base['starts'] if (v['kg'],v['dt'])==(kg,dt)]
        before,oldTrace = prior.low.pulse.load(previous,mode,task,inputs,cases.trial.sources())
        data,trace = prior.low.pulse.load(folder,mode,task,inputs,stamped)
        matched = prefix(before,oldTrace,old,data,trace)
        row,obs,_ = prior.low.analyze(data,trace,dict(mode=mode,kg=kg,sign=sign,dt=dt),
                                       dict(prefix=old['prefix']),start,None)
        series = READ(folder/mode/(cases.runs.name(task)+'.hold'))
        row.update(hold=hold(data,series),matched=matched,originalPassed=old['passed'])
        rows.append(row)
        groups.setdefault(sign,{})[dt] = (row,trace,obs)
    for sign,group in groups.items():
        (x,a,oa),(y,b,ob) = [group[step] for step in prior.STEPS]
        joint = compare(a,b,min(x['throughS'],y['throughS']))
        full = prior.low.nominal.baseline.pair(oa,ob)
        pairs.append(dict(sign=sign,common=joint,full=full,passed=x['passed'] and y['passed'] and full['agreement']))
    require(inputs==cases.jobs()[0] and identity==sources(),'Changed source')
    return dict(sources=identity,plan=cases.PLAN,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','previous','output']:
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.previous)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
