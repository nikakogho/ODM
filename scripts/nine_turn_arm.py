"""Trace only named arm conflicts on the fixed right-curve comparison."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_turn_joint as joint

read,require,ROOT,pair = joint.read,joint.require,joint.ROOT,joint.pair
OUTPUT = 'project/nine-turn-arm.json'
WORKER = pair.cases.curve + r"""
const m=require('./desk/rig-model'),curve=require('./desk/belt-curve'),boxes=require('./scripts/nine_boxes');
const belt=require('./scripts/nine_waist_arm'),together=require('./scripts/nine_bands_together');
const chest=require('./scripts/nine_chest_dip'),rim=require('./desk/chest-rim');
const {crossingFaces}=require('./scripts/rig_audit');
const {tasks,turns}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const find=(list,name)=>list.find(v=>v.name===name);
const position=(v,i)=>v.positions.slice(3*i,3*i+3);
function run({p,n,j,label}){
 const q=j===0?m.standing():turns[j-1];
 const g=m.shape(p,q),scene=chest.change(boxes.drawing(p,q,n,curve.reference(p,n),.5),g,10.5).scene;
 const {after:s,error}=together.variants(scene,g,belt.reference(p,n));
 if(error>1e-8||rim.check(s)>1e-8)throw Error('Unmatched joins');
 const [zone,limb]=label.split(' / '),body=find(s.body,limb);
 const hip=zone.endsWith(' hip'),upper=zone==='Chest';
 const source=find(hip?s.panels:s.zones,zone);
 const panel=zone==='R hip'?compare(source,.5).next:source;
 const cols=hip?5:panel.positions.length/12;
 const pins=hip?[0,1,2,3,4,40,41,42,43,44]:upper?Object.values(s.chestMatches).flat():s.matches.flat();
 if(pins.length!==(hip?10:upper?20:30))throw Error('Missing pinned vertex');
 const locked=new Set(pins.map(k=>k%cols));
 const grid=upper?rim.columns(s.panels,n):null;
 const faces=crossingFaces(panel,[body]);
 if(!faces.length)throw Error('Lost event: '+label);
 return faces.map(f=>{
   const ids=panel.indices.slice(3*f,3*f+3);
   const angles=upper?ids.map(i=>Math.acos(Math.abs(Math.sin(grid[i%cols].angle)))*180/Math.PI):[];
   return {pinned:ids.some(i=>pins.includes(i)),near:!hip&&ids.some(i=>locked.has(i%cols)),
           strip:Math.floor(Math.min(...ids)/cols),sideDeg:upper?Math.max(...angles):null};
 });
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pins = joint.sources()
    require(pins==read(joint.OUTPUT)['sources'],'Changed standing masks')
    return {**pins,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
                      (joint.OUTPUT,'scripts/nine_turn_arm.py')}}


def arm(event):
    return event[2].split(' / ')[1] in {s+' '+limb for s in ('L','R')
                                        for limb in ('arm','forearm','hand','thumb')}


def area(event):
    part = event[2].split(' / ')[0]
    if part in ('Chest','Waist'):
        return part
    require(part in ('L hip','R hip'),'Unknown arm conflict')
    return 'Hip'


def side(event):
    return event[2].split(' / ')[1][0]


def recovered(gear,harness,standing,removed):
    require(removed<=harness,'Unknown conflicts')
    return pair.ids(harness) & standing - gear - pair.ids(harness-removed)


def trace(samples,raw):
    left,right = pair.cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    turns = [step,*[r['pose'] for r in left+right]]
    keys,tasks = [],[]
    for i,row in enumerate(raw):
        for g in ('28','56'):
            for j,v in enumerate(row[g]):
                for label in v[1]['labels']:
                    event = (i,j,label)
                    if arm(event):
                        keys.append((event,g))
                        tasks.append(dict(p=samples[i]['profile'],n=int(g),j=j,label=label))
    result = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,timeout=80,
                        input=json.dumps(dict(tasks=tasks,turns=turns)),text=True))
    hits = defaultdict(dict)
    for (event,g),faces in zip(keys,result,strict=True):
        require(g not in hits[event] and faces,'Invalid crossing record')
        hits[event][g] = faces
    return hits


def summary(group,events,standing,hits):
    gear,harness = events[group,'right']
    excluded = pair.ids(gear)
    before = len(standing-excluded-pair.ids(harness))
    controls = [r for r in read(joint.OUTPUT)['rows'] if r['group']==group and r['variant']=='right']
    require(len(controls)==2 and sum(r['cases']['both']['allClear'] for r in controls)==before,
            'Lost joint standing comparison')
    arms = {e for e in harness if arm(e)}
    def faces(e):
        return [f for values in hits[e].values() for f in values]
    def clear(e):
        return not any(f['pinned'] or f['near'] for f in faces(e))
    def score(removed):
        gained = recovered(excluded,harness,standing,removed)
        return dict(events=len(removed),drawings=len(pair.ids(removed)),gain=len(gained),
                    after=before+len(gained),originalGain=sum(i<64 for i in gained),
                    nextGain=sum(i>=64 for i in gained))
    options = {}
    for zone in ('Chest','Waist','Hip','All'):
        local = {e for e in arms if zone=='All' or area(e)==zone}
        free = {e for e in local if clear(e)}
        info = options[zone] = dict(any=score(local),free=score(free),
             pinnedEvents=sum(any(f['pinned'] for f in faces(e)) for e in local),
             bothMeshes=sum(len(hits[e])==2 for e in local),
             meshEvents={g:sum(g in hits[e] for e in local) for g in ('28','56')},
             strips={str(j):sum(any(f['strip']==j for f in faces(e)) for e in local)
                     for j in sorted({f['strip'] for e in local for f in faces(e)})},
             left=score({e for e in free if side(e)=='L'}),right=score({e for e in free if side(e)=='R'}))
        if zone=='Chest':
            info['maxSideDeg'] = max((f['sideDeg'] for e in free for f in faces(e)),default=None)
            info['outer30'] = score({e for e in free if max(f['sideDeg'] for f in faces(e))<=30+1e-8})
    return dict(armDrawings=len(pair.ids(arms)),armEvents=len(arms),before=before,
                leftDrawings=len(pair.ids({e for e in arms if side(e)=='L'})),
                rightDrawings=len(pair.ids({e for e in arms if side(e)=='R'})),options=options)


def report(folder):
    pin = sources()
    raw,digest = pair.load(folder)
    require(digest==read(pair.OUTPUT)['rawHash'],'Changed turn run')
    samples = pair.cases.prior.sample()
    for x,v in zip(samples,raw,strict=True):
        x['planeMm'] = v['plane']
    events = pair.events(raw)
    hits = trace(samples,raw)
    require(set(hits)=={e for e in events['all','right'][1] if arm(e)},'Unmatched arm events')
    table = joint.earlier.intervals(samples)['both','base']
    standing = {i for i,x in enumerate(table) if x==60}
    results = {group:summary(group,events,standing,hits) for group in ('old','right','all')}
    require(pin==sources(),'Inputs changed during trace')
    return dict(sources=pin,**results,drawings=128,gearKg=read('project/nine-donning.json')['gearKg'],
                scope='Keep every unrelated event and all standing failures. Free faces exclude pinned '
                      'panel ends, band joins and entire matched columns. Counts are removal ceilings.',
                physicalFit=None,loadedMotion=None,changedGeometry=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
