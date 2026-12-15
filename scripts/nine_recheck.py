"""Can the frozen translation reproduce and remove the previously flagged cases?"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

from scripts import nine_shift as shift

first,second,motion = shift.first,shift.second,shift.motion
ROOT,read,require = shift.ROOT,shift.read,shift.require
OUTPUT = 'project/nine-recheck.json'


def sources():
    pin = shift.sources()
    require(pin==read(shift.OUTPUT)['sources'],'Changed translation study')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                     for k in ('scripts/nine_recheck.py',shift.OUTPUT)}}


def select(data,indices,offsets,poses,expected):
    # Include every waist estimate for a selected shape and time, including
    # channels that were clear before. Keep layouts and meshes paired as well.
    require(first.compare(data,indices,offsets,motion.IDS)==expected,'Changed baseline')
    chosen = {name:[] for name in motion.IDS}
    for name in motion.IDS:
        for j,t in enumerate(indices):
            if any(any(r.values()) for n,offset in product(motion.GRIDS,offsets)
                   for r in data[name,n][offset+j]):
                chosen[name].append((t,j))
    inputs = {name:[poses[offset+j] for offset in offsets for _,j in picks]
              for name,picks in chosen.items()}
    old = {(name,n):[data[name,n][offset+j] for offset in offsets for _,j in picks]
           for name,picks in chosen.items() for n in motion.GRIDS}
    return chosen,inputs,old


def replay(inputs,old):
    def worker(key):
        name,n = key
        if not inputs[name]:
            return key,[]
        payload = dict(id=name,n=n,frames=inputs[name],reference=False,
                       shifts=[dict(up=0,back=0),dict(up=0,back=10)])
        raw = subprocess.check_output(['node',shift.JS],cwd=ROOT,input=json.dumps(payload,allow_nan=False),
                                      text=True,timeout=120)
        rows = json.loads(raw)
        require([before for before,after in rows]==old[key],'Changed original crossings')
        return key,[after for before,after in rows]
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(worker,old,timeout=240))


def compare(chosen,old,new,waists):
    def channels(data,i):
        return {(n,waist):{(name,t,kind,box,surface)
                for name,picks in chosen.items() for pos,(t,_) in enumerate(picks)
                for kind in ('body','harness')
                for box,surface in data[name,n][len(picks)*j+pos][i][kind]}
                for n in motion.GRIDS for j,waist in enumerate(waists)}
    total = sum(map(len,chosen.values()))
    results = dict(selected=total,instants=len({t for picks in chosen.values() for t,_ in picks}))
    for i,mode in enumerate(motion.MODES):
        before,after = channels(old,i),channels(new,i)
        results[mode] = dict(base=shift.summarize(before,before),back10=shift.summarize(after,before))
    return results


def section(data,indices,offsets,poses,expected):
    chosen,inputs,old = select(data,indices,offsets,poses,expected)
    new = replay(inputs,old)
    return compare(chosen,old,new,['three','four'][:len(offsets)])


def recording_one():
    indices,missing,data = first.batches.assemble()
    kept,other,_,_,poses = first.batches.frames()
    require((indices,missing)==(kept,other),'Changed ordering')
    saved = read(first.OUTPUT)
    a = section(data,indices,[0,len(indices)],poses,saved['matched']['agreement'])
    b = section(data,missing,[2*len(indices)],poses,saved['originalOnly']['agreement'])
    return a,b


def recording_two():
    _,times,offset,data = second.assemble()
    prefix,indices,poses,_ = second.inputs()
    require(indices==times and offset==len(prefix),'Changed ordering')
    return section(data,times,[offset],prefix+poses,read(second.OUTPUT)['agreement'])


def report():
    pin = sources()
    require(shift.report()==read(shift.OUTPUT),'Failed fixed translation controls')
    a,b = recording_one()
    c = recording_two()
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,firstPaired=a,firstSingle=b,secondSingle=c,
                previouslyClear=None,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
