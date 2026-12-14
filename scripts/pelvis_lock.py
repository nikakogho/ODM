"""Compare one fixed support shape with the moving replay's window registration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import arm_gaps as a

ROOT,READ,w = a.ROOT,a.READ,a.w
JS = 'scripts/pelvis_lock.js'


def sources():
    return {**a.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                              for k in [JS,'scripts/pelvis_lock.py']}}


def samples(original,raised):
    previous,standing,meta,_ = a.b.mesh.pairs(original,raised)
    clock = {kg:iter(zip(v[0],v[1],strict=True)) for kg,v in meta.items()}
    old = {}
    for row in previous:
        cases = {k:row['cases'][k+'a'] for k in meta if k in row['cases']}
        key, = {next(clock[k]) for k in cases}
        if key in old:
            raise ValueError('Repeated clip frame')
        old[key] = dict(row,cases=cases)
    if any(list(v) for v in clock.values()):
        raise ValueError('Missing earlier scenes')
    clips = {k:w.study.load(k) for k in w.rig.source.PLAN['files']}
    recordings,_ = w.line.recordings()
    rows,times = [],[]
    for name,(p,ids,_) in clips.items():
        other, = [k for k in clips if k!=name]
        models = [w.study.evaluate(clips[other][0],p,method)[0] for method in w.study.BASES]
        features = w.rig.features(p)[0]
        waist,arms,flagged = recordings[name]
        l,r,f = waist[ids].transpose(1,0,2)
        x = w.rig.unit(r-l)
        y = w.rig.unit(np.cross(x,f-r))
        directions = (arms[ids,:,3]-arms[ids,:,2])@np.stack([x,y,np.cross(y,x)],axis=2)
        for j,i in enumerate(ids):
            if flagged[i] or not np.isfinite(directions[j]).all():
                continue
            times.append((name,int(i)))
            pose = w.reach.hand.replay.pose(features[j])
            hands = {}
            for side,key in zip('LR',('left','right'),strict=True):
                wrist = .5*(p[side+'WRA'][j]+p[side+'WRB'][j])
                pose[key]['lowerArm'] = w.rig.unit((wrist-p[side+'ELB'][j])[None])[0].tolist()
                hands[side] = w.rig.unit(directions[j,'LR'.index(side)][None])[0].tolist()
            changes = [{s:{m:pred[s][m]['shoulder'][j].tolist() for m in w.study.METHODS}
                        for s in 'LR'} for pred in models]
            ref = old.pop((name,i),None)
            if ref is not None:
                if changes!=ref['changes']:
                    raise ValueError('Different shoulder motion')
                for side,key in zip('LR',('left','right'),strict=True):
                    np.testing.assert_allclose(hands[side],ref['hands'][side],rtol=0,atol=1e-9)
                    np.testing.assert_allclose(pose[key]['lowerArm'],ref['pose'][key]['lowerArm'],rtol=0,atol=1e-9)
                rows.append(ref)
            else:
                rows.append(dict(pose=pose,hands=hands,changes=changes,cases={}))
    if old:
        raise ValueError('Missing earlier poses')
    return rows,times,{k:standing[k+'a'] for k in meta}


def measure(original,raised,resolution):
    identity = sources()
    rows,times,standing = samples(original,raised)
    offsets = {kg:[dict(i=i,delta=np.linalg.norm(np.array(r['cases'][kg]['high'])-c['high'],axis=1).tolist())
                   for i,r in enumerate(rows) if kg in r['cases']] for kg,c in standing.items()}
    payload = dict(rows=rows,standing=standing,resolution=resolution,setting=a.b.OPTIONS[a.OPTION])
    table = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                       input=json.dumps(payload,allow_nan=False)))
    if identity!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=identity,resolution=resolution,times=times,offsets=offsets,table=table)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    parser.add_argument('--resolution',type=int,default=32,choices=(32,64))
    args = parser.parse_args()
    result = measure(args.original,args.raised,args.resolution)
    with args.output.open('x',encoding='utf-8') as fp:
        json.dump(result,fp,allow_nan=False)
