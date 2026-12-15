"""Compare central arrangements on reference poses and every previously affected drawing."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
import subprocess

from scripts import nine_core as core

run,replay = core.run,core.replay
ROOT,read,require = core.ROOT,core.read,core.require
JS = 'scripts/nine_column.js'
IDS,GRIDS = replay.IDS,replay.GRIDS
KEYS = ['base']+[key+str(h) for h in (10,45) for key in ('bottom','middle','top')]
CACHE = ROOT/'tmp/nine-column-cache'


def sources():
    pin = core.sources()
    require(pin==read(core.OUTPUT)['sources'],'Changed earlier checks')
    files = [JS,'scripts/nine_column.py',core.OUTPUT]
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def batch(payload,pin):
    digest = run.first.batches.digest
    token = digest([pin,payload])
    file = CACHE/(token+'.json')
    if file.exists():
        item = json.loads(file.read_bytes())
        data = item['data']
        require(item['digest']==digest([token,data]),'Changed checkpoint')
    else:
        raw = subprocess.check_output(['node',JS],cwd=ROOT,input=json.dumps(payload,allow_nan=False),
                                      text=True,timeout=180)
        data = json.loads(raw)
        tmp = file.with_suffix('.part')
        tmp.write_text(json.dumps(dict(data=data,digest=digest([token,data]))),encoding='utf8')
        tmp.replace(file)
    require(list(data['variants'])==KEYS and all(len(row)==len(KEYS) for row in data['rows']),
            'Changed placements')
    return data


def screen(label,times,offsets,poses,old,layouts):
    reference = old is None
    pin = sources()
    CACHE.mkdir(exist_ok=True,parents=True)
    channels = [(n,j) for n in GRIDS for j in range(len(offsets))]
    if reference:
        chosen = {p:list(range(len(times))) for p in IDS}
    else:
        baseline = replay.summarize(replay.flags(old,times,offsets))
        require(baseline==read(replay.OUTPUT)['groups'][label]['split'],'Changed recording')
        chosen = {p:[i for i in range(len(times)) if any(any(old[p,n][i+off].values())
                  for n,off in product(GRIDS,offsets))] for p in IDS}
        require(sum(map(len,chosen.values()))==baseline['any']['drawings'],'Changed selection')

    def worker(key):
        p,n = key
        picks = [i+off for off in offsets for i in chosen[p]]
        payload = dict(id=p,n=n,reference=reference,frames=[] if reference else [poses[i] for i in picks])
        result = batch(payload,pin)
        require(len(result['rows'])==len(picks),'Incomplete replay')
        for i,row in zip(picks,result['rows'],strict=True):
            expected = dict(body=[],harness=[]) if reference else old[p,n][i]
            require(row[0]==expected,'Changed original split control')
        return key,result

    hits = {k:{c:{} for c in channels} for k in KEYS}
    spans = {}
    with ThreadPoolExecutor(max_workers=10) as pool:
        for (p,n),result in pool.map(worker,product(IDS,GRIDS),timeout=360):
            require(layouts.setdefault(p,result['variants'])==result['variants'],'Setting changed')
            spans[p,n] = result['spans']
            for j in range(len(offsets)):
                for pos,i in enumerate(chosen[p]):
                    row = result['rows'][pos+j*len(chosen[p])]
                    for key,v in zip(KEYS,row,strict=True):
                        pairs = replay.run.first.pairs(v)
                        if pairs:
                            require(not {idx for idx,_ in pairs}-{4,7,8},'Changed rear result')
                            hits[key][n,j][p,times[i]] = pairs
    results = {}
    for key,by_channel in hits.items():
        seen = set.union(*(set(v) for v in by_channel.values()))
        all_checks = set.intersection(*(set(v) for v in by_channel.values()))
        parts,boxes = Counter(),Counter()
        for item in seen:
            pairs = set.union(*(v.get(item,set()) for v in by_channel.values()))
            parts.update({part for _,part in pairs})
            boxes.update({idx for idx,_ in pairs})
        results[key] = dict(affected=len(seen),every=len(all_checks),parts=dict(sorted(parts.items())),
                            boxes={str(i):boxes[i] for i in (4,7,8)})
    print(label,[(k,r['affected']) for k,r in results.items()],flush=True)
    return results,spans


def collect():
    pin = sources()
    layouts,results,spans = {},{},{}
    results['reference'],_ = screen('reference',range(17),[0],None,None,layouts)
    times,other,_,_,poses = run.first.batches.frames()
    old = run.evaluate(poses)[0]
    for label,indices,offsets in [('firstPaired',times,[0,len(times)]),('firstSingle',other,[2*len(times)])]:
        results[label],spans[label] = screen(label,indices,offsets,poses,old,layouts)
    _,times,poses,_ = run.second.inputs()
    old = run.evaluate(poses)[0]
    results['secondSingle'],spans['secondSingle'] = screen('secondSingle',times,[0],poses,old,layouts)
    require(pin==sources(),'Inputs changed')
    return layouts,results,spans


if __name__=='__main__':
    collect()
