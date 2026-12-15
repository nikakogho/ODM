"""Coarse height comparison of the two pre-existing front controls."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

from scripts import nine_follow as follow

ROOT, read, require, prior = follow.ROOT, follow.read, follow.require, follow.prior
OUTPUT = 'project/nine-elevation.json'
LEVELS = ('pelvis','original','mid','chest','shoulder')
TRANSFORM = r"""
const m=require('./desk/rig-model'),follow=require('./scripts/nine_follow');
function elevated(p,variant,litres,q,frame,level){
  const [v]=follow.boxes(p,variant,litres,q,frame);
  const g=m.shape(p,q);
  const y={pelvis:0,original:62,mid:g.h+g.H/2,chest:g.h+g.H,shoulder:g.h+g.U}[level];
  if(!Number.isFinite(y))throw Error('Unknown level');
  v.center=m.add(v.center,m.mul(v.axes[1],y-62));
  return v;
}
"""
WORKER = (follow.WORKER.split('function run(p){')[0]
          .replace('tasks,turns,layout,sideMm','tasks,turns,layout,tests')
          + TRANSFORM[TRANSFORM.index('function elevated'):] + r"""
function run(p){
  const base=m.standing(),kits=boxes.place(layout,boxes.setting(p)+10);
  const rows=tests.map(({variant,litres,frame,level})=>{
    const standingBox=elevated(p,variant,litres,base,frame,level);
    strict.deepEqual(standingBox,elevated(p,variant,litres,base,'pelvis',level));
    return {shape:p.id,variant,litres,frame,level,standingBox,28:[],56:[]};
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
        {
          const cube=elevated(p,row.variant,row.litres,q,row.frame,row.level);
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
""")


def sources():
    pin = follow.sources()
    require(read(follow.OUTPUT)['sources']==pin,'Changed control')
    for k in (follow.OUTPUT,'scripts/nine_elevation.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def run(tests, control):
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    cases = prior.pair.cases
    left,right = cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = dict(tests=tests,tasks=[profiles[k] for k in prior.SHAPES],turns=[step,*[r['pose'] for r in left+right]],
                layout=cases.prior.rows.geometry('LBD',10))
    rows = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                              cwd=ROOT,timeout=180,text=True))
    expected = [(s, t['variant'], t['frame'], t['level'], t['litres']) for s,t in product(prior.SHAPES,tests)]
    require([tuple(r[k] for k in ('shape','variant','frame','level','litres')) for r in rows]==expected,
            'Missing cases')
    for r in rows:
        views = {k:list(map(set,r.pop(k))) for k in ('28','56')}
        pairs = list(zip(views['28'],views['56'],strict=True))
        views.update(either=[a|b for a,b in pairs],both=[a&b for a,b in pairs])
        r['byMesh'] = {k:prior.summarize(v) for k,v in views.items()}
        r['hitPoseIndices'] = {k:[i for i,labs in enumerate(v) if labs] for k,v in views.items()}
        if r['level']=='original':
            ref, = [s for s in control['rows'] if all(r[k]==s[k] for k in ('variant','shape','frame','litres'))]
            require(all(ref[k]==r[k] for k in ('byMesh','hitPoseIndices')),'Changed original')
    return rows


def survivors(tests, rows):
    return [t for t in tests if not any(r['byMesh']['either']['poses'] for r in rows
                                      if all(r[k]==v for k,v in t.items()))]


def report():
    pin = sources()
    control = read(follow.OUTPUT)
    tests = [dict(variant=v,frame=f,level=h,litres=control['reserveL'])
             for v,f,h in product(follow.VARIANTS,['pelvis','torso'],LEVELS)]
    rows = run(tests,control)
    clear = survivors(tests,rows)
    bigger = [dict(t,litres=15) for t in clear]
    extra = run(bigger,control) if bigger else []
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,reserveL=control['reserveL'],poses=51,rows=rows+extra,clearNominal=clear,
                clearLarger=survivors(bigger,extra) if bigger else None,
                scope='Translation along the local vertical axis only. Same pose indices as the frame control. '
                      'Only nominal controls with zero crossings on every drawing receive a 15 L comparison.',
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
