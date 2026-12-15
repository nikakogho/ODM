"""How much does the lower-body pose selection represent the retained recordings?"""
from hashlib import sha256
import json
import subprocess

from scripts import nine_box_trim as trim

ROOT,read,require = trim.ROOT,trim.read,trim.require
OUTPUT = 'project/nine-leg-coverage.json'
WORKER = r"""
const m=require('./desk/rig-model');
const {profiles,poses}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const rows=profiles.map(p=>{
 const hips=new Set(),feet=new Set(),axes=[];
 for(const q of [m.standing(),...poses]){
   const {sides}=m.shape(p,q);
   hips.add(JSON.stringify(sides.map(v=>v.thigh.o)));
   feet.add(JSON.stringify(sides.map(v=>[v.foot.x,v.foot.y,v.foot.z])));
   axes.push(sides.flatMap(s=>[m.sub(s.shin.o,s.thigh.o),m.sub(s.foot.o,s.shin.o)]));
 }
 return {shape:p.id,stature:p.stature,hipPairs:hips.size,footFrames:feet.size,axes};
});
process.stdout.write(JSON.stringify(rows));
"""


def sources():
    pin = trim.sources()
    require(read(trim.OUTPUT)['sources']==pin,'Changed clock evidence')
    for k in (trim.OUTPUT,'scripts/nine_leg_coverage.py','scripts/continuous_climb.py','desk/rig-model.js'):
        require(pin.setdefault(k,sha256((ROOT/k).read_bytes()).hexdigest())==sha256((ROOT/k).read_bytes()).hexdigest(),
                'Changed source '+k)
    return pin


def nearest(axes,ids,keys,links):
    """For each recorded pose minimize worst link angular error over a common frame."""
    import numpy as np
    # Cosine decreases monotonically with angular separation. Vectors here are unit length.
    distance = np.full(len(keys),np.inf)
    chosen = np.empty(len(keys),dtype=int)
    for start in range(0,len(ids),128):
        ix = ids[start:start+128]
        similarity = np.ones((len(keys),len(ix)))
        for i in links:
            np.minimum(similarity,axes[2:,i]@axes[ix,i].T,out=similarity)
        best = np.argmax(similarity,axis=1)
        angles = np.degrees(np.arccos(np.clip(similarity[np.arange(len(keys)),best],-1,1)))
        improved = angles<distance
        chosen[improved] = np.array(ix)[best[improved]]
        distance[improved] = angles[improved]
    worst = int(np.argmax(distance))
    index = chosen[worst]
    return dict(maxDeg=round(float(distance[worst]),6),p95Deg=round(float(np.percentile(distance,95)),6),
                clip=keys[worst][0],frame=keys[worst][1],
                nearest=keys[index-2] if index>=2 else ['synthetic',int(index)])


def report():
    import numpy as np
    from scripts import nine_pose_holdout as hold
    from scripts import rig_poses as rig
    pin = sources()
    scheduled,windows = hold.scheduled()
    turns = {(r['clip'],r['index']) for c,r in scheduled if c=='turn'}
    records = trim.prior.records(True)
    keys = [(r['clip'],r['frame']) for r in records]
    lookup = {k:i+2 for i,k in enumerate(keys)}
    step, = [p for p in read('project/rig-poses.json')['poses'] if p['id']=='right-step']
    data = read(trim.prior.OUTPUT)['window']['rows']
    missed = {(read(trim.prior.OUTPUT)['found']['clip'],i) for r in data for i,_ in r['bodyHits']}
    hit = read(trim.OUTPUT)['found']
    missed.add((hit['clip'],hit['frame']))
    clock = {(r['clip'],r['index']) for _,r in scheduled}
    groups = [turns,turns|windows,clock|windows,clock|windows|missed]
    require(len(lookup)==len(keys)==7910 and [len(g) for g in groups]==[49,120,728,732],'Changed samples')
    profiles = [r for r in read('project/rig-profiles.json')['profiles'] if r['id'] in trim.SHAPES]
    poses = [step]+[r['pose'] for r in records]
    models = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,
                         input=json.dumps(dict(profiles=profiles,poses=poses)),text=True,timeout=45))
    axes = None
    for m in models:
        v = np.asarray(m.pop('axes'))
        require(np.allclose(np.linalg.norm(v,axis=2),[148,140,148,140],atol=1e-8,rtol=0),'Link lengths')
        if axes is None:
            axes = v
        require(np.allclose(v,axes,atol=1e-8,rtol=0),'Different drawing proportions')
    axes = axes/np.linalg.norm(axes,axis=2)[:,:,None]
    rows = []
    for group in groups:
        ids = [0,1]+sorted(lookup[k] for k in group)
        rows.append(dict(poses=len(ids),recorded=len(group),
            distinctThighPairs=len(np.unique(axes[ids][:,[0,2]].round(7),axis=0)),
            thigh=nearest(axes,ids,keys,[0,2]),leg=nearest(axes,ids,keys,[0,1,2,3])))
    peak = rows[-1]['thigh']
    raw = rig.source.load(peak['clip'],rig.LABELS)
    span = np.linalg.norm(raw['LBWT']-raw['RBWT'],axis=1)
    eligible = [i for clip,i in keys if clip==peak['clip']]
    frame = peak['frame']
    require({frame-1,frame,frame+1}<=set(eligible),'Adjacent frames incomplete')
    marker = dict(clip=peak['clip'],frame=frame,medianMm=round(float(np.median(span[eligible])),3),
                  adjacentAndPeakMm=span[frame-1:frame+2].round(3).tolist())
    require(pin==sources(),'Changed source files')
    return dict(sources=pin,models=models,rows=rows,completeFrames=len(keys),extra=sorted(missed),
                backWaistMarkers=marker,synchronizedMotion=None,physicalFit=None)


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),indent=2)+'\n',encoding='utf8',newline='\n')
