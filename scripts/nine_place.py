"""One registered set of equal-volume virtual controls at the pelvis."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

from scripts import nine_reserve as prior

ROOT, read, require = prior.ROOT, prior.read, prior.require
OUTPUT = 'project/nine-place.json'
VARIANTS = ('sides','front-compact','front-wide','rear-compact','rear-wide')
# Reuse the exact mesh construction, SAT test and original cube control.
WORKER = prior.WORKER.split('function run(p){')[0]+r"""
const place=require('./scripts/nine_place');
function run(p){
  const base=m.standing(),planeMm=boxes.setting(p)+10,kits=boxes.place(layout,planeMm);
  const mm=p.stature/640;
  const rows=place.variants.map(variant=>{
    const b=place.boxes(p,variant);
    if(b.length===2&&overlap(...b))throw Error('Overlap');
    const centresMm=b.map(v=>m.mul(v.center,mm));
    return {shape:p.id,variant,planeMm,centresMm,boxes:b,28:[],56:[]};
  });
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
        for(const [i,cube] of row.boxes.entries()){
          const prefix=row.boxes.length===1?'C / ':i?'R / ':'L / ';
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
    pin = prior.sources()
    require(read(prior.OUTPUT)['sources']==pin,'Changed control')
    for k in (prior.OUTPUT,'scripts/nine_place.js','scripts/nine_place.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    control = read(prior.OUTPUT)
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    cases = prior.pair.cases
    left,right = cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = dict(tasks=[profiles[k] for k in prior.SHAPES],turns=[step,*[r['pose'] for r in left+right]],
                layout=cases.prior.rows.geometry('LBD',10),sideMm=control['sideMm'])
    rows = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                              cwd=ROOT,timeout=180,text=True))
    require([(r['shape'],r['variant']) for r in rows]==list(product(prior.SHAPES,VARIANTS)),'Changed cases')
    for r in rows:
        mm = profiles[r['shape']]['stature']/640
        volume = sum(8*x*y*z*mm**3 for x,y,z in (b['half'] for b in r['boxes']))
        require(abs(volume*1e-6-control['reserveL'])<1e-9,'Volume changed')
        views = {k:list(map(set,r.pop(k))) for k in ('28','56')}
        pairs = list(zip(views['28'],views['56'],strict=True))
        views.update(either=[a|b for a,b in pairs],both=[a&b for a,b in pairs])
        r['byMesh'] = {k:prior.summarize(v) for k,v in views.items()}
        r['hitPoseIndices'] = {k:[i for i,labels in enumerate(v) if labels] for k,v in views.items()}
        if r['variant']=='sides':
            ref, = [s for s in control['rows'] if s['shape']==r['shape']]
            require(ref['byMesh']==r['byMesh'] and ref['planeMm']==r['planeMm'],'Control mismatch')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,reserveL=control['reserveL'],poses=51,rows=rows,
                clearAcrossDrawings=[v for v in VARIANTS if all(r['byMesh']['either']['poses']==0
                                     for r in rows if r['variant']==v)],
                scope='Added inert boxes against posed body, primary harness surfaces and nine gear boxes. '
                      'Pelvis coordinates in drawing units, centre copies in mm. Standing index 0, '
                      'right step 1, previous turn 2 to 26, opposite turn 27 to 50.',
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
