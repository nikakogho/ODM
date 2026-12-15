"""Compare layouts on common wall-clear observations across all reconstructions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scripts import nine_grip_cases as cases

b,require,prior = cases.b,cases.require,cases.prior
OUTPUT = 'project/nine-grip.json'
GROUPS = dict(first=('firstA','firstSingle'),second=('second',),alternate=('firstB',))


def sources():
    k = 'scripts/nine_grip.py'
    return {**cases.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def read(folder):
    manifest = b.read(folder/'identity.json')
    require(manifest['sources']==cases.sources(),'Changed reconstruction inputs')
    rows = []
    for file,digest in manifest['files'].items():
        raw = (folder/file).read_bytes()
        require(sha256(raw).hexdigest()==digest,'Changed reconstruction data')
        row = json.loads(raw)
        cases.verify(row)
        rows.append(row)
    require(len(rows)==9 and {(r['kg'],r['shape']) for r in rows}==
            {(kg,s) for kg in (60,90,120) for s in ('short','middle','tall')},'Missing combinations')
    return manifest['coverage'],rows


def collect(rows,labels):
    return [item for row in rows for g in row['groups'] if g['label'] in labels for item in g['data']]


def counts(mask):
    return np.count_nonzero(mask,axis=0).tolist()


def compare(data):
    hits = np.array([r['hits'] for r in data],dtype=np.int16)
    flagged = np.array([r['flag'] for r in data],bool)
    require(hits.shape==(len(data),4,9) and hits.min()>=-1 and hits.max()<=255,'Unexpected hit codes')
    eligible = np.all(hits>=0,axis=2)
    shared = np.all(eligible,axis=1)
    result = dict(total=len(data),flagged=int(flagged.sum()),shared=int(shared.sum()),
                  clean=int(sum(shared&~flagged)),modes={})
    for i,label in enumerate(cases.MODES):
        current = hits[:,i,:]
        old = hits[:,0,:]
        present = eligible[:,i]
        dropped = eligible[:,0]&~present
        gained = present&~eligible[:,0]
        def tally(keep):
            before = old[keep]>0
            codes = current[keep]
            after = codes>0
            require(np.all(codes>=0),'Wall crossing included')
            return dict(blocked=counts(after),new=counts(after&~before),cleared=counts(~after&before),
                        hands=counts((codes&1)>0),arms=counts((codes&2)>0),
                        upper=counts((codes&4)>0),lower=counts((codes&8)>0),
                        back=counts((codes&16)>0),line=counts((codes&32)>0))
        result['modes'][label] = dict(wallClear=int(present.sum()),lostToWall=int(dropped.sum()),
              gainedFromWall=int(gained.sum()),lostBlocked=counts(old[dropped]>0),
              gainedBlocked=counts(current[gained]>0),ownBlocked=counts(current[present]>0),
              shared=tally(shared),clean=tally(shared&~flagged))
    return result


def report(folder):
    pin = sources()
    coverage,rows = read(folder)
    totals = {name:compare(collect(rows,groups)) for name,groups in GROUPS.items()}
    breakdown = []
    for row in rows:
        result = {}
        for name,groups in GROUPS.items():
            check = compare(collect([row],groups))
            result[name] = dict(shared=check['shared'],clean=check['clean'],
                blocked={mode:value['shared']['blocked'] for mode,value in check['modes'].items()},
                filtered={mode:value['clean']['blocked'] for mode,value in check['modes'].items()})
        breakdown.append(dict(kg=row['kg'],shape=row['shape'],clips=result))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,branches=prior.BRANCHES,coverage=coverage,totals=totals,breakdown=breakdown,
                mesh=64,verticalShare=.25,gripVerified=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    for clip,c in data['totals'].items():
        print(clip,c['shared'],c['clean'])
        for k,m in c['modes'].items():
            print(k,m['shared']['blocked'],m['clean']['blocked'],flush=True)
