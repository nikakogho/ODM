"""Attribute the chest control hits to individual samples on the original frame clock."""
from hashlib import sha256
import json
import subprocess

from scripts import nine_elevation as e, nine_space_audit as space

ROOT, read, require = e.ROOT,e.read,e.require
OUTPUT = 'project/nine-hand-review.json'
WORKER = space.WORKER.split('function run(profile)')[0]+e.TRANSFORM.replace(
    "const m=require('./desk/rig-model'),follow=", "const follow=")+r"""
const {reserveL}=require('./project/nine-elevation.json');
function check(profile,n,q,detail){
 const g=m.shape(profile,q),b=elevated(profile,'front-compact',reserveL,q,'torso','chest');
 const hits={},mm=profile.stature/640;
 for(const v of m.figure(g,n,.5,true).body){
  const hit=c.crosses(b,v);
  if(!detail&&!hit)continue;
  const local=[];
  for(let i=0;i<v.positions.length;i+=3)local.push(c.local(b,v.positions.slice(i,i+3)));
  if(hit){
   const depth=pt=>Math.min(...pt.map((x,i)=>b.half[i]-Math.abs(x)));
   let inside=Math.max(...local.map(depth));
   const edge=inside<=0;
   if(detail&&edge){
    for(let j=0;j<v.indices.length;j+=3)for(let k=0;k<3;k++){
     const a=local[v.indices[j+k]],d=local[v.indices[j+(k+1)%3]];
     for(let t=1;t<32;t++)inside=Math.max(inside,depth(a.map((x,i)=>x+(d[i]-x)*t/32)));
    }
    if(inside<=0)throw Error('No interior witness');
   }
   hits[v.name]={edge,insideMm:+(mm*inside).toFixed(4)};
  }else if(c.crosses(b,cap(v,n))||range(local.flat()).every(([l,h],i)=>l<=-b.half[i]+1e-7&&h>=b.half[i]-1e-7))
   throw Error('Possible hidden hit');
 }
 return hits;
}
process.stdout.write(JSON.stringify(profiles.flatMap(p=>[28,56].map(mesh=>({
 shape:p.id,mesh,hits:poses.map((q,i)=>check(p,mesh,q||m.standing(),i<51))
})))));
"""


def sources():
    pin = {}
    for mod in (space,e):
        src = mod.sources()
        require(read(mod.OUTPUT)['sources']==src,'Stale report')
        for k,v in src.items():
            require(pin.setdefault(k,v)==v,'Pin conflict')
    for k in (space.OUTPUT,e.OUTPUT,'scripts/nine_hand_review.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def frames():
    import numpy as np
    from scripts import rig_replay as replay
    rig = replay.rig
    clip_frames = {}
    for name in read('project/rig-poses.json')['hashes']:
        raw = rig.source.load(name,rig.LABELS)
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        vector,_ = rig.features(rig.project(raw)[0])
        clip_frames[name] = dict(zip(map(int,np.flatnonzero(valid)),map(replay.pose,vector),strict=True)),len(valid)
    left,right = e.prior.pair.cases.scheduled()
    poses = [None,next(p for p in read('project/rig-poses.json')['poses'] if p['id']=='right-step')]
    clocks = {}
    for i,r in enumerate(left+right,2):
        records,size = clip_frames[r['clip']]
        frame, = [f for f,v in records.items() if f%replay.STRIDE==0 and v==r['pose']]
        clocks[i] = dict(index=i,clip=r['clip'],frame=frame,clipFrames=size,group=r['group'])
        poses.append(r['pose'])
    windows = {}
    for i in (18,27,36):
        t = clocks[i]
        records,_ = clip_frames[t['clip']]
        windows[i] = {}
        for d in range(-replay.STRIDE,replay.STRIDE+1):
            if t['frame']+d in records:
                windows[i][d] = len(poses)
                poses.append(records[t['frame']+d])
    return poses,clocks,windows


def report():
    pin = sources()
    poses,clocks,windows = frames()
    profiles = [p for p in read('project/rig-profiles.json')['profiles'] if p['id'] in e.prior.SHAPES]
    rows = json.loads(subprocess.check_output(['node','-e',WORKER],
                      input=json.dumps(dict(profiles=profiles,poses=poses)),text=True,cwd=ROOT,timeout=80))
    for row in rows:
        shape,n = row['shape'],row['mesh']
        ref, = [r for r in read(e.OUTPUT)['rows'] if r['shape']==shape and r['level']=='chest'
                and r['variant']=='front-compact' and r['frame']=='torso']
        hits = row.pop('hits')
        indices = [i for i,h in enumerate(hits[:51]) if h]
        require(indices==ref['hitPoseIndices'][str(n)],'Changed sample')
        walls = [r for r in read(space.OUTPUT)['standing'] if r['shape']==shape and r['mesh']==n]
        row['events'] = []
        for i in indices:
            offsets = windows[i]
            require(hits[i].keys()==hits[offsets[0]].keys(),'Clock mismatch')
            past = sorted(r['kg'] for r in walls if i in r['pastIndices']) if walls else None
            row['events'].append(dict(**clocks[i],pastWallKg=past,witness=hits[i],
                sampledOffsets=list(offsets),hitOffsets={part:[d for d,k in offsets.items() if part in hits[k]] for part in hits[i]}))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,poses=51,frameRateHz=120,extraCapHits=0,possibleContainment=0,continuousContact=None,physicalFit=None)


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),indent=2)+'\n',encoding='utf8')
