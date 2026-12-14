"""Screen virtual bent waist supports with both ends of the free line fixed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import endpoint_clearance as mesh

ROOT,READ,w = mesh.ROOT,mesh.READ,mesh.w
OUTPUT = 'project/bent-support.json'
JS = 'scripts/bent_support.js'
OPTIONS = [dict(back=b,up=u,out=x) for b in (200,300) for u in (0,150,300) for x in (0,120)]


def sources():
    if READ(mesh.OUTPUT)['sources']!=mesh.sources():
        raise ValueError('Changed comparison')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [JS,'scripts/bent_support.py',mesh.OUTPUT,'project/rig-poses.json']}


def analyze(table,kg):
    base = READ(mesh.OUTPUT)['cases'][kg]
    flags = np.array([[r[kg] for r in p['frames'] if kg in r] for p in table.values()])
    standing = np.array([p['standing'][kg][0] for p in table.values()])
    posed = np.array([[q[kg][0] for q in p['poses']] for p in table.values()])
    ok = ((flags&w.WALL)==0).all(2)
    matched = ok[:,:,:5].all(2)
    if matched.sum()!=base['scenes'] or matched.any(0).sum()!=base['frames']:
        raise ValueError('Different common frames')
    def count(mask):
        return int((matched&mask).sum())
    for i,v in enumerate(base['rows']):
        if count(((flags[:,:,:,i]&7)!=0).any(2))!=v['after']:
            raise ValueError('Changed control')
    results = []
    for i,setting in enumerate(OPTIONS,5):
        valid = ok[:,:,i]
        f = flags[:,:,:,i]
        both = matched&valid
        if np.any((f[both]&4)!=(flags[:,:,:,1][both]&4)):
            raise ValueError('Free line changed')
        def conflicts(bit):
            return int((both&((f&bit)!=0).any(2)).sum())
        hits = both&((f&7)!=0).any(2)
        pooled = (posed[:,:,i]&w.WALL)==0
        results.append(dict(**setting,retained=int(both.sum()),excluded=count(~valid),
            hits=int(hits.sum()),ownHits=int((valid&((f&7)!=0).any(2)).sum()),own=int(valid.sum()),
            link=conflicts(1),rise=conflicts(2),line=conflicts(4),forearm=conflicts(8),
            arm=conflicts(16),hand=conflicts(32),torso=conflicts(64),lower=conflicts(128),
            standing=int((standing[:,i]!=0).sum()),standingInvalid=int(((standing[:,i]&w.WALL)!=0).sum()),
            pooled=int(pooled.sum()),pooledHits=int((pooled&(posed[:,:,i]!=0)).sum()),
            profiles=int(hits.any(1).sum()),frames=int(hits.any(0).sum()),
            unanimous=int((both&((f&7)!=0).all(2)).sum())))
    full = (flags[:,:,:,5:]&(w.WALL|7))==0
    clear = full.all(2)
    complete = ((~matched[:,:,None]|clear).all(1)&(standing[:,5:]==0))
    return dict(scenes=count(True),rows=results,profileOptions=complete.sum(1).tolist(),
                noOption=count(~clear.any(2)),invalidAll=count(~ok[:,:,5:].any(2)))


def report(original,raised,resolution):
    identity = sources()
    rows,standing,_,_ = mesh.pairs(original,raised)
    payload = dict(resolution=resolution,options=OPTIONS,
                   rows=[dict(row,cases={k:row['cases'][k+'a'] for k in ('60','120') if k in row['cases']})
                         for row in rows],
                   standing={k:standing[k+'a'] for k in ('60','120')})
    data = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                     input=json.dumps(payload,allow_nan=False)))
    cases = {kg:analyze(data['table'],kg) for kg in ('60','120')}
    if sources()!=identity:
        raise ValueError('Changed sources')
    return dict(sources=identity,resolution=resolution,cases=cases,preview=data['preview'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.original,args.raised,32)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
