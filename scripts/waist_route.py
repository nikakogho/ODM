"""Screen the complete virtual waist route on both recorded climbs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import shoulder_travel as study

reach, rig = study.reach, study.rig
line = reach.line
ROOT = reach.ROOT
JS = 'scripts/waist_route.js'
OUTPUT = 'project/waist-route.json'
WIDTHS = [-120, -60, 0, 60, 120]
REAR = [dict(depth=d) for d in (0, 100, 200, 300)]
MODES = ('fixed', 'chest', 'back')
BITS = dict(link=1, rise=2, line=4, forearm=8, upperArm=16, hand=32, torso=64, lower=128,
            linkForearm=8192, riseForearm=16384, lineForearm=32768)
WALL = 4096


def sources():
    names = [JS, 'scripts/waist_route.py', study.OUTPUT]
    return {**study.sources(), **{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in names}}


def sample(original, raised):
    clips = {k: study.load(k) for k in rig.source.PLAN['files']}
    recordings, _ = line.recordings()
    n = line.N
    windows = [(k,i) for k,(w,_,_) in recordings.items() for i in range(0,len(w)-n+1,n)]
    data = line.prepare(recordings, windows, 0)
    starts = [(k,i) for k,i in windows if np.isfinite(recordings[k][0][i:i+n]).all()]
    basis = np.concatenate([reach.registration(recordings[k][0][i:i+n]) for k,i in starts])
    labels = np.repeat(data[3], n)
    indices = np.concatenate([np.arange(i,i+n) for k,i in starts])
    rows = [dict(cases={}) for _ in indices]
    prior = json.loads((ROOT/reach.routes.OUTPUT).read_bytes())['motion']
    initial, position, keep, marker = {}, {}, {}, {}
    for kg in ('60','120'):
        geometry = line.starts(int(kg), original, raised)
        eyes, anchors, wall = geometry
        centre = eyes[0].mean(0)
        initial[kg] = dict(low=(eyes[0]-centre).tolist(), high=(eyes[-1]-centre).tolist(),
                           anchors=(anchors-centre).tolist(), normal=[0,0,1], wall=wall-centre[2])
        _, linked, valid, _ = line.compare(data, geometry)
        marker[kg] = linked[:, -1].min((1,2)) <= 50
        check = dict(retained=prior[kg]['frames'], previous=int(valid.sum()))
        keep[kg] = reach.controls(data, np.ones(len(rows),bool), basis, geometry, check, rows, kg)
        position[kg] = dict(waistFrames=len(rows), retained=int(keep[kg].sum()))
    recorded = np.zeros(len(rows),dtype=bool)
    arms = data[2] @ basis[:, None]
    for name,(p, ids, _) in clips.items():
        other, = [k for k in clips if k != name]
        train = clips[other][0]
        subset = np.flatnonzero((labels == name) & np.isin(indices, ids))
        recorded[subset] = True
        take = np.searchsorted(ids, indices[subset])
        variables = rig.features(p)[0][take]
        models = [study.evaluate(train,p,method)[0] for method in study.BASES]
        for j,(k,h) in enumerate(zip(subset,take,strict=True)):
            q = reach.hand.replay.pose(variables[j])
            hands = {}
            for i,(side,key) in enumerate(zip('LR', ('left','right'))):
                sho, elbow, wrist, tip = arms[k,i]
                q[key]['lowerArm'] = rig.unit((wrist-elbow)[None])[0].tolist()
                hands[side] = rig.unit((tip-wrist)[None])[0].tolist()
                if not np.allclose(q[key]['upperArm'],rig.unit((elbow-sho)[None])[0],atol=1e-7):
                    raise ValueError('Arm frame mismatch')
            changes = [{s:{m:pred[s][m]['shoulder'][h].tolist() for m in study.METHODS} for s in 'LR'}
                       for pred in models]
            rows[k].update(pose=q,hands=hands,changes=changes)
    for kg,mask in keep.items():
        position[kg]['missing'] = int((mask & ~recorded).sum())
        mask &= recorded
        position[kg]['usable'] = int(mask.sum())
    union = keep['60'] | keep['120']
    selected = []
    for k in np.flatnonzero(union):
        rows[k]['cases'] = {kg:c for kg,c in rows[k]['cases'].items() if keep[kg][k]}
        selected.append(rows[k])
    meta = {kg: (labels[v], indices[v], marker[kg][v]) for kg,v in keep.items()}
    return selected, initial, meta, position


def analyze(table, kg, meta, rear=False):
    names = list(table)
    labels, indices, marker = meta
    standing = np.array([t['rest'][kg][0] for t in table.values()])
    pooled = np.array([[s[kg][0] for s in t['pooled']] for t in table.values()])
    # axes are drawing, observed frame, shoulder model and width
    bits = np.array([[r[kg] for r in t['frames'] if kg in r] for t in table.values()])
    if bits.shape != (13,len(labels),len(MODES),len(WIDTHS)+len(REAR)) or (standing & WALL).any():
        raise ValueError('Incomplete geometry grid')
    choices = list(range(len(WIDTHS)))
    if rear:
        choices = [WIDTHS.index(0)] + list(range(len(WIDTHS),len(WIDTHS)+len(REAR)))
    standing, bits = standing[:,choices], bits[:,:,:,choices]
    ok = (bits & WALL) == 0
    matched = ok.all((2,3))
    if not matched.any(1).all():
        raise ValueError('One or more profiles have no common frames')
    def count(mask):
        return int((matched & mask).sum())
    def detail(flags):
        hit = flags != 0
        return dict(hits=count(hit), profiles=int((matched & hit).any(1).sum()),
                    frames=int((matched & hit).any(0).sum()),
                    regions={key:count((flags & value)!=0) for key,value in BITS.items()},
                    oldPath=count((flags & 6)!=0), linkOnly=count((flags & 7)==1),
                    near=count(hit & marker), far=count(hit & ~marker),
                    clips={k:count(hit & (labels==k)) for k in sorted(set(labels))})
    rows = []
    for i,choice in enumerate(choices):
        flags = bits[:,:,:,i]
        all_three = (flags != 0).all(2)
        any_model = (flags != 0).any(2)
        failures = matched & any_model
        windows = {(labels[j],int(indices[j]//line.N)) for j in np.flatnonzero((matched & all_three).any(0))}
        same = np.bitwise_and.reduce(flags,axis=2)
        still = pooled[:,:,choice]
        eligible = (still & WALL)==0
        rows.append(dict(pooledValid=int(eligible.sum()), pooledHits=int((eligible & (still>0)).sum()),
            ownModels={key:dict(scenes=int(ok[:,:,j,i].sum()), hits=int(((flags[:,:,j]!=0)&ok[:,:,j,i]).sum()))
                       for j,key in enumerate(MODES)}, delta=WIDTHS[choice] if choice<len(WIDTHS) else 0,
            rearDepth=None if choice<len(WIDTHS) else REAR[choice-len(WIDTHS)]['depth'],
            standing=int((standing[:,i]!=0).sum()), standingForearm=int(((standing[:,i]&8)!=0).sum()),
            previousStanding=int(((standing[:,i]&6)!=0).sum()),
            models={key:detail(flags[:,:,j]) for j,key in enumerate(MODES)},
            unanimous=count(all_three), unanimousWindows=len(windows),
            unanimousLinkForearm=count((same & BITS['linkForearm'])!=0),
            anyModel=count(any_model), failuresByProfile=dict(zip(names,failures.sum(1).tolist(),strict=True)),
            clearProfiles=[name for j,name in enumerate(names) if not standing[j,i] and not failures[j].any()],
            ownMatched=int(ok[:,:,:,i].all(2).sum()),
            ownFailures=int((ok[:,:,:,i].all(2) & any_model).sum())))
    base = choices.index(WIDTHS.index(0))
    if rows[base]['previousStanding'] != 2:
        raise ValueError('Original standing pose no longer matches')
    every = (bits!=0).all((2,3)) & matched
    common_part = np.bitwise_and.reduce(np.bitwise_and.reduce(bits,axis=3),axis=2)
    return dict(scenes=int(matched.sum()), frames=int(matched.any(0).sum()),
                byProfile=dict(zip(names,matched.sum(1).tolist(),strict=True)),
                markerNear=count(marker), markerFar=count(~marker),
                unavoidable=int(every.sum()), unavoidableProfiles=int(every.any(1).sum()),
                alwaysLinkForearm=count((common_part & BITS['linkForearm'])!=0),
                adjustable=[name for name in names if any(name in r['clearProfiles'] for r in rows)],
                rows=rows)


def report(original,raised,resolution):
    prior = json.loads((ROOT/study.OUTPUT).read_bytes())
    if prior['sources'] != study.sources():
        raise ValueError('Changed shoulder comparison')
    rows, standing, meta, coverage = sample(original,raised)
    payload = json.dumps(dict(rows=rows,standing=standing,widths=WIDTHS,rear=REAR,resolution=resolution), allow_nan=False)
    raw = json.loads(subprocess.check_output(['node', JS], input=payload, cwd=ROOT, text=True))
    table = raw['table']
    return dict(sources=sources(), resolution=resolution, widths=WIDTHS, coverage=coverage, preview=raw['preview'],
                cases={kg:analyze(table,kg,m) for kg,m in meta.items()},
                rear={kg:analyze(table,kg,m,True) for kg,m in meta.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--raised', type=Path, required=True)
    parser.add_argument('--resolution', type=int, choices=(16,32,64), default=32)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report(args.original,args.raised,args.resolution)
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
