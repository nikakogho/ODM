"""Cross-check the pooled postures against the original sample clock in two clips."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import rig_poses as rig

ROOT = rig.source.ROOT
POSES = ROOT/'project/rig-poses.json'
JS = Path(__file__).with_suffix('.js')
STRIDE = 12
OPTIONS = dict(iterations=48,ratio=1.2,resolution=28)
METRICS = ('elongation','shortening')
FLAGS = ('body','self','other','degenerate','drifted')
LAYOUTS = ('whole','guided','floating','arc','wrap')


def sources():
    paths = [Path(__file__),JS,POSES,Path(rig.__file__),Path(rig.source.__file__)]
    paths += [ROOT/name for name in ('project/rig-profiles.json','desk/rig-model.js',
              'desk/rig-panels.js','scripts/rig_audit.js','work/body-lateral-v1/protocol.json')]
    return {path.relative_to(ROOT).as_posix():sha256(path.read_bytes()).hexdigest() for path in paths}


def scheduled(raw):
    valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
    selected = np.arange(len(valid))%STRIDE==0
    return selected[valid], dict(planned=int(selected.sum()), omitted=int((selected&~valid).sum()),
                                 kept=int((selected&valid).sum()))


def pose(vectors):
    v = np.round(vectors,8).tolist()
    return dict(torsoUp=v[0],torsoRight=v[1],left=dict(zip(rig.PARTS,v[2:6],strict=True)),
                right=dict(zip(rig.PARTS,v[6:],strict=True)))


def sample():
    library = json.loads(POSES.read_bytes())
    if library['hashes'] != rig.source.PLAN['files']:
        raise ValueError('Source recordings changed')
    features, bins, clips, schedule, counts = [], [], [], [], {}
    for name in library['hashes']:
        raw = rig.source.load(name,rig.LABELS)
        mask, counts[name] = scheduled(raw)
        points, check = rig.project(raw)
        if library['counts'][name]!=check:
            raise ValueError('Mismatch in frame selection')
        a,b = rig.features(points)
        features.append(a)
        bins.append(b)
        clips.extend([name]*len(a))
        schedule.extend(mask)
    data, category, clips = np.concatenate(features),np.concatenate(bins),np.array(clips)
    # Reproduce full-data cluster membership before selecting the scheduled frames.
    turn = np.degrees(np.arctan2(data[:,1,2],data[:,1,0]))
    lo,hi = np.percentile(turn[category==0],[5,95])
    category[(category==0)&(turn>=hi)] = 4
    category[(category==0)&(turn<=lo)] = 5
    assigned = np.full(len(data),'',dtype=object)
    controls = []
    for cat, names in enumerate(rig.GROUPS):
        index = np.flatnonzero(category==cat)
        membership = rig.clusters(data[index],len(names))
        for i,(ident,label) in enumerate(names):
            group = index[membership==i]
            assigned[group] = ident
            controls.append(rig.summarize(data[group],clips[group],ident,label))
    if controls!=library['poses'] or not assigned.all():
        raise ValueError('Pooled postures did not reproduce')
    return counts, [(str(clips[i]),assigned[i],pose(data[i])) for i in np.flatnonzero(schedule)]


def stats(values):
    return dict(zip(('median','p95','max'),np.percentile(values,[50,95,100]).round(5).tolist(),strict=True))


def summary(scores):
    return dict(n=len(scores), maxDrift=round(max(s['drift'] for s in scores),6),
                **{key:stats([s[key] for s in scores]) for key in METRICS},
                **{key:sum(s[key]>0 for s in scores) for key in FLAGS})


def regions(scores):
    result = {}
    for key in scores[0]['regions']:
        parts = [s['regions'][key] for s in scores]
        result[key] = {m:sum(p[m] for p in parts) for m in ('body','self','other','drifted')}
        result[key].update({m:round(max(p[m] for p in parts),6) for m in ('elongation','shortening','drift')})
    return result


def compare(rows,pooled):
    observed = [s for _,_,s in rows]
    matched = [pooled[ident] for _,ident,_ in rows]
    extremes = {}
    for key in METRICS:
        limit = max(s[key] for s in pooled.values())
        clip,ident,worst = max(rows,key=lambda row:row[2][key])
        diffs = [a[key]-b[key] for a,b in zip(observed,matched,strict=True)]
        extremes[key] = dict(aboveLibraryMax=sum(s[key]>limit for s in observed),
                             maxClip=clip,maxGroup=ident,maxPanel=worst[key+'Panel'],
                             maxGroupMedian=round(pooled[ident][key],5),
                             pairedDifference=stats(diffs))
    mismatches = {k:dict(sampleOnly=sum(a[k]>0 and not b[k] for a,b in zip(observed,matched,strict=True)),
                         medianOnly=sum(b[k]>0 and not a[k] for a,b in zip(observed,matched,strict=True)))
                  for k in FLAGS}
    return dict(sampled=summary(observed),matchedMedians=summary(matched),extremes=extremes,
                disagreements=mismatches)


def layout_results(samples,data,counts):
    pooled = data['pooled']
    scored = [(clip,ident,score) for (clip,ident,_),score in zip(samples,data['actual'],strict=True)]
    return dict(library=summary(list(pooled.values())),overall=compare(scored,pooled),
                byRecording={k:compare([r for r in scored if r[0]==k],pooled) for k in counts},
                sampledRegions=regions(data['actual']),libraryRegions=regions(list(pooled.values())))


def report():
    hashes = sources()
    counts, samples = sample()
    request = dict(frames=[v for _,_,v in samples],options=OPTIONS,layouts=LAYOUTS)
    result = subprocess.run(['node',str(JS)],input=json.dumps(request,allow_nan=False),text=True,
                            capture_output=True,timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr[:500])
    data = json.loads(result.stdout)
    if sources()!=hashes:
        raise ValueError('Source changed during comparison')
    whole = layout_results(samples,data['whole'],counts)
    return dict(scope=__doc__,hashes=hashes,recordings=rig.source.PLAN['files'],
                profile='middle',layout='whole',options=OPTIONS,stride=STRIDE,start=0,counts=counts,
                groupCounts={ident:sum(i==ident for _,i,_ in samples) for ident in data['whole']['pooled']},
                variants={k:layout_results(samples,data[k],counts) for k in LAYOUTS[1:]},**whole)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = json.dumps(report(),allow_nan=False,indent=2)
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(data,file=dest)
