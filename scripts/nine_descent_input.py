"""Replay #630 exactly to extract synchronized virtual descent and electrical inputs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_hold_state as old, nine_power_cases as power

motion, ROOT, read, require = old.motion, old.ROOT, old.read, old.require
OUTPUT = 'project/nine-descent-input.json'
COLUMNS = ['paidM','speedMS','lowerY','lowerZ','lowerRad','upperRad',
           'vY','vZ','lowerRate','upperRate','wallN','weakN','pullN','floorN','gapM','comY']


def tag(shape,dt):
    return shape+'-'+str(round(1e6*dt))


def record(job):
    root,shape,dt,added = job
    name = tag(shape,dt)
    floor = motion.short.cases.study.r.floor
    advance = floor.advance
    original = power.ports.battery_state
    half = round(12/dt)
    index = -half-1
    sampled = np.empty((2*half+1,len(COLUMNS)))
    bus = []
    def capture(ctx,m,q,v,paid,speed,step,mu):
        nonlocal index
        out,row = advance(ctx,m,q,v,paid,speed,step,mu)
        require(step==dt,'Different time step')
        if index>=0:
            sampled[index] = (paid,speed,*q,*v,row['wall'],row['weak'],row['pull'],
                              row['floor'],row['gap'],row['com'])
        index+=1
        return out,row
    def terminal(self,d,soc,watts):
        result = original(self,d,soc,watts)
        if index>0:
            amps,volts,_,limited = result
            require(not limited and abs(amps*volts-watts)<1.e-7,'Unmatched terminal power')
            bus.append((amps,volts,watts,d.ocv_v(soc)*amps,soc,d.battery_pack_capacity_a_h))
        return result
    with patch.object(floor,'advance',capture),patch.object(power.ports,'battery_state',terminal):
        motion.simulate(job)
    require(index==2*half+1 and len(bus)==2*half,'Wrong length '+str((index,len(bus))))
    np.save(root/(name+'.npy'),sampled,allow_pickle=False)
    np.save(root/(name+'-bus.npy'),np.asarray(bus),allow_pickle=False)
    print(name,'captured',flush=True)


def generate(path):
    path.mkdir(parents=True)
    cfg = motion.gate()
    require(cfg==read(motion.OUTPUT)['gate'] and cfg['accepted'],'Different comparison')
    jobs = [(path,s,t,cfg['enclosureKg']) for t in motion.STEPS for s in motion.SHAPES]
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(record,jobs,timeout=900))

def bytehash(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(x,bus,records,samples,dt):
    h = round(12/dt)
    require(x.shape==(2*h+1,len(COLUMNS)) and bus.shape==(2*h,6)
            and np.all(np.isfinite(x)) and np.all(np.isfinite(bus)),'Missing or invalid data')
    require(len(records)==h+1 and all(r[0]==h+i for i,r in enumerate(records)),'Broken return clock')
    ref = np.asarray([[r[k] for k in (11,5,8,2,9,10,6)] for r in records])
    got = x[h:,[0,10,12,13,15,6,14]].copy()
    got[:,-1] *= 1000
    require(np.array_equal(got,ref),'Return differs from archive')
    for s in samples.values():
        require(x[s['tick'],:10].tolist()==[s['paidM'],s['speed'],*s['q'],*s['v']],
                'Pose or rate mismatch')
    require(np.max(np.abs(bus[:,0]*bus[:,1]-bus[:,2]))<1e-7 and
            np.all(bus[:,5]==9.),'Different electrical assumption')
    contact = samples['contact']['tick']
    require(np.flatnonzero(x[h:,13]>0)[0]+h==contact,'Wrong first contact')
    # A backward difference is an interval average, not the speed used by
    # the line law at the right endpoint. Keep the observed rate directly.
    delta = np.diff(x[h:,0])/dt - x[h+1:,1]
    return dict(returnSamples=h+1,contactTick=contact,preContactSeconds=(contact-h)*dt,
                maxRateErrorBeforeContactMS=float(np.max(abs(delta[:contact-h-1]))),
                maxRateErrorReturnMS=float(np.max(abs(delta))),
                minWallBeforeContactN=float(min(x[h:contact,10])),
                minPullBeforeContactN=float(min(x[h:contact,12])),
                maxPayoutSpeedMS=float(max(x[h:,1])))


def report(folder):
    old_data = read(old.OUTPUT)
    prior = read(motion.OUTPUT)
    require(motion.sources()==prior['sources'],'Stale motion')
    pins = {p:bytehash(ROOT/p) for p in (old.OUTPUT,motion.OUTPUT,'scripts/nine_descent_input.py',
            'scripts/nine_power_cases.py','scripts/nine_hold_state.py','scripts/nine_region_motion.py')}
    require(pins[motion.OUTPUT]==old_data['sources'][motion.OUTPUT],'Unmatched samples')
    rows = []
    for case in old_data['rows']:
        dt,kg,shape = [case[k] for k in ('dt','kg','shape')]
        name = tag(shape,dt)
        tick = str(round(1e6*dt))
        sub = folder/shape/tick/str(kg)
        floor = sub/f'floor-{tick}.json'
        raw = sub/f'revised-{tick}.json'
        require(bytehash(raw)==case['rawHash'] and bytehash(floor)==case['floorHash'],
                'Replay changed')
        sampled,bus = [folder/(name+s+'.npy') for s in ('','-bus')]
        summary = compare(np.load(sampled,allow_pickle=False),np.load(bus,allow_pickle=False),
                          read(floor),case['samples'],dt)
        rows.append(dict(shape=shape,dt=dt,kg=kg,rawHash=case['rawHash'],floorHash=case['floorHash'],
                         sampleHash=bytehash(sampled),busHash=bytehash(bus),**summary))
    require(len(rows)==4,'Missing controls')
    return dict(sources=pins,columns=COLUMNS,busColumns=['amps','volts','watts','internalWatts',
                'stateOfCharge','capacityAh'],rows=rows,spatialMotion=None,
                scope='Original 881-cell planar run. Samples at step input, terminal power per interval. '
                      'Reusing recorded payout prescribes motion of the drive independently of load.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.generate:
        generate(args.folder)
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
