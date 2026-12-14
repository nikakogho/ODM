"""Audit paired fixed-frame climbs against their preparation, controls and sampled states."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts import fixed_climb as run

READ,ROOT,require,V = run.READ,run.ROOT,run.require,run.V
limits = run.wide.model.LIMITS


def sources():
    protocols = [run.wide.model.PROTOCOL,run.wide.rows.PROTOCOL,run.wide.rows.baseline.PROTOCOL]
    return {**run.sources(),'scripts/fixed_ascent_report.py':sha256(Path(__file__).read_bytes()).hexdigest(),
            **{p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in protocols}}


def independent(frames,samples):
    """Rebuild point depths and velocities directly from the saved rigid-body states."""
    rows = READ(run.entry.mid.source.OUTPUT)['meanTips']
    w = READ(ROOT/'simulation/scenarios/integration_i2_supported_transition_3d.json')['wall_contact']
    z = w['plane_z']['value']
    width = run.wide.WIDTH
    tips = [(x+dx,y,d) for x,y,d in rows for dx in (-width,width)]
    by_time = {s['elapsed_i2_2c_s']:s for s in samples}
    differences = []
    for frame in frames:
        s = by_time[frame['elapsed_s']]
        state = frame['body_state_26']
        require(frame['com_m']==s['com_m'] and s['ground_normal_n']==0,'Unsynchronized samples')
        q = V.quat_normalize(state[3:7])
        points = []
        for tip in tips:
            ax,ay,az = V.rotate(q,tip)
            depth = state[2]+az-z
            speed = state[9]+state[10]*ay-state[11]*ax
            f = 0.
            if depth>0:
                f = min(w['normal_capacity']['value'],w['normal_stiffness']['value']*.5*depth+
                        w['normal_damping']['value']*max(0.,speed))*.25
            points.append((f,state[0]+ax,state[1]+ay,depth))
        total = sum(p[0] for p in points)
        require(total>0,'No contact at saved frame')
        cop = [sum(p[0]*p[i] for p in points)/total for i in (1,2)]+[z]
        differences.append([abs(total-s['wall_normal_n']),max(abs(a-b) for a,b in zip(cop,s['wall_cop_m'])),
                            abs(max(p[3] for p in points)-s['wall_penetration_m'])])
    force,position,depth = np.max(differences,axis=0)
    require(force<1e-6 and position<1e-8 and depth<1e-8,'Sampled contact mismatch')
    return dict(count=len(frames),forceN=float(force),positionM=float(position),depthM=float(depth))


def audit(data,start):
    result,raw = data['result'],data['raw']
    first = raw['frames'][0]
    a = result['contact']
    require(result['preparedHash']==start['endHash']==run.prior.DIGEST(first['body_state_26'])
            and result['adjustedHash']==start['adjustedHash'] and start['continuous'],'Different preparation')
    totals = [sum(a['startN'][:2]),sum(a['startN'][2:])]
    np.testing.assert_allclose(totals,start['samples'][-1][1:],rtol=0,atol=5.01e-6)
    require(result['framesHash']==run.prior.DIGEST(raw['frames']) and result['dt']==raw['dt_s'],'Changed frames')
    require(a['peakSpanError']<=limits['maximum_span_error_m'],'Span error exceeds earlier bound')
    require(raw['execution_completed'] and raw['failure'] is None,'Incomplete run')
    s = raw['summary']
    require(s['commanded_rise_m']==.5 and result['riseM']==s['achieved_rise_m']
            and result['peakN']==s['maximum_tension_n'],'Unexpected target or result')
    require(all(result['checks'][k]==v for k,v in run.screen.assess(raw)['checks'].items()) and
            result['passed']==all(result['checks'].values()),'Inconsistent gates')
    sampled = independent(raw['frames'],raw['samples'])
    return dict(**result,terminal=s['terminal_state'],fault=s['fault_code'],sampled=sampled,
                startHash=run.prior.DIGEST(first),peakDepthMm=1000*s['maximum_wall_penetration_m'],
                peakWallN=s['maximum_wall_contact_force_n'],brakes=s['holding_brakes_applied_at_terminal'])


def pair(folder,mode,kg,ready):
    start, = [r for r in ready if r['variant']=='both' and (r['mode'],r['kg'],r['dt'])==
              (mode,kg,run.PLAN['settleStep'])]
    audited,raws = [],[]
    for dt in run.PLAN['steps']:
        d = READ(folder/f'{mode}-{kg}-{round(1e6*dt)}.json')
        r = audit(d,start)
        require((mode,kg,dt)==(r['mode'],r['kg'],r['dt']),'Mislabeled comparison')
        audited.append(r)
        raw = d['raw']
        raws.append(dict(raw,kg=kg,input_hash=r['adjustedHash'],decision=run.screen.assess(raw)))
    comparison = run.wide.rows.baseline.pair(*raws)
    require(audited[0]['startHash']==audited[1]['startHash'],'Unmatched starting frames')
    fine = raws[-1]
    samples = fine['samples']
    # Retain the last record at duplicated initial timestamps.
    series = {round(s['elapsed_i2_2c_s']*1000):s['rise_m']*1000 for s in samples}
    end = max(series)
    trace = [[t,round(h,3)] for t,h in series.items() if t%100==0 or t==end]
    require(trace[0][0]==0 and trace[-1][0]==round(1000*audited[1]['endS']),'Incomplete trace')
    settle = next(s for s in samples if s['supervisor_state']=='TARGET_SETTLE')
    peak = max(samples,key=lambda s:s['rise_m'])
    timing = dict(settleS=settle['elapsed_i2_2c_s'],settleM=settle['rise_m'],
                  settleMps=settle['com_velocity_m_per_s'][1],
                  sampledPeakS=peak['elapsed_i2_2c_s'],sampledPeakM=peak['rise_m'])
    previous = None
    if kg in (60,120):
        gear = run.prior.gear
        history = READ(gear.prior.OUTPUT) if mode=='reference' else READ(gear.OUTPUT)['allocated']
        old, = [r for r in history['rows'] if r['sign']==0 and r['dt']==.00025
                and r['mode']=='shared' and r['kg']==kg]
        previous = {k:old[k] for k in ('finalRiseM','maxRiseM','endS','minimumShare','passed')}
    return dict(mode=mode,kg=kg,runs=audited,comparison=comparison,trace=trace,timing=timing,previous=previous,
                passed=comparison['agreement'] and all(r['passed'] for r in audited))


def report(folder):
    identity = sources()
    require(READ(folder/'identity.json')==run.sources(),'Different simulation inputs')
    ready = READ(run.fixed.OUTPUT)['rows']
    pairs = [pair(folder,m,k,ready) for m,k in product(run.PLAN['modes'],run.PLAN['kg'])]
    require(sources()==identity,'Changed inputs')
    return dict(sources=identity,plan=run.PLAN,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
