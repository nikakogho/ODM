"""Paired three-dimensional free descent with an early two-foot stopping rule."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import nine_trim_descent_input as initial, nine_trim_descent_kernel as kernel

ROOT,read,require = initial.ROOT,initial.read,initial.require
replay = initial.replay
setup = initial.setup
OUTPUT = 'project/nine-trim-descent.json'
COLUMNS = ['tick','leftMm','rightMm','leftWallN','rightWallN','leftPullN','rightPullN',
           'eyeXmm','stepBoundMm']


def sources():
    pins = initial.sources()
    for p in ('scripts/nine_trim_descent.py','scripts/nine_trim_descent_kernel.py'):
        pins[p] = sha256((ROOT/p).read_bytes()).hexdigest()
    return pins


def radius(rings,centre):
    # The maximum radius of an elliptic ring from the centre is bounded
    # by distance to its midpoint plus the norm of its two-axis map.
    return max(float(np.linalg.norm(row[:3]-centre)+np.linalg.norm(row[3:].reshape(2,3),2))
               for foot in rings for row in foot)


def commands(folder,r):
    filename = folder/(replay.name(r)+'.npy')
    require(sha256(filename.read_bytes()).hexdigest()==r['sampleHash'],'Unmatched payout')
    data = np.load(filename,allow_pickle=False)
    first = round(12/r['dt'])
    end = r['contactTick']
    require(np.all(data[first:end,13]==0.) and data[end,13]>0 and np.min(data[first:end,14])>0,
            'Changed floor state')
    return np.ascontiguousarray(data[first:end,:2])


def run(job):
    row,c,other,args,cmd,work = job
    dt = row['dt']
    name = c['case']
    start = round(12/dt)
    y,p,origin,rings,props = args
    bound = radius(rings,p.rL)
    a,m,stop,final = kernel.integrate(y.copy(),p,origin,rings,props,cmd,dt,bound)
    require(len(a)>0 and np.isfinite(a).all() and np.isfinite(m).all() and
            np.isfinite(final).all(),'Invalid state')
    gaps = a[:,:2].min(axis=1)
    require(min(gaps)>0. and np.all(gaps[:-1]>2*a[:-1,7]),'Floor guard failed')
    if len(a)>1:
        require(np.all(a[:-1,:2]-a[1:,:2]<=a[:-1,7:8]+1.e-9),'Motion bound violated')
    split = a[:,1]-a[:,0]
    k = int(np.argmax(abs(split)))
    i = len(a)-1
    z = dict(case=name,zeroYz=other,momentKgMm=c['momentKgMm'],radiusM=bound,
             endTick=start+i,stop=[None,'clearance guard','load regime'][stop],
             initialState=y.tolist(),finalState=final.tolist(),
             finalCommand=dict(paidM=cmd[i,0],speedMS=cmd[i,1]),
             peakSplitMm=float(abs(split[k])),peakSplitTick=start+k,
             minPullN=m[0],minWallN=m[1],wallSpareN=m[2],jointMarginRad=m[3],usageSpare=m[4],
             minGapMm=float(min(gaps)),peakWallSplitN=float(max(abs(a[:,3]-a[:,2]))),
             peakPullSplitN=float(max(abs(a[:,5]-a[:,4]))))
    suffix = '-alt' if other else ''
    stem = f"{replay.name(row)}-{row['cellsPerSide']}-{name}{suffix}"
    with (work/(stem+'.npy')).open('xb') as stream:
        np.save(stream,a,allow_pickle=False)
    print(stem,start+i,z['stop'],a[i,:2],z['peakSplitMm'],flush=True)
    return row,z,a


def summarize(group,ref):
    row = group[0][0]
    dt = row['dt']
    first = round(12/dt)
    shared = min(len(a) for _,_,a in group)-1
    baseline = group[0][2]
    require(group[0][0]['cellsPerSide']==881 and group[0][1]['case']=='centred','Wrong baseline')
    # Confirm the symmetric result against the earlier 3D run up to our
    # earlier guard. The transverse upper terms preserve centred pitch.
    old = initial.trim.select(replay.OUTPUT,row['kg'],dt)
    n = 0
    for sample in old['matched']['trace']:
        t = sample['tick']-first
        if t>=len(baseline):
            continue
        b = baseline[t]
        _,_,_,_,_,_,_,_,wall,_,pull,_,gap,_ = sample['model']
        np.testing.assert_allclose([*b[:2],sum(b[2:4]),*b[4:6]],
                                   [1000*gap,1000*gap,wall,pull,pull],rtol=0,atol=1.e-6)
        n += 1
    require(n>=2,'No shared baseline')
    rows = []
    for size in (881,725):
        cases = []
        for src,z,a in group:
            if src['cellsPerSide']!=size:
                continue
            idx = sorted({*range(0,len(a),round(.25/dt)),z['peakSplitTick']-first,len(a)-1,
                          int(np.argmax(abs(a[:,3]-a[:,2]))),int(np.argmax(abs(a[:,5]-a[:,4]))),
                          shared})
            z.update(commonTick=first+shared,trace=[[first+i,*a[i].tolist()] for i in idx],
                     commonDeltaFrom881Centred=(a[shared]-baseline[shared]).tolist())
            cases.append(z)
        zero,pos,neg = cases[:3]
        require(zero['peakSplitMm']<1.e-7 and pos['endTick']==neg['endTick']
                and pos['stop']==neg['stop'],'Unmatched controls')
        rows.append(dict(shape=row['shape'],kg=row['kg'],dt=dt,cellsPerSide=size,
                         contactTick=ref['contactTick'],sampleHash=ref['sampleHash'],
                         matchedBaselineChecks=n,cases=cases))
    return rows


def report(folder,work):
    pin = sources()
    work.mkdir(parents=True)
    ref = read(replay.SOURCE)
    require(ref['columns']==replay.COLUMNS,'Changed inputs')
    rows = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for sample in ref['rows']:
            jobs = []
            cmd = commands(folder,sample)
            for width in (881,725):
                row = initial.trim.select(initial.trim.OUTPUT,sample['kg'],sample['dt'],width)
                selected = [(c,False) for c in row['cases'][:3]]
                if width==725:
                    selected.append((row['cases'][1],True))
                for c,other in selected:
                    args = setup(row,c,zero_yz=other)
                    jobs.append((row,c,other,args,cmd,work))
            batch = list(pool.map(run,jobs))
            rows.extend(summarize(batch,sample))
    require(len(rows)==8 and pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,columns=COLUMNS,
                scope='Virtual prescribed payout only. Stop at twice the current step closing bound '
                'or before the first original floor reaction. Gap values are geometric. '
                'Each side normal sums two wall forces. No pressure or ground force model.',
                physicalFit=None,landing=None,stability=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output file')
    data = report(args.folder,args.work)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,indent=2)
        stream.write('\n')
