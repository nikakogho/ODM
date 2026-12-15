"""Check a standing-only equipment choice on two disjoint sets of 64 drawings."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_row_step as step, nine_bands_together as together

rows, read, require, ROOT = step.rows, step.read, step.require, step.ROOT
pilot = rows.inputs.pilot
OUTPUT = 'project/nine-row-choice.json'
STEPS = (10,20,25)
MODES = ('fixed10','fixed20','standing','reserve')
WORKER = r"""
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes'), dip=require('./scripts/nine_chest_dip');
const belt=require('./scripts/nine_waist_arm'), together=require('./scripts/nine_bands_together');
const m=require('./desk/rig-model'),curve=require('./desk/belt-curve'), {poses}=require('./project/rig-poses');
const {tasks,turns,layouts}=JSON.parse(fs.readFileSync(0,'utf8'));
const frames=[m.standing(),poses.find(p=>p.id==='right-step'),...turns];
for(const items of layouts)if(boxes.collisionPairs(items).length)throw Error('Box overlap');
function run(p){
  const plane=boxes.setting(p)+10, kits=layouts.map(items=>boxes.place(items,plane)), out={plane};
  for(const n of [28,56]){
    const w=curve.reference(p,n), ref=belt.reference(p,n);
    out[n]=frames.map(q=>{
      const g=m.shape(p,q);
      const scene=dip.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
      const change=together.variants(scene,g,ref);
      if(change.error>1e-8)throw Error('Join changed');
      function inspect(s,measure){
        const base=measure(p,q,s,kits[0]);
        return {harness:base.harness,hits:kits.map((kit,k)=>{
          if(!k)return base.equipment.length>0;
          const r=boxes.check(p,q,s,kit);
          return !!(r.body.length || r.harness.length);
        })};
      }
      return {baseline:inspect(scene,dip.measure),combined:inspect(change.after,together.measure)};
    });
  }
  return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pins = {}
    for study in (step,together):
        now=study.sources()
        require(read(study.OUTPUT)['sources']==now, 'Comparison changed')
        pins.update(now)
        pins[study.OUTPUT]=sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest()
    pins['scripts/nine_row_choice.py']=sha256(Path(__file__).read_bytes()).hexdigest()
    return pins


def ranks(n):
    order = sorted(range(n),key=lambda i:sha256(f'{pilot.SEED}{i}'.encode()).digest())
    require(order[:64]==pilot.indices(n) and len(set(order[:128]))==128,'Unexpected selection')
    return order[:128]


def sample():
    population=pilot.survey.survey()
    require(len(population)==5428,'Changed population')
    records=[population[i] for i in ranks(len(population))]
    return [dict(kg=r['mass']/10,profile={k:r[k] for k in pilot.survey.rig.MM}) for r in records]


def choose(blocked, mode):
    require(mode in MODES, 'Unknown rule')
    if mode.startswith('fixed'):
        return int(mode[5:])
    return 10 if 20 in blocked or (mode=='reserve' and 25 in blocked) else 20


def masks(raw, key):
    gear, harness = {s:set() for s in STEPS}, set()
    for i,r in enumerate(raw):
        for g in step.dip.GRIDS:
            require(len(r[g])==27, 'Missing poses')
            for j,v in enumerate(r[g]):
                scene=v[key]
                if scene['harness']:
                    harness.add((i,j))
                for s,hit in zip(STEPS,scene['hits'],strict=True):
                    if hit:
                        gear[s].add((i,j))
    return gear, harness


def evaluate(gear, harness, margins, mode):
    n=64
    choices=[choose({s for s,v in gear.items() if (i,0) in v}, mode) for i in range(n)]
    hits={(i,j) for s,v in gear.items() for i,j in v if choices[i]==s}
    blocked={i for i,j in hits}
    conflict={i for i,j in harness}
    at_start={i for i,j in hits if j==0}
    cases={}
    for (pack,mass), table in margins.items():
        values=[table[s][i] for i,s in enumerate(choices)]
        clear={i for i,v in enumerate(values) if min(v)>0}-blocked
        cases.setdefault(pack,{})[mass]=dict(rows.stats(values),gearAndStance=len(clear),
                                             allClear=len(clear-conflict))
    return dict(chosen20=choices.count(20),gear=len(blocked),gearScenes=len(hits),
                standingGear=len(at_start),laterOnly=len(blocked-at_start),harness=len(conflict),
                harnessScenes=len(harness),geometryClear=n-len(blocked|conflict),cases=cases)


def report():
    pin=sources()
    selected=sample()
    kits={s:rows.geometry('LBD',s) for s in STEPS}
    frames,_=rows.stance.templates()
    models={(pack,mass):{s:rows.moved(group,rows.shift(items,pack)) for s,items in kits.items()}
            for pack,group in frames.items() for mass in rows.stance.MASSES}
    with patch.object(step,'WORKER',WORKER):
        raw=step.evaluate(selected,list(kits.values()))
    require(len(raw)==128 and Counter(str(r['plane']) for r in raw[:64])==
            read(rows.inputs.OUTPUT)['adjustedMmCounts'],'Changed standing depths')
    for r,x in zip(raw,selected,strict=True):
        x['planeMm']=r['plane']
    old=read(step.OUTPUT)
    result={}
    for start,group in [(0,'original'),(64,'next')]:
        data=result[group]={}
        subset=selected[start:start+64]
        margins={k:{s:rows.margins(subset,v,k[1],10) for s,v in opt.items()} for k,opt in models.items()}
        for key in ('baseline','combined'):
            gear,harness=masks(raw[start:start+64],key)
            section=data[key]={mode:evaluate(gear,harness,margins,mode) for mode in MODES}
            if start==0:
                ref=read(together.OUTPUT)['all']['all'] if key=='combined' else read(step.dip.OUTPUT)['all']
                require(len(harness)==ref['harness']['either']['after'] and
                        len({i for i,j in harness})==ref['harness']['either']['drawings']['after'],
                        'Lost harness reference')
                if key=='baseline':
                    for s,hits in gear.items():
                        item,=[x for x in old['results'] if x['order']=='LBD' and x['stepMm']==s]
                        require(len(hits)==item['scenes'] and len({i for i,j in hits})==item['drawings']
                                and sum(j==0 for i,j in hits)==item['standing'],'Lost gear control')
                        if s!=25:
                            require(section['fixed'+str(s)]['cases']==item['cases'],'Lost balance')
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,seed=pilot.SEED,drawingsPerGroup=64,posesPerDrawing=27,
                scope='Two disjoint groups in seeded hash order. Same motion and virtual body assumptions. '
                      'Baseline uses deeper chest sides. Combined also changes thigh and waist contours. '
                      'LBD. Upper rows inward by 20 mm if both standing meshes clear it, else 10 mm. '
                      'Reserve also requires the 25 mm standing probe clear. No later pose affects selection.',
                **result, loadedMotion=None, frameClearance=None, addedMass=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    data = report()
    with args.output.open('x', encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
