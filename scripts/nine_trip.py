"""Audit complete outward and return motion against the saved ascents and projected soles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_trip_cases as c, return_trip

n,b,run,require = c.n,c.b,c.run,c.require
h,V,digest = n.h,n.h.V,run.prior.DIGEST
OUTPUT = 'project/nine-trip.json'


def sources():
    return {**c.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/return_trip.py','scripts/nine_trip.py')}}


def sole_trace(row,case,feet,frames,down):
    # Keep the standing drawing rigid to the lower segment. The floor is a
    # reference plane only. The moving simulation has no ground reaction.
    with h.p.h.run.replay.inputs() as folders:
        cfg,tips,pose,_ = h.setup(case,row['branch'],folders['reference'],row['dt'])
    require(digest(cfg)==row['adjustedHash'],'Changed initial drawing')
    local = np.array(cfg['body']['lower_com_to_joint_local_m'])
    R = h.p.pitch.floor.frame.registration(row['kg'])[0]
    time = np.array([f['elapsed_s'] for f in frames])
    state = np.array([f['body_state_26'] for f in frames])
    require(time[0]==0 and min(np.diff(time))>0 and max(np.diff(time))<.02001,'Missing body samples')
    np.testing.assert_allclose(state[0],pose,rtol=0,atol=1e-8)
    rotation = np.array([[V.rotate(V.quat_normalize(y[3:7]),axis) for axis in np.eye(3)] for y in state])
    hinge = state[:,:3]+local@rotation
    for j,side in enumerate(('left','right')):
        np.testing.assert_allclose(state[:,:3]+np.array(row['eyes'][j])@rotation,
                                   [f['lines'][side]['eye_m'] for f in frames],rtol=0,atol=1e-8)
    up = (R.T@rotation)[:,:,1]
    heights = {}
    for mesh in ('viewer','dense'):
        clouds = np.array(feet[mesh])
        y = 1000*hinge[:,1]+np.einsum('td,svd->stv',up,clouds).min(axis=(0,2))
        heights[mesh] = y
    y = heights['dense']
    require(abs(y[0])<1e-5,'Initial sole misses floor')
    start = int(np.searchsorted(time,down))
    trough = start+int(np.argmin(y[start:]))
    # Compare the same descent with the previously published fixed step drawing.
    # No change in leg mass, joint dynamics or the level of the virtual floor.
    stepped = clouds+np.array(feet['offsets']['left-step'])[:,None,:]
    alt = 1000*hinge[start:,1]+np.einsum('td,svd->stv',up[start:],stepped).min(axis=(0,2))
    first = clouds.reshape(-1,3)[np.argmin(clouds.reshape(-1,3)@up[0])]
    initialPoint = 1000*hinge+first@R.T@rotation
    shift = np.linalg.norm((initialPoint[-1]-initialPoint[0])[[0,2]])
    crossing = np.flatnonzero((time[1:]>=down)&(y[:-1]>0)&(y[1:]<=0))
    interval = None if not len(crossing) else time[crossing[0]:crossing[0]+2].tolist()
    below = np.flatnonzero(y[start:]<=80)
    show = int(below[0]) if len(below) else len(alt)-1
    inset = [[round(1000*t),round(standing,3),round(step,3)]
             for t,standing,step in zip(time[start+show:],y[start+show:],alt[show:],strict=True)]
    return dict(startMm=y[0],beforeMm=min(y[:start]),minimumMm=y[trough],minimumS=time[trough],
                endMm=y[-1],firstCrossS=interval,meshDifferenceMm=max(abs(y-heights['viewer'])),
                stepMinimumMm=alt.min(),stepEndMm=alt[-1],referencePointShiftMm=shift,
                samples=len(time),inset=inset)


def contacts(loads,result,frames,samples,row):
    a = result['contact']
    require(loads.shape==(a['calls'],4) and a['calls']==5*result['ticks']+3 and
            np.isfinite(loads).all(),'Incomplete contact audit')
    np.testing.assert_allclose(loads[:3],np.tile(row['initial']['loadsN'],(3,1)),atol=1e-6,rtol=0)
    totals = loads.sum(axis=1)
    rows = loads.reshape(-1,2,2).sum(axis=2)
    shares = np.divide(rows.min(axis=1),totals,out=np.zeros_like(totals),where=totals>0)
    require(abs(shares.min()-a['minShare'])<1e-10 and loads.min()==a['minPointN'],'Lost contact history')
    with patch.object(n.base,'READ',n.with_tips(row)):
        sampled = n.base.independent(frames,samples)
    recorded = {s['elapsed_i2_2c_s']:s['wall_normal_n'] for s in samples}
    idx = [2+5*f['tick'] for f in frames]
    np.testing.assert_allclose(totals[idx],[recorded[f['elapsed_s']] for f in frames],rtol=0,atol=1e-6)
    return dict(count=len(loads),minimumN=loads.min(axis=0).tolist(),minShare=float(shares.min()),
                sampled=sampled,historyHash=sha256(loads.astype('<f8').tobytes()).hexdigest())


def measure(folder,row,old,case,feet):
    dt = old['dt']
    path = c.stem(folder,row,dt)
    data,log = b.read(path.with_suffix('.json')),b.read(path.with_suffix('.trip'))
    require(log['digests']==[sha256(path.with_suffix(s).read_bytes()).hexdigest()
                             for s in ('.npz','.json')],'Changed run')
    with np.load(path.with_suffix('.npz'),allow_pickle=False) as archive:
        loads = archive['loads']
    raw,r,track = data['raw'],data['result'],log['track']
    frames = raw['frames']
    require(raw['execution_completed'] and not raw['failure'] and frames[-1]==log['final'] and
            raw['inputs']['adjustedHash']==r['adjustedHash']==row['adjustedHash'] and
            raw['dt_s']==r['dt']==dt and r['preparedHash']==row['endHash'] and
            digest(frames)==r['framesHash'],'Incomplete or wrong case')
    top,end,down = old['endS'],r['endS'],log['returnS']
    prefix = [f for f in frames if f['elapsed_s']<top]+[log['top']]
    require(digest(prefix)==old['framesHash'] and log['top']['elapsed_s']==top,'Ascent changed')
    require(log['period']==.005 and log['topHold']>=1 and abs(log['releaseS']-top-.005)<1e-9
            and log['release']<=down-log['releaseS']<log['release']+.005001
            and log['duration']==6.25 and log['targetS']<=end,'Unexpected transition')
    np.testing.assert_allclose([v[0] for v in track],.005*np.arange(round(end/.005)+1),rtol=0,atol=1e-9)
    returning = [x for x in track if x[0]>=down]
    for t,phase,target,*_ in returning:
        expected = .5*c.trip.remaining(t-down,log['duration'])
        require(abs(target-expected)<1e-9 and (not expected or phase!='BRAKE_HOLD'),'Unexpected target')
    s = raw['summary']
    require(not s['body_position_prescribed'] and s['commanded_rise_m']==.5 and
            abs(s['achieved_rise_m']-track[-1][3])<1e-10 and log['gates']['maximum_final_rise_error_m']==.01,
            'Changed motion definition')
    # A terminal tick exactly on the 20 ms output grid may be written twice.
    # Keep both in the hashed raw trace. Count the identical pose once.
    repeated = frames[-1]==frames[-2]
    if repeated:
        frames = frames[:-1]
    point = contacts(loads,r,frames,raw['samples'],row)
    foot = sole_trace(row,case,feet,frames,down)
    # The legacy rise-error check still compares the final height with the top.
    # Keep it separately and apply the same tolerance at both actual holds.
    checks = dict(r['checks'])
    oldGoal = checks.pop('rise_error')
    checks.update(top=abs(old['riseM']-.5)<=.01,firstHold=return_trip.held(track,top,.5),
                  returned=abs(r['riseM'])<=.01,lastHold=return_trip.held(track,end,0.),
                  finished=log['completed'] and log['finalHold']>=1,withinBudget=end-top<=14,
                  allLoaded=min(point['minimumN'])>0 and point['minShare']>=h.entry.PLAN['share'])
    plot = [[round(t*1000),round(target*1000,3),round(y*1000,3)]
            for i,(t,_,target,y,*_) in enumerate(track)
            if i%20==0 or t in (top,down,log['targetS'],end)]
    if dt!=min(run.PLAN['steps']):
        del foot['inset']
    info = dict(dt=dt,duplicateLastFrame=repeated,passed=all(checks.values()),checks=checks,legacyTopGoal=oldGoal,topS=top,
                topMm=1000*old['riseM'],returnS=down,targetS=log['targetS'],endS=end,
                endMm=1000*r['riseM'],minimumMm=1000*s['minimum_rise_m'],peakN=r['peakN'],
                fastestDownMps=-min(v[5] for v in returning),point=point,foot=foot,energy=r['energy'],
                framesHash=r['framesHash'],ascentHash=old['framesHash'],trackHash=digest(track),
                ticks=r['ticks'],inputHash=r['adjustedHash'],plot=plot if dt==min(run.PLAN['steps']) else None)
    return info,dict(raw,kg=row['kg'],input_hash=r['adjustedHash'],
                     decision=dict(reduced_pad_case_passed=info['passed']))


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==c.sources(),'Changed simulation inputs')
    cases = h.d.prepare()
    feet = h.p.pitch.floor.shapes()
    pairs = []
    for row in n.selection():
        case, = [x for x in cases if (x[0],x[1].kg)==(row['shape'],row['kg'])]
        ref, = [r for r in b.read(n.OUTPUT)['pairs'] if r['mode']==n.mode(row)]
        runs,results = zip(*(measure(folder,row,old,case,feet[row['shape']]) for old in ref['runs']))
        comparison = run.wide.rows.baseline.pair(*results)
        passed = comparison['agreement'] and all(r['passed'] for r in runs)
        print(ref['mode'],passed,[(r['endMm'],r['foot']['minimumMm']) for r in runs],flush=True)
        pairs.append(dict(shape=row['shape'],kg=row['kg'],branch=row['branch'],runs=runs,
                          comparison=comparison,passed=passed))
    require(len(pairs)==4 and sources()==pin,'Incomplete comparison')
    return dict(sources=pin,pairs=pairs,passed=all(x['passed'] for x in pairs),
                groundReaction=None,armClearance=None,fullRange=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    text = json.dumps(result,separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
