"""Paired pose comparison holding the standing front boxes fixed."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

from scripts import nine_place as place

ROOT, read, require, prior = place.ROOT, place.read, place.require, place.prior
OUTPUT = 'project/nine-follow.json'
VARIANTS = ('front-compact','front-wide')
WORKER = place.WORKER.split('function run(p){')[0]+r"""
const follow=require('./scripts/nine_follow'),strict=require('node:assert/strict');
const {reserveL}=require('./project/nine-place.json');
function run(p){
  const base=m.standing(),kits=boxes.place(layout,boxes.setting(p)+10);
  const rows=[];
  for(const variant of ['front-compact','front-wide'])for(const litres of [reserveL,15]){
    const a=follow.boxes(p,variant,litres,base,'pelvis');
    const b=follow.boxes(p,variant,litres,base,'torso');
    strict.deepEqual(a,b);
    if(litres===reserveL)strict.deepEqual(a,place.boxes(p,variant));
    for(const frame of ['pelvis','torso'])rows.push({shape:p.id,variant,litres,frame,28:[],56:[]});
  }
  const refs=[28,56].map(n=>[n,curve.reference(p,n),belt.reference(p,n)]);
  for(const q of [base,...turns]){
    const g=m.shape(p,q),gear=divided.boxes(p,q,kits);
    if(gear.length!==9)throw Error('Changed inventory');
    for(const [n,w,ref] of refs){
      const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
      const {after:s,error}=together.variants(scene,g,ref);
      if(error>1e-8)throw Error('Unmatched joins');
      const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
      const harness=[...fixed,...s.zones.filter(bands.primary)];
      for(const row of rows){
        const hits=[];
        for(const cube of follow.boxes(p,row.variant,row.litres,q,row.frame)){
          const prefix='C / ';
          for(const [kind,targets] of [['body',s.body],['harness',harness]])
            for(const v of targets)if(carried.crosses(cube,v))hits.push(prefix+kind+' / '+v.name);
          for(const b of gear)if(overlap(cube,b))hits.push(prefix+'gear / '+b.index);
        }
        row[n].push(hits);
      }
    }
  }
  return rows;
}
process.stdout.write(JSON.stringify(tasks.flatMap(run)));
"""


def sources():
    pin = place.sources()
    require(read(place.OUTPUT)['sources']==pin,'Changed control')
    for k in (place.OUTPUT,'scripts/nine_follow.js','scripts/nine_follow.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def changes(before, after):
    result = {}
    for key,op in [('removed',set.__sub__),('shared',set.__and__),('added',lambda a,b:b-a)]:
        labels = {}
        for i,(a,b) in enumerate(zip(before,after,strict=True)):
            for label in sorted(op(a,b)):
                labels.setdefault(label,[]).append(i)
        result[key] = labels
    return result


def report():
    pin = sources()
    control = read(place.OUTPUT)
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    cases = prior.pair.cases
    left,right = cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = dict(tasks=[profiles[k] for k in prior.SHAPES],turns=[step,*[r['pose'] for r in left+right]],
                layout=cases.prior.rows.geometry('LBD',10))
    rows = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                              cwd=ROOT,timeout=180,text=True))
    keys = [(r['shape'],r['variant'],r['litres'],r['frame']) for r in rows]
    require(keys==list(product(prior.SHAPES,VARIANTS,[control['reserveL'],15],['pelvis','torso'])),'Changed cases')
    for r in rows:
        views = {k:list(map(set,r.pop(k))) for k in ('28','56')}
        pairs = list(zip(views['28'],views['56'],strict=True))
        views.update(either=[a|b for a,b in pairs],both=[a&b for a,b in pairs])
        r['byMesh'] = {k:prior.summarize(v) for k,v in views.items()}
        r['hitPoseIndices'] = {k:[i for i,labs in enumerate(v) if labs] for k,v in views.items()}
        if r['frame']=='pelvis':
            before = views
            if r['litres']==control['reserveL']:
                ref, = [s for s in control['rows'] if (s['shape'],s['variant'])==(r['shape'],r['variant'])]
                require(all(ref[k]==r[k] for k in ('byMesh','hitPoseIndices')),'Changed nominal poses')
        else:
            require(all(v[0]==before[k][0] for k,v in views.items()),'Standing mismatch')
            r['versusPelvis'] = {k:changes(before[k],views[k]) for k in ('28','56')}
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,reserveL=control['reserveL'],poses=51,rows=rows,
                scope='Front boxes only. Standing pose and gear unchanged. Torso follows the drawing spine. '
                      'Standing index 0, step 1, earlier turn 2 to 26, opposite turn 27 to 50.',
                mounting=None,loadedMotion=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
