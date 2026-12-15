"""Attribute the two groups' remaining virtual conflicts, preserving overlap and resolution."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

from scripts import nine_donning as d

read,require,ROOT,prior = d.read,d.require,d.ROOT,d.prior
OUTPUT = 'project/nine-fit-misses.json'
RAW = '3d955df944126faa4ea6676f704217449b3038eaa7d225fdd2011dccd87a55b8'
HIP = 'R hip / R thigh'
CLASS = {
    HIP:'hipThigh', 'Waist / L thigh':'waistThigh',
    'Waist / L forearm':'waistArm', 'Waist / R forearm':'waistArm',
    'L hip / L hand':'hipArm', 'L hip / L thumb':'hipArm', 'L hip / L forearm':'hipArm',
    'L thigh band / R thigh band':'thighBand', 'R thigh band / L thigh':'thighBand',
    'Chest / R arm':'chestArm', 'Chest / L arm':'chestArm', 'Waist / Trunk':'waistTrunk'}
PROBE = r"""
const boxes=require('./scripts/nine_boxes'),m=require('./desk/rig-model'),curve=require('./desk/belt-curve');
const {crossingFaces}=require('./scripts/rig_audit');
const {tasks,q}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const find=(list,name)=>list.find(v=>v.name===name);
const results=tasks.map(p=>{
 const g=m.shape(p,q),out={};
 const thighs=[28,56,112,224].map(n=>find(m.figure(g,n,.5,true).body,'R thigh'));
 for(const [index,n] of [28,56].entries()){
  const scene=boxes.drawing(p,q,n,curve.reference(p,n),.5);
  const panel=find(scene.panels,'R hip');
  if(panel.positions.length!==135||panel.indices.length!==192)throw Error('Wrong panel');
  const thigh=find(scene.body,'R thigh');
  if(thigh.positions.some((x,i)=>x!==thighs[index].positions[i]))throw Error('Body mismatch');
  out[n]=thighs.map(target=>{
   const faces=crossingFaces(panel,[target]);
   return faces.map(f=>{
    const ids=panel.indices.slice(3*f,3*f+3);
    return [Math.min(...ids.map(i=>Math.floor(i/5))),Math.min(...ids.map(i=>i%5))];
   });
  });
 }
 return out;
});
process.stdout.write(JSON.stringify(results));
"""


def sources():
    pin = d.sources()
    require(read(d.OUTPUT)['sources']==pin,'Changed standing model')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                     for k in (d.OUTPUT,'scripts/nine_fit_misses.py')}}


def drawings(events):
    return {i for i,j,k in events}


def summarize(events,n):
    require(all(0<=i<n and 0<=j<27 and k in CLASS for i,j,k in events), 'Unknown event')
    def counts(key):
        labels = defaultdict(set)
        scenes = defaultdict(set)
        for i,j,k in events:
            value = key(j,k)
            labels[i].add(value)
            scenes[value].add((i,j))
        return {label:dict(scenes=len(hits),drawings=len({i for i,j in hits}),
                           only=sum(s=={label} for s in labels.values()))
                for label,hits in sorted(scenes.items())}
    affected = defaultdict(set)
    for i,j,k in events:
        affected[i].add(CLASS[k])
    combinations = Counter('+'.join(sorted(v)) for v in affected.values())
    return dict(drawings=len(affected),scenes=len({(i,j) for i,j,k in events}),events=len(events),
                pairs=counts(lambda j,k:k),groups=counts(lambda j,k:CLASS[k]),
                poses=counts(lambda j,k:str(j)),combinations=dict(sorted(combinations.items())))


def flags(raw,g):
    return {(i,j,k) for i,row in enumerate(raw) for j,scene in enumerate(row[g])
            for k in scene['combined']['harness']}


def profiles(sample):
    # These are drawing-scale measurements. The rendering rescales stature to 640.
    rows = []
    for record in sample:
        p = record['profile']
        rows.append(dict(stature=p['stature'],**{k:640*p[k]/p['stature'] for k in
                        ('thigh','hipDepth','shoulderWidth','shoulderHeight')}))
    return rows


def shapes(values,group,events):
    # Fixed split for each descriptive contrast, no per-drawing output.
    out = {}
    ids = set(group)
    for field in values[0]:
        cut = median(v[field] for v in values[:64])
        high = {i for i in ids if values[i][field]>cut}
        def count(which):
            return dict(drawings=len(which),miss=len(which&drawings(events)),
                        hipThigh=len(which&drawings({e for e in events if e[2]==HIP})))
        out[field] = dict(above=count(high),rest=count(ids-high))
    return out


def locate(sample,events):
    turns = [r['pose'] for r in prior.step.dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group']=='left-turn']
    require(len(turns)==25,'Changed poses')
    data = dict(q=turns[-1], tasks=[r['profile'] for r in sample])
    raw = json.loads(subprocess.check_output(['node','-e',PROBE],cwd=ROOT,timeout=150,
                     input=json.dumps(data,allow_nan=False),text=True))
    require(len(raw)==128 and all(v['28']==v['56'] for v in raw), 'Panel-dependent crossing')
    affected = drawings(events['28']|events['56'])
    last,table = set(),[]
    for j,n in enumerate([28,56,112,224]):
        counts = Counter()
        current = set()
        for i,v in enumerate(raw):
            faces = v['56'][j]
            if faces:
                current.add(i)
                counts.update(set(f'{a},{b}' for a,b in faces))
        if n in (28,56):
            require({(i,26,HIP) for i in current}=={e for e in events[str(n)] if e[2]==HIP},
                    'Lost hip controls')
        table.append(dict(grid=n,drawings=len(current),original=sum(i<64 for i in current),
                          next=sum(i>=64 for i in current),newToEither=len(current-affected),
                          addedSincePrevious=len(current-last),lostSincePrevious=len(last-current),
                          cells=dict(sorted(counts.items()))))
        last = current
    return table


def report(cache=None):
    pin = sources()
    sample = prior.sample()
    if cache:
        saved = json.loads(cache.read_bytes())
        require(saved['sampleHash']==sha256(json.dumps(sample).encode()).hexdigest()
                and saved['pins']==read(prior.OUTPUT)['sources'],'Unmatched sample or source')
        raw = saved['raw']
    else:
        raw = d.replay(sample,[d.rows.geometry('LBD',s) for s in prior.STEPS])
    require(sha256(json.dumps(raw,sort_keys=True,separators=(',',':')).encode()).hexdigest()==RAW,
            'Different drawing flags')
    require(len(raw)==len(sample)==128 and all(len(v[g])==27 for v in raw for g in ('28','56')),
            'Incomplete samples')
    shape = profiles(sample)
    events = {g:flags(raw,g) for g in ('28','56')}
    data = {}
    for name,start,n in [('original',0,64),('next',64,64),('pooled',0,128)]:
        group = range(start,start+n)
        a,b = [{(i-start,j,k) for i,j,k in values if i in group} for values in events.values()]
        table = data[name] = {key:summarize(v,n) for key,v in
                              [('28',a),('56',b),('either',a|b),('both',a&b)]}
        table['shapes'] = shapes(shape,group,events['28']|events['56'])
        table['seenTurning'] = len(drawings({e for e in a|b if e[1]>=2}))
        if name!='pooled':
            old = read(prior.OUTPUT)[name]['combined']['standing']
            require(old['harness']==table['either']['drawings']==read(d.OUTPUT)[name]['standing']['harness']
                    and old['harnessScenes']==table['either']['scenes'], 'Changed missed drawings')
    hip = locate(sample,events)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,flagHash=RAW,**data,hipProbe=hip,
                scope='Drawing IDs are private to the calculation. Intersect named events before counting. '
                      'Pose 0 standing, 1 right step, 2 through 26 scheduled left-turn samples. '
                      'The extra thigh grids only check the last turn against the right hip panel.',
                physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cache',type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
