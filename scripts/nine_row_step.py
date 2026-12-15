"""Can stepping only the upper box rows inward resolve the light endpoint?"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_rows as rows, nine_chest_dip as dip

require, read, ROOT = rows.require, rows.read, rows.ROOT
OUTPUT = 'project/nine-row-step.json'
ORDERS = ('LDB','LBD')
STEPS = (0,5,10,15,20,25,30)
WORKER = r"""
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes'), dip=require('./scripts/nine_chest_dip');
const m=require('./desk/rig-model'),curve=require('./desk/belt-curve'), {poses}=require('./project/rig-poses');
const {tasks,turns,layouts}=JSON.parse(fs.readFileSync(0,'utf8'));
const frames=[m.standing(),poses.find(p=>p.id==='right-step'),...turns];
const base=boxes.layout('flat');
for(const [i,layout] of layouts.entries()){
  if(layout.length!==9||boxes.collisionPairs(layout).length)throw Error('Changed box count or overlap');
  for(const [j,b] of layout.entries()){
    if(b.index!==j||b.key!==base[j].key||b.mm.some((n,k)=>n!==base[j].mm[k])
       ||(!i&&b.centre.some((v,k)=>Math.abs(v-base[j].centre[k])>1e-8)))throw Error('Lost control');
  }
}
function run(p){
  const plane=boxes.setting(p)+10, kits=layouts.map(items=>boxes.place(items,plane)), out={plane};
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    out[n]=frames.map(q=>{
      const old=boxes.drawing(p,q,n,w,.5);
      const scene=dip.change(old,m.shape(p,q),10.5).scene;
      const control=dip.measure(p,q,scene,kits[0]);
      const hits=kits.map(items=>{
        const r=boxes.check(p,q,scene,items);
        return ['body','harness'].flatMap(k=>r[k].map(([i,name])=>i+' / '+k+' / '+name));
      });
      if(hits[0].length!==control.equipment.length)throw Error('Changed gear');
      return {harness:control.harness,hits};
    });
  }
  return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pins = {}
    for study in (rows,dip):
        pin = study.sources()
        require(pin == read(study.OUTPUT)['sources'], 'Comparison changed')
        pins.update(pin)
        pins[study.OUTPUT] = sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest()
    pins['scripts/nine_row_step.py'] = sha256(Path(__file__).read_bytes()).hexdigest()
    return pins


def evaluate(sample, layouts):
    turns = [r['pose'] for r in dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25, 'Changed recording')
    def run(group):
        args = dict(tasks=[r['profile'] for r in group], turns=turns, layouts=layouts)
        data = json.loads(subprocess.check_output(['node','-e',WORKER], cwd=ROOT,
                          input=json.dumps(args,allow_nan=False), text=True, timeout=600))
        require(len(group)==len(data), 'Incomplete batch')
        return data
    with ThreadPoolExecutor(max_workers=6) as pool:
        return [s for batch in pool.map(run,[sample[i:i+8] for i in range(0,len(sample),8)]) for s in batch]


def summary(items, sample, models, gear, harness):
    result = {}
    for pack, frames in models.items():
        changed = rows.moved(frames,rows.shift(items,pack))
        result[pack] = {}
        for mass in rows.stance.MASSES:
            values = rows.margins(sample,changed,mass,10)
            passing = {i for i,v in enumerate(values) if min(v)>0}
            report = dict(rows.stats(values), gearAndStance=len(passing-gear),
                          allClear=len(passing-gear-harness))
            result[pack][mass] = (report, passing-gear)
    return result


def report():
    pin = sources()
    sample = rows.paired()
    models, _ = rows.stance.templates()
    layouts = {(o,s):rows.geometry(o,s) for o in ORDERS for s in STEPS}
    raw = evaluate(sample,list(layouts.values()))
    require(len(raw)==len(sample)==64 and all(x['plane']==r['planeMm'] and
            all(len(x[g])==27 for g in dip.GRIDS) for r,x in zip(sample,raw,strict=True)),
            'Unpaired geometry')
    scenes = {(i,j):[r[g][j] for g in dip.GRIDS] for i,r in enumerate(raw) for j in range(27)}
    harness = {key:set.union(*(set(v['harness']) for v in pair)) for key,pair in scenes.items()}
    drawings = {i for (i,j),p in harness.items() if p}
    ctrl = read(dip.OUTPUT)['all']['harness']['either']
    require(len(drawings)==ctrl['drawings']['after'] and
            sum(bool(v) for v in harness.values())==ctrl['after'] and
            Counter(k for pairs in harness.values() for k in pairs)==
            {k:v['after'] for k,v in ctrl['byName'].items() if v['after']}, 'Changed harness')
    base = read(rows.OUTPUT)
    results, reach = [], {}
    for idx, ((order,step),items) in enumerate(layouts.items()):
        hits = {k:set.union(*(set(v['hits'][idx]) for v in pair)) for k,pair in scenes.items()}
        both = sum(all(v['hits'][idx] for v in pair) for pair in scenes.values())
        gear = {i for (i,j),p in hits.items() if p}
        require(all(int(p.split(' ')[0])>=4 for pairs in hits.values() for p in pairs),
                'Lower row crossing')
        if not idx:
            require(not gear, 'Changed layout control')
        cases = summary(items,sample,models,gear,drawings)
        for pack, group in cases.items():
            for mass,(counts,passed) in list(group.items()):
                if step==0:
                    old = base['orders'][order][pack][mass]['10']
                    require(all(abs(v-counts[k])<1e-8 for k,v in old.items()), 'Changed heel control')
                reach.setdefault(pack,{}).setdefault(mass,set()).update(passed)
                group[mass] = counts
        results.append(dict(order=order, stepMm=step, drawings=len(gear), both=both,
                            scenes=sum(bool(p) for p in hits.values()),
                            standing=sum(bool(p) for (i,j),p in hits.items() if j==0),
                            pairs=dict(sorted(Counter(k for p in hits.values() for k in p).items())),
                            cases=cases))
    best = {k:{mass:dict(gearAndStance=len(v),allClear=len(v-drawings))
               for mass,v in group.items()} for k,group in reach.items()}
    require(pin==sources(), 'Changed inputs')
    return dict(sources=pin, drawings=len(sample), scenes=len(scenes), gearKg=base['gearKg'],
                harnessDrawings=len(drawings), results=results, hindsight=best,
                scope='Lower bands, deeper chest sides, 10 mm extra rear spacing. Translate the two '
                      'upper rows toward the body together. A setting stays fixed through movement. '
                      'Hindsight combines passing drawings over all tested choices, not a fitting rule.',
                frameClearance=None, addedMass=None, addedCost=None, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    data = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
