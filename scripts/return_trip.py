"""Audit continuous outward and return motion in the unoccupied simulation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import return_cases as cases

READ,ROOT,prior = cases.READ,cases.ROOT,cases.prior
low,require = prior.base.low,prior.require
OUTPUT = 'project/return-trip.json'


def sources():
    return {**cases.sources(),'scripts/return_trip.py':sha256((ROOT/'scripts/return_trip.py').read_bytes()).hexdigest()}


def load(path,hashes):
    data,log,audit = READ(path),READ(path.with_suffix('.trip')),READ(path.with_suffix('.audit'))
    require(data['identities']==cases.sources() and data['hashes']==hashes and data['mode']=='shared'
            and data['study']==low.pulse.pc.PLAN,'Changed case')
    probe = audit['probe']
    require(audit['raw']==sha256(path.read_bytes()).hexdigest() and probe['calls']==data['calls'],
            'Point audit incomplete')
    with np.load(path.with_suffix('.json.npz'),allow_pickle=False) as fp:
        stamp = json.loads(str(fp['identity']))
        require(all(stamp[k]==data[k] for k in ('mode','identities','study'))
                and tuple(fp['columns'])==low.pulse.pc.cases.COLUMNS and np.isfinite(fp['trace']).all(),
                'Trace mismatch')
        trace = dict(zip(fp['columns'],fp['trace'].T,strict=True))
    return data,log,trace,probe


def held(track,t,goal):
    end = round(t/.005)
    window = track[end-199:end+1]
    return len(window)==200 and all(phase=='BRAKE_HOLD' and target==goal and abs(y-goal)<=.01
                                   and abs(v)<=.015 and brake>=1-1e-9 and abs(timer-.005*i)<1e-8
                                   for i,(_,phase,target,y,timer,v,brake,_) in enumerate(window,1))


def measure(path,hashes,old,start):
    data,log,trace,probe = load(path,hashes)
    raw,track = data['raw'],log['track']
    key = {k:old[k] for k in ('kg','sign','dt','mode')}
    kg,dt = key['kg'],key['dt']
    require(old['passed'] and old['continuous'] and log['top']['elapsed_s']==old['endS']
            and raw['inputs']['equipment']==dict(mass_kg=30,lower_fraction=.2),'Reference changed')
    frames = [f for f in raw['frames'] if f['elapsed_s']<old['endS']]+[log['top']]
    require(low.DIGEST(frames)==old['framesHash'],'Ascent trajectory changed')
    checked,outcome,_ = low.analyze(data,trace,key,old,start,None)
    require(np.array_equal(trace['time_s'][trace['controller']==1],[v[0] for v in track]),
            'Incomplete control samples')
    require(log['period']==.005 and log['topHold']>=1 and
            abs(log['releaseS']-old['endS']-.005)<1e-9 and
            log['release']<=log['returnS']-log['releaseS']<log['release']+.005001,
            'Changed hold or release')
    steps = [v for v in track if v[0]>=log['returnS']]
    for t,phase,target,rise,hold,speed,brake,soc in steps:
        expected = .5*cases.remaining(t-log['returnS'],log['duration'])
        require(abs(target-expected)<1e-9 and (not expected or phase!='BRAKE_HOLD'),
                'Unexpected target or early stop')
    require(checked['executed'] and raw['frames'][-1]==log['final'],'Incomplete trip')
    summary = raw['summary']
    # The old terminal label and rise-error test assume an ascent-only run.
    # Preserve those results separately. Test the actual end against the start.
    general = dict(checked['checks'])
    legacy = general.pop('mission')
    mission = dict(checked['missionChecks'])
    mission.pop('rise_error')
    target = log['gates']['maximum_final_rise_error_m']
    require(target==.01 and log['targetS']<=checked['endS'],'Unexpected tolerance or truncated return')
    error = summary['achieved_rise_m']
    checks = dict(**general,**mission,firstHold=held(track,old['endS'],.5),
                  lastHold=held(track,checked['endS'],0.),top=abs(log['top']['com_m'][1]-frames[0]['com_m'][1]-.5)<=target,
                  returned=abs(error)<=target,secondHold=log['finalHold']>=1 and log['completed'],
                  contacts=probe['missingAny']==0,withinBudget=checked['endS']-old['endS']<=14,
                  energy=checked['energyPass'])
    np.testing.assert_allclose(error,track[-1][3],rtol=0,atol=1e-10)
    require(checked['maxSentGapA']==0 and summary['body_position_prescribed'] is False,'Changed inputs')
    peak = max(abs(v[2]-v[3]) for v in steps)
    fastest = min(steps,key=lambda v:v[5])
    prefix = [f for f in raw['frames'] if f['elapsed_s']<fastest[0]]
    paid = [1000*(log['final']['paid_length_m'][k]-frames[0]['paid_length_m'][k]) for k in ('left','right')]
    plot = [[round(t,5),round(target*1000,3),round(rise*1000,3)] for i,(t,_,target,rise,*_) in enumerate(track)
            if i%40==0 or t in (old['endS'],log['returnS'],log['targetS'],checked['endS'])]
    limit = log['gates']['minimum_line_tension_during_motion_n']
    line = dict(oldLimitN=limit,minimumN=summary['minimum_tension_during_motion_n'],
                startN=min(v['tension_n'] for v in frames[0]['lines'].values()),
                meetsOldLimit=summary['minimum_tension_during_motion_n']>=limit)
    result = dict(**key,inputHash=checked['inputHash'],ascentHash=old['framesHash'],framesHash=checked['framesHash'],
                  sensorsHash=checked['sensorsHash'],trackHash=low.DIGEST(track),n=len(track),tension=line,
                  topS=old['endS'],topMm=old['finalRiseM']*1000,returnS=log['returnS'],targetS=log['targetS'],
                  endS=checked['endS'],returnErrorMm=1000*error,finalHoldS=log['finalHold'],
                  speedAtEnd=summary['final_com_speed_m_per_s'],peakTensionN=summary['maximum_tension_n'],
                  minRiseMm=1000*summary['minimum_rise_m'],peakLagMm=1000*peak,
                  peakDownSpeed=-fastest[5],peakDownS=fastest[0],peakDownRiseMm=1000*fastest[3],
                  beforePeakHash=low.DIGEST(prefix),paidChangeMm=paid,minPointN=min(probe['minimumN']),
                  minShare=checked['minimumShare'],energyJ=checked['energyJ'],legacyAscentPass=legacy,
                  checks=checks,passed=all(checks.values()),plot=plot)
    return result,outcome


def report(folder):
    identity = sources()
    hashes,grid,_ = cases.wide.cases.r.runs.inputs()
    previous = READ(prior.OUTPUT)
    rows,pairs = [],[]
    for kg in cases.PLAN['kg']:
        outcomes = []
        for dt in cases.PLAN['steps']:
            task, = [j for j in grid if tuple(j[1][1][:3])==(kg,0,dt)]
            start, = [s for s in previous['starts'] if (s['kg'],s['dt'])==(kg,dt)]
            old, = [r for r in previous['rows'] if (r['kg'],r['sign'],r['dt'])==(kg,0,dt)]
            result,outcome = measure(folder/cases.wide.cases.r.runs.name(task),hashes,old,start)
            rows.append(result)
            outcomes.append(outcome)
        pair = low.nominal.baseline.pair(*outcomes)
        pair.pop('both_missions_passed')
        pair['passed'] = pair['agreement'] and all(r['passed'] for r in rows[-2:])
        pairs.append(pair)
    require(identity==sources() and hashes==cases.wide.cases.r.runs.inputs()[0],'Changed sources')
    return dict(sources=identity,plan=cases.PLAN,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
