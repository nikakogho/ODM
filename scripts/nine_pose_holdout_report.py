"""Replay the nominal chest control against other movement groups on the same clock."""
from collections import Counter
from hashlib import sha256
import json
import subprocess

from scripts import nine_pose_holdout as hold

ROOT,read,require,OUTPUT = hold.ROOT,hold.read,hold.require,hold.OUTPUT
WORKER = hold.hand.WORKER.split('function check(profile')[0]+r"""
function run(p,mesh){
 const mm=p.stature/640;
 const observed=poses.map(q=>{
   const g=m.shape(p,q),b=elevated(p,'front-compact',reserveL,q,'torso','chest');
   const parts=[];
   let forward=-Infinity;
   for(const v of m.figure(g,mesh,.5,true).body){
     if(c.crosses(b,v))parts.push(v.name);
     for(let i=2;i<v.positions.length;i+=3)forward=Math.max(forward,v.positions[i]);
   }
   return {parts,reachMm:(forward-g.spine.o[2])*mm};
 });
 return {shape:p.id,mesh,observed};
}
process.stdout.write(JSON.stringify(profiles.flatMap(p=>[28,56].map(n=>run(p,n)))));
"""


def sources():
    pin = hold.sources()
    k = 'scripts/nine_pose_holdout_report.py'
    pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    schedule,windows = hold.scheduled()
    library = read('project/rig-poses.json')
    profiles = [p for p in read('project/rig-profiles.json')['profiles'] if p['id'] in hold.hand.e.prior.SHAPES]
    rows = json.loads(subprocess.check_output(['node','-e',WORKER],
                      input=json.dumps(dict(profiles=profiles,poses=[r['pose'] for _,r in schedule])),
                      text=True,cwd=ROOT,timeout=150))
    old = windows | {(r['clip'],r['index']) for c,r in schedule if c=='turn'}
    counts = {}
    for clip,s in library['counts'].items():
        parts = Counter(c for c,r in schedule if r['clip']==clip)
        counts[clip] = dict(raw=s['total'],complete=s['kept'],missing=s['omitted'],
                            earlierUnique=sum(k==clip for k,_ in old),scheduled=sum(parts.values()),**parts)
    groups = Counter(r['group'] for c,r in schedule if c=='additional')
    for row in rows:
        shape,n = row['shape'],row['mesh']
        ref, = [r for r in read(hold.hand.OUTPUT)['rows'] if (r['shape'],r['mesh'])==(shape,n)]
        expected = {(r['clip'],r['frame']):set(r['witness']) for r in ref['events']}
        walls = [r for r in read(hold.hand.space.OUTPUT)['standing'] if (r['shape'],r['mesh'])==(shape,n)]
        turns,hits = {},[]
        by_wall = {r['kg']:Counter() for r in walls}
        for (category,r),v in zip(schedule,row.pop('observed'),strict=True):
            key = r['clip'],r['index']
            if category=='turn' and v['parts']:
                turns[key] = set(v['parts'])
            if category!='additional':
                continue
            require(key not in old,'Earlier frame')
            within = []
            for wall in walls:
                if v['reachMm']<=wall['wallFromJointMm']:
                    within.append(wall['kg'])
                    by_wall[wall['kg']].update(dict(frames=1,hits=int(bool(v['parts']))))
            if v['parts']:
                hits.append(dict(clip=r['clip'],frame=r['index'],group=r['group'],parts=v['parts'],
                                 withinWallKg=within if walls else None))
        require(expected==turns,'Changed turn controls')
        row.update(hits=len(hits),byClip=Counter(h['clip'] for h in hits),
                   byGroup=Counter(h['group'] for h in hits),withinWall=by_wall or None,events=hits)
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,counts=counts,groups=groups,rows=rows,independentRecordings=0,physicalFit=None)


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),indent=2)+'\n',encoding='utf8',newline='\n')
