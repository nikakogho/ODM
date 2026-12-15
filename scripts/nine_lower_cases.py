"""Reconstruct only the matched poses that crossed a lower support in any layout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_grip_overlap as prior, nine_elbow as elbow

study = prior.study
cases,b,require = study.cases,study.b,study.require


def sources():
    pin = prior.sources()
    require(pin==b.read(prior.OUTPUT)['sources'],'Changed shared observations')
    other = elbow.sources()
    require(all(pin.get(k,v)==v for k,v in other.items()),'Changed segment definitions')
    return {**pin,**other,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prior.OUTPUT,'scripts/nine_lower_cases.py')}}


def prepare(folder,grip):
    pin = sources()
    folder.mkdir()
    coverage,rows = study.read(grip)
    eyes,ends,groups,radius = cases.prior.inputs()
    require(cases.augment(groups)==coverage,'Different observations')
    def worker(case):
        shape,base = case[:2]
        row, = [r for r in rows if (r['kg'],r['shape'])==(base.kg,shape)]
        trials = [cases.prior.trial(case,eyes,ends,x)[1] for x in cases.prior.BRANCHES]
        selected = []
        for old,group in zip(row['groups'],groups,strict=True):
            require(old['label']==group['label'],'Changed group')
            for record,pose in zip(old['data'],group['rows'],strict=True):
                require(record['index']==pose['index'] and record['flag']==pose['flag'],'Changed frame')
                hits = record['hits']
                if min(map(min,hits))<0:
                    continue
                for j,values in enumerate(hits):
                    if any(v&8 for v in values):
                        selected.append(dict(**pose,label=old['label'],mode=j,values=values))
        payload = dict(kg=base.kg,shape=shape,trials=trials,radius=radius,rows=selected)
        path = folder/f'{shape}-{base.kg}.json'
        with path.open('x',encoding='utf8') as stream:
            json.dump(payload,stream,allow_nan=False,separators=(',',':'))
        print(path.name,len(selected),flush=True)
        return path.name,sha256(path.read_bytes()).hexdigest()
    with ThreadPoolExecutor(max_workers=5) as pool:
        files = dict(pool.map(worker,cases.prior.d.prepare()))
    require(len(files)==9 and sources()==pin,'Input changed')
    (folder/'identity.json').write_text(json.dumps(dict(sources=pin,files=files)),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--grip',type=Path,required=True)
    args = parser.parse_args()
    prepare(args.folder,args.grip)
