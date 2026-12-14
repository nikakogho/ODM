"""Check ground reaction at the original controller's first stop in the return."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import floor_cases as cases

trip,READ,ROOT,require = cases.trip,cases.READ,cases.ROOT,cases.require
OUTPUT = 'project/floor-response.json'
DIGEST = trip.low.DIGEST


def sources():
    return {**cases.sources(),'scripts/floor_response.py':sha256((ROOT/'scripts/floor_response.py').read_bytes()).hexdigest()}


def contact_times(t,force,stage,dt,limit):
    touched = np.flatnonzero(force>0)
    stepped = np.flatnonzero(stage>0)
    if not len(stepped):
        require(not len(touched),'Missing stage contact')
        return None,None,None
    # The controller reads the previous state evaluation on a 5 ms clock.
    control = np.rint(t/.005)*.005
    trigger = np.flatnonzero((abs(t[1:]-control[1:])<1e-10)&(force[:-1]>limit))+1
    require(len(touched)>0 and 0<stepped[0]<=touched[0]<=stepped[0]+1,'Transient contact')
    i = touched[0]
    require(abs(t[i]-t[i-1]-dt)<1e-9,'Different time step')
    return [float(t[i-1]),float(t[i])],int(stepped[0]),int(trigger[0]) if len(trigger) else None


def measure(folder,task,pose,k,old,previous,hashes,stamp,baseline):
    kg,dt = old['kg'],old['dt']
    name = cases.runs.name(task)
    path = folder/f'{pose}-{k}'/name
    d,c = load(path,hashes,stamp)
    raw = d['raw']
    audit,log,ground = [READ(path.with_suffix('.'+x)) for x in ('audit','trip','floor')]
    require(audit['raw']==sha256(path.read_bytes()).hexdigest() and
            audit['probe']['calls']==d['calls']==d['derivatives'] and
            d['maxClockError']<1e-8 and d['impulse']==d['amplitude']==0,'Unmatched trajectory')
    require(old['passed'] and log['returnS']==old['returnS'] and log['top']['elapsed_s']==old['topS']
            and DIGEST(raw['inputs'])==old['inputHash'] and raw['dt_s']==dt
            and ground['k']==k and trip.held(log['track'],old['topS'],.5),'Changed start')
    rows = np.asarray(ground['rows'])
    require(np.isfinite(rows).all() and rows.shape[1]==7 and len(rows)>1,'Incomplete floor audit')
    t,gap,force,energy,work,stage,rise = rows.T
    time = c['time_s']
    require(np.array_equal(time,np.arange(len(time))*dt) and np.array_equal(t,time[time>=old['returnS']])
            and np.array_equal(time[c['controller']==1],[v[0] for v in log['track']]),'Clock mismatch')
    require(np.all(force>=0) and np.all(stage>=force) and np.all(force[gap>=0]==0)
            and gap[0]>0 and work[0]==0 and energy[0]==0,'Invalid unilateral force')
    # Both standing feet follow symmetric paths. With a step held both are clear.
    np.testing.assert_allclose(force,2*k*np.maximum(-gap,0),atol=1e-6,rtol=0)
    np.testing.assert_allclose(energy,.5*force*np.maximum(-gap,0),atol=1e-8,rtol=0)
    limit = log['gates']['maximum_ground_normal_n']
    require(limit==1 and ground['powerErrorW']<1e-8,'Force or power mismatch')
    bracket,i,trigger = contact_times(t,force,stage,dt,limit)
    first = len(time) if i is None else len(time)-len(t)+i
    plane = READ(cases.sole.guide.SCENE)['ground_contact']['plane_y']['value']+previous['joint']['startMm']/1000
    require(abs(ground['plane']-plane)<1e-10,'Different standing floor')
    if baseline is not None:
        until = float(time[first]) if first<len(time) else old['endS']
        before = [f for f in raw['frames'] if f['elapsed_s']<until]
        control = [f for f in baseline['frames'] if f['elapsed_s']<until]
        require(before==control and all(np.array_equal(v[:first],baseline['trace'][z][:first]) for z,v in c.items()),
                'Motion changed before first floor response')
    key = 'elapsed_i2_2c_s'
    sensors = raw['samples'] if raw['execution_completed'] else d['samples']
    require(all(s['ground_normal_n']==0 for s in sensors if s[key]<t[0]),'Early reaction')
    for s in sensors:
        if s[key]>=t[0]:
            j = round((s[key]-t[0])/dt)
            require(t[j]==s[key] and force[j]==s['ground_normal_n'],'Sensor mismatch')
    completed = raw['execution_completed']
    if bracket:
        require(trigger is not None and trigger==len(t)-1 and t[trigger]==ground['faultS']
                and d['fault']=='UNDECLARED_GROUND_CONTACT' and raw['failure']=='ComparisonEnd: fault'
                and not completed and not np.any(c['fault'][:-1]) and c['fault'][-1]==1,'Unexpected stop')
        cross = previous['joint']['crossS']
        require(cross[0]<=bracket[1]<=cross[1],'Crossing outside archived interval')
        require(t[trigger]<old['endS'],'Unexpected contact after return')
    else:
        require(abs(1000*float(gap.min())-previous['poses'][pose]['minimumMm'])<.005,
                'Saved samples and integrated gap disagree')
        require(completed and d['fault']=='NONE' and ground['faultS'] is None
                and DIGEST(raw['frames'])==old['framesHash'] and DIGEST(sensors)==old['sensorsHash']
                and DIGEST(log['track'])==old['trackHash'] and t[-1]==old['endS'],'Control changed')
    held = completed and trip.held(log['track'],t[-1],0.)
    peaks = {name:float(max(c[name].max(),raw['energy'][name])) for name in trip.low.pulse.LIMITS}
    error = float(abs(work+energy).max())
    residual = all(v<=trip.low.pulse.LIMITS[z] for z,v in peaks.items())
    return dict(kg=kg,dt=dt,pose=pose,k=k,framesHash=DIGEST(raw['frames']),sensorsHash=DIGEST(sensors),
                floorHash=DIGEST(ground),startS=float(t[0]),endS=float(t[-1]),firstContactS=bracket,
                fault=d['fault'],faultS=ground['faultS'],held=held,comparedTicks=first,
                planeM=ground['plane'],minGapMm=1000*float(gap.min()),peakStateN=float(force.max()),
                priorN=float(force[-2]),lastN=float(force[-1]),lastStepPeakN=float(stage[-1]),
                lastRiseMm=1000*float(rise[-1]),minWallPointN=min(audit['probe']['minimumN']),
                wallLosses=audit['probe']['missingAny'],storedJ=float(energy[-1]),workJ=float(work[-1]),
                maxSpringResidualJ=error,powerErrorW=ground['powerErrorW'],ledgerJ=peaks,
                energyPass=residual and error<1e-6),dict(trace=c,frames=raw['frames'])


def load(path,hashes,stamp):
    d = READ(path)
    require(d['study']==trip.low.pulse.pc.PLAN and d['mode']=='shared' and d['identities']==stamp
            and d['hashes']==hashes,'Changed run')
    with np.load(path.with_suffix('.json.npz'),allow_pickle=False) as f:
        identity = json.loads(str(f['identity']))
        require(all(identity[k]==d[k] for k in ('mode','identities','study'))
                and tuple(f['columns'])==trip.low.pulse.pc.cases.COLUMNS and np.isfinite(f['trace']).all(),
                'Inconsistent trace')
        return d,dict(zip(f['columns'],f['trace'].T,strict=True))


def report(folder):
    identity = sources()
    stamp = cases.sources()
    hashes,grid,_ = cases.runs.inputs()
    prior = READ(cases.sole.OUTPUT)['rows']
    rows = []
    for old in READ(trip.OUTPUT)['rows']:
        kg,dt = old['kg'],old['dt']
        task, = [j for j in grid if tuple(j[1][1][:3])==(kg,0,dt)]
        p, = [v['profiles'][cases.PLAN['profile']] for v in prior if (v['kg'],v['dt'])==(kg,dt)]
        base = None
        for pose in cases.PLAN['poses']:
            for k in cases.PLAN['perFootNPerM']:
                if not k and pose!='stand':
                    continue
                result,trace = measure(folder,task,pose,k,old,p,hashes,stamp,base)
                if not k:
                    base = trace
                rows.append(result)
    require(len(rows)==20 and sources()==identity and cases.runs.inputs()[0]==hashes,'Changed grid')
    return dict(plan=cases.PLAN,sources=identity,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['folder','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
