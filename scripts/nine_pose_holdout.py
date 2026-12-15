"""Compare new motion groups from the same two recordings with the turn-only sample."""
from collections import Counter
from hashlib import sha256
import json
import subprocess

from scripts import nine_hand_review as hand

ROOT,read,require = hand.ROOT,hand.read,hand.require
OUTPUT = 'project/nine-pose-holdout.json'


def sources():
    pin = hand.sources()
    require(read(hand.OUTPUT)['sources']==pin,'Changed hand evidence')
    for k in (hand.OUTPUT,'scripts/nine_pose_holdout.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def scheduled():
    import numpy as np
    from scripts import rig_replay as replay
    counts,rows = replay.sample()
    queue = []
    for clip in counts:
        raw = replay.rig.source.load(clip,replay.rig.LABELS)
        valid = np.logical_and.reduce([np.isfinite(v).all(axis=1) for v in raw.values()])
        queue.extend((clip,int(i)) for i in np.flatnonzero(valid) if i%replay.STRIDE==0)
    turns = {'left-turn','right-turn'}
    windows = {(r['clip'],r['frame']+d) for row in read(hand.OUTPUT)['rows']
               for r in row['events'] for d in r['sampledOffsets']}
    tagged = []
    for (clip,index),(name,group,pose) in zip(queue,rows,strict=True):
        require(clip==name,'Changed clip order')
        category = 'turn' if group in turns else ('window' if (clip,index) in windows else 'additional')
        tagged.append((category,dict(clip=clip,group=group,pose=pose,index=index)))
    return tagged,windows


def additional():
    return [r for category,r in scheduled()[0] if category=='additional']
