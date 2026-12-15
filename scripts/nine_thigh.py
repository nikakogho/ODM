"""Look for a short-body counterexample to the pelvis mass interval."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_pelvis as t

JS = 'scripts/nine_thigh.js'
OUTPUT = 'project/nine-thigh.json'


def sources():
    pin = t.sources()
    t.require(pin==t.read(t.OUTPUT)['sources'], 'Balance report changed')
    paths = (JS,'scripts/nine_thigh.py',t.OUTPUT)
    return {**pin, **{p:sha256((t.ROOT/p).read_bytes()).hexdigest() for p in paths}}


def covered(cells,start,end):
    # For a fixed pitch the wall and equilibrium bounds are affine in height.
    # Use the wider rectangle enclosing both limits over each 2 mm band.
    def at(point, i):
        z = point['depthMm']
        return z['0']+(z['-200']-z['0'])*i/100
    t.require(len(cells)==100 and end is not None, 'Expected bounded interval')
    remaining = []
    for i,spans in enumerate(cells):
        lo = min(at(start,j) for j in (i,i+1))
        hi = max(at(end,j) for j in (i,i+1))
        if not any(a<=lo and hi<=b for a,b in spans):
            remaining.append(i)
    return remaining


def report():
    pin = sources()
    d = t.read(t.OUTPUT)
    row, = [v for v in d['rows'] if v['kg']==60 and v['shape']=='short']
    windows = row['windows']
    names = ['centred','forward']
    depths = [windows[k]['midpoint']['depthMm']['-100'] for k in names]
    R = t.path.pitch.floor.frame.registration(60)[0]
    first,other,_,_,poses = t.stagger.c.run.first.batches.frames()
    _,later,recording,_ = t.stagger.c.run.second.inputs()
    single = [poses[2*len(first)+i] for i,v in enumerate(other) if v%24==0]
    second = [q for i,q in zip(later,recording,strict=True) if i%24==0]
    def worker(channel):
        n,j = channel
        selected = [poses[i+j*len(first)] for i,v in enumerate(first) if v%24==0]
        payload = dict(id='short',n=n,frames=[dict(kg=60,R=R.tolist(),depths=depths)],
                       extra=selected+single+second)
        result, = json.loads(subprocess.check_output(['node',JS],input=json.dumps(payload),
                             cwd=t.ROOT,text=True,timeout=150))
        findings = {}
        for k,v in windows.items():
            base = covered(result['reference'],v['start'],v['end'])
            remaining = covered(result['spans'],v['start'],v['end'])
            t.require(set(remaining)<=set(base),'Lost a prior exclusion')
            findings[k] = dict(referenceOpen=len(base),openBands=remaining)
        return dict(grid=n,waistIndex=j,paired=len(selected),firstSingle=len(single),
                    secondSingle=len(second),midpointHits=dict(zip(names,result['hits'],strict=True)),
                    findings=findings)
    with ThreadPoolExecutor(max_workers=4) as pool:
        channels = list(pool.map(worker,[(n,j) for n in (28,56) for j in (0,1)]))
    t.require(pin==sources(),'Inputs changed')
    return dict(sources=pin,kg=60,shape='short',midpointMm=dict(zip(names,depths,strict=True)),
                channels=channels,staggered=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(data,indent=2,allow_nan=False)+'\n')
    for r in data['channels']:
        print(r['grid'],r['waistIndex'],[len(v['openBands']) for v in r['findings'].values()])
