"""Synthesize a small set of whole-body directions from two verified CMU clips."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import body_lateral as source

LABELS = 'LBWT RBWT RFWT LSHO RSHO LELB RELB LWRA RWRA LKNE RKNE LANK RANK CLAV C7 LTOE RTOE LHEE RHEE'.split()
PARTS = ('upperArm','lowerArm','upperLeg','lowerLeg')
GROUPS = [
    [('arms-low','Arms low'), ('left-step','Left knee raised'), ('right-step','Right knee raised'),
     ('forward-lean','Lean forward'), ('left-tuck','Left knee tucked'), ('left-forward','Left arm forward')],
    [('left-bent','Left elbow bent'), ('left-reach','Left reach')],
    [('right-reach','Right reach'), ('right-bent','Right elbow bent')],
    [('both-up','Both wrists up'), ('elbows-high','Elbows high'), ('hands-in','Hands drawn in'),
     ('both-forward','Both arms forward')],
    [('left-turn','Turn left')], [('right-turn','Turn right')]]
unit, dot = source.unit, source.dot


def project(raw):
    valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in LABELS])
    d = {k:raw[k][valid] for k in LABELS}
    x = unit(d['RBWT']-d['LBWT'])
    v = d['RFWT']-d['RBWT']
    y = unit(np.cross(x, v))
    z = np.cross(y, x)
    # Use only the forward component for the pelvic midline. The front marker
    # is on the right, so the uncorrected midpoint would bias both legs.
    origin = (d['LBWT']+d['RBWT']+v)/2
    dx = .5*dot(v,x)
    def local(point):
        a = point-origin
        return np.stack((dot(a,x)+dx, dot(a,y), dot(a,z)),axis=1)
    p = {k:local(w) for k,w in d.items()}
    def check(a,b,i):
        delta = p[a][:,i]-p[b][:,i]
        return dict(positive=int(np.sum(delta>0)), median_mm=round(float(np.median(delta)),3))
    checks = dict(shouldersX=check('RSHO','LSHO',0), shouldersY=check('LSHO','LBWT',1),
                  waistZ=check('RFWT','RBWT',2), chestZ=check('CLAV','C7',2),
                  leftFootZ=check('LTOE','LHEE',2), rightFootZ=check('RTOE','RHEE',2))
    if any(c['median_mm']<=0 for c in checks.values()):
        raise ValueError('Axis sign mismatch')
    n = len(p['LBWT'])
    return p, dict(total=len(valid), kept=n, omitted=len(valid)-n, checks=checks)


def features(p):
    up = unit((p['RSHO']+p['LSHO'])/2)
    across = p['RSHO']-p['LSHO']
    right = unit(across-up*dot(up,across)[:,None])
    waist = (p['RFWT']+p['RBWT'])/2
    vectors, raised = [up,right], []
    for side in 'LR':
        root = waist*np.array([1 if side=='R' else -1,1,1])
        shoulder, elbow, wrist, knee, ankle = (p[side+k] for k in ('SHO','ELB','WRA','KNE','ANK'))
        vectors.extend((unit(elbow-shoulder),unit(wrist-elbow),unit(knee-root),unit(ankle-knee)))
        raised.append(wrist[:,1] > shoulder[:,1])
    return np.stack(vectors,axis=1), raised[0]*1+raised[1]*2


def median(group):
    return unit(np.median(group,axis=0))


def clusters(data,k):
    """Whole-pose squared chord distance and normalized coordinate medians."""
    def distance(center):
        return np.sum((data-center)**2,axis=(1,2))
    centers = [median(data)]
    nearest = distance(centers[0])
    for _ in range(k-1):
        index = np.argsort(nearest,kind='stable')[int(.95*len(data))]
        centers.append(data[index])
        nearest = np.minimum(nearest,distance(centers[-1]))
    last = None
    for _ in range(100):
        assigned = np.argmin(np.stack([distance(m) for m in centers],axis=1),axis=1)
        if np.array_equal(assigned,last):
            return assigned
        if len(np.unique(assigned)) != k:
            raise ValueError('Empty group')
        last = assigned
        centers = [median(data[assigned==i]) for i in range(k)]
    raise ValueError('Unstable groups')


def summarize(group, clips, ident, label):
    if len(group)<30:
        raise ValueError('Too few complete samples')
    center = median(group)
    up, right = center[:2]
    across = right-up*np.dot(up,right)
    center[1] = unit(across[None,:])[0]
    errors = np.degrees(np.arccos(np.clip(np.sum(group*center,axis=2),-1,1)))
    v = np.round(center,8).tolist()
    return dict(id=ident,label=label,n=len(group),byClip={k:int(np.sum(clips==k)) for k in source.PLAN['files']},
                rmsDegrees=round(float(np.sqrt(np.mean(errors**2))),2),
                torsoUp=v[0],torsoRight=v[1],left=dict(zip(PARTS,v[2:6],strict=True)),
                right=dict(zip(PARTS,v[6:10],strict=True)))


def report():
    counts, arrays, bins, clips = {}, [], [], []
    for name in source.PLAN['files']:
        p, counts[name] = project(source.load(name, LABELS))
        a,b = features(p)
        arrays.append(a)
        bins.append(b)
        clips.extend([name]*len(a))
    data, category, clips = np.concatenate(arrays),np.concatenate(bins),np.array(clips)
    # Reserve both tails of the shoulder direction among low-wrist poses.
    turn = np.degrees(np.arctan2(data[:,1,2],data[:,1,0]))
    lo,hi = np.percentile(turn[category==0],[5,95])
    category[(category==0)&(turn>=hi)] = 4
    category[(category==0)&(turn<=lo)] = 5
    poses = []
    by_recording = {key:[] for key in source.PLAN['files']}
    for cat, names in enumerate(GROUPS):
        subset = data[category==cat]
        ids = clips[category==cat]
        labels = clusters(subset,len(names))
        for i,(ident,label) in enumerate(names):
            poses.append(summarize(subset[labels==i],ids[labels==i],ident,label))
            for key, samples in by_recording.items():
                mask = (labels==i)&(ids==key)
                if np.sum(mask)>=30:
                    samples.append(summarize(subset[mask],ids[mask],ident,label))
    return dict(source=source.PLAN['source'],hashes=source.PLAN['files'],
                scope='Synthetic group medians from one performer. No timing, forces or harness measurements.',
                axes='Pelvis frame. +X anatomical right, +Y up, +Z forward. Proximal to distal unit vectors.',
                counts=counts,turnCutoffsDegrees=[round(float(lo),3),round(float(hi),3)],
                poses=poses,byRecording=by_recording)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(data,file=stream)
