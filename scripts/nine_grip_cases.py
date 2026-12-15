"""Compare wrist position and hand direction on the same two recorded clocks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_branch as prior, nine_batches as batches, hand_replay as hand

b,require,rig = prior.b,prior.require,hand.rig
JS = 'scripts/nine_grip_cases.js'
MODES = ('original','turn','midpoint','both')


def sources():
    pin = prior.sources()
    require(pin==b.read(prior.OUTPUT)['sources'],'Changed arm comparisons')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prior.OUTPUT,JS,'scripts/nine_grip_cases.py')}}


def augment(groups):
    coverage = {}
    for clip in hand.replay.sample()[0]:
        first = clip==batches.CLIP
        raw = rig.source.load(clip,rig.LABELS+hand.EXTRA+(['LFWT'] if first else []))
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        good = valid & np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in hand.EXTRA])
        require(np.array_equal(good,valid),'New missing markers. Revisit comparisons.')
        rays,flags = hand.directions(raw,valid)
        kept = np.flatnonzero(valid)
        coverage[clip] = dict(total=len(valid),complete=len(kept),missingExtra=int(sum(valid&~good)),
                              flagged=int(flags.sum()))
        for group in groups:
            if group['label'].startswith('first')!=first:
                continue
            times = np.array(group['times'])
            idx = np.searchsorted(kept,times)
            require(np.array_equal(kept[idx],times),'Changed recording clock')
            q = {k:v[times] for k,v in raw.items()}
            rear = q['RBWT']-q['LBWT']
            flank = q['RFWT']-q['RBWT']
            axes = batches.motion.markers.axes
            basis = axes(rear,flank)
            if group['label']=='firstB':
                basis = axes(rear+q['RFWT']-q['LFWT'],flank+q['LFWT']-q['LBWT'])
            require(np.isfinite(basis).all(),'Missing waist markers')
            def local(x):
                return np.einsum('ij,ijk->ik',rig.unit(x),basis)
            fore,dirs = {},{}
            for side,key in (('L','left'),('R','right')):
                a,w,e,tip = (q[side+k] for k in ('WRA','WRB','ELB','FIN'))
                mid = (a+w)/2
                fore[side],dirs[side] = local(mid-e),local(tip-mid)
                control = np.array([p[key]['lowerArm'] for p in group['poses']])
                require(np.max(np.abs(local(a-e)-control))<1e-8,'Mismatched wrist coordinates')
                if group['label']!='firstB':
                    require(np.max(np.abs(dirs[side]-rays[side][idx]))<1e-10,'Changed hand direction')
            group['rows'] = [dict(pose=p,index=int(times[i]),flag=bool(flags[idx[i]]),
                               fore={k:v[i].tolist() for k,v in fore.items()},
                               rays={k:v[i].tolist() for k,v in dirs.items()})
                             for i,p in enumerate(group.pop('poses'))]
            del group['times']
    return coverage


def verify(entry):
    ref, = [r for r in b.read(prior.OUTPUT)['rows']
            if (r['kg'],r['shape'])==(entry['kg'],entry['shape'])]
    for group,old in zip(entry['groups'],ref['groups'],strict=True):
        require(group['label']==old['label'],'Wrong group')
        ctrl = np.array([r['hits'][0] for r in group['data']])
        for key,mask in [('stats',np.ones(len(ctrl),bool)),('common',(ctrl>=0).all(axis=1))]:
            for col,expected in zip(ctrl[mask].T,old[key],strict=True):
                values = col[col>=0]
                require(len(values)==expected['eligible'] and int(sum(values>0))==expected['any'],
                        'Changed matched counts')
                for bit,name in enumerate(('high','low','back','line','projected','fixed'),2):
                    require(int(sum((values&(1<<bit))!=0))==expected[name],'Changed obstruction')


def run(folder):
    pin = sources()
    folder.mkdir()
    eyes,ends,groups,radius = prior.inputs()
    coverage = augment(groups)
    print(coverage,flush=True)
    def worker(case):
        shape,base = case[:2]
        trials = [prior.trial(case,eyes,ends,x)[1] for x in prior.BRANCHES]
        payload = dict(shape=shape,trials=trials,groups=groups,radius=radius)
        data = subprocess.check_output(['node',JS],cwd=b.ROOT,text=True,timeout=540,
                  input=json.dumps(payload,allow_nan=False,separators=(',',':')))
        record = dict(kg=base.kg,shape=shape,groups=json.loads(data))
        verify(record)
        path = folder/f'{shape}-{base.kg}.json'
        with path.open('x',encoding='utf8') as stream:
            json.dump(record,stream,separators=(',',':'),allow_nan=False)
        print(path.name,flush=True)
        return path.name,sha256(path.read_bytes()).hexdigest()
    with ThreadPoolExecutor(max_workers=6) as pool:
        files = dict(pool.map(worker,prior.d.prepare()))
    require(len(files)==9 and pin==sources(),'Changed inputs')
    result = dict(sources=pin,files=files,coverage=coverage)
    (folder/'identity.json').write_text(json.dumps(result),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)
