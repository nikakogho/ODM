"""Single upper-edge chest change on the recorded poses, gated by affected controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_turn_arm as arm

pair,read,ROOT,require = arm.pair,arm.read,arm.ROOT,arm.require
SHIFT = 2.625
WORKER = pair.cases.WORKER.split('function run(p){')[0] + r"""
const rim=require('./desk/chest-rim');
function change(s,g,n,drop){
 const panel=rim.chest(s), columns=rim.columns(s.panels,n);
 if(panel.positions.length!==columns.length*12)throw Error('Changed chest layout');
 const positions=panel.positions.slice();
 let moved=0,peak=0;
 for(const [i,col] of columns.entries()){
  const deg=Math.acos(Math.abs(Math.sin(col.angle)))*180/Math.PI;
  const x=m.clamp((30-deg)/15),dy=drop*x*x*(3-2*x);
  if(!dy)continue;
  if(col.name)throw Error('Moved panel column');
  moved++;peak=Math.max(peak,dy);
  for(const r of [2,3]){
   const k=columns.length*r+i;
   const v=m.sub(position(panel,k),m.mul(g.spine.y,dy));
   for(let j=0;j<3;j++)positions[3*k+j]=v[j];
  }
 }
 const next={...panel,positions};
 const joins=rim.check({...s,zones:s.zones.map(v=>v===panel?next:v)});
 if(joins>1e-8||Math.abs(peak-drop)>1e-8)throw Error('Changed join or missing test shift');
 let minCos=1,maxEdge=0,area=0,prior=0;
 for(let j=0;j<panel.indices.length;j+=3){
  const ids=panel.indices.slice(j,j+3);
  const edges=v=>ids.map((i,k)=>m.sub(position(v,ids[(k+1)%3]),position(v,i)));
  const before=edges(panel),after=edges(next);
  for(let k=0;k<3;k++)maxEdge=Math.max(maxEdge,Math.abs(m.len(after[k])/m.len(before[k])-1));
  const a=m.cross(before[0],before[1]),b=m.cross(after[0],after[1]);
  minCos=Math.min(minCos,m.dot(a,b)/(m.len(a)*m.len(b)));
  area+=m.len(b);prior+=m.len(a);
 }
 if(!(minCos>0))throw Error('Inverted triangle');
 return {next,joins,minCos,maxEdge,areaChange:Math.abs(area/prior-1),moved};
}
function run({p,drop}){
 const kits=boxes.place(layout,boxes.setting(p)+10);
 const out={joins:0,minCos:1,maxEdge:0,maxAreaChange:0};
 for(const n of [28,56]){
  const w=curve.reference(p,n),ref=belt.reference(p,n);
  out[n]=[m.standing(),...turns].map(q=>{
   const g=m.shape(p,q),scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
   const {after:s,error}=together.variants(scene,g,ref);
   if(error>1e-8)throw Error('Unmatched joins');
   const original=rim.chest(s);
   const panels=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
   const rest=targets([...s.body,...panels,...s.zones.filter(z=>z!==original&&bands.primary(z))]);
   const {next,joins,minCos,maxEdge,areaChange}=change(s,g,n,drop);
   out.joins=Math.max(out.joins,joins);
   out.minCos=Math.min(out.minCos,minCos);
   out.maxEdge=Math.max(out.maxEdge,maxEdge);
   out.maxAreaChange=Math.max(out.maxAreaChange,areaChange);
   function measure(part){
    const status=audit([part],[]);
    if(status.degenerate.length)throw Error('Collapsed triangle');
    const labels=Object.keys(trace(part,rest)).map(v=>'Chest / '+v);
    if(status.self.length)labels.push('Chest / fold');
    const gear=boxes.check(p,q,{body:[],zones:[part],panels:[]},kits).harness;
    return {labels,gear:gear.map(([i,z])=>'Box '+i+' / harness / '+z)};
   }
   return [measure(original),measure(next)];
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pin = arm.sources()
    require(read(arm.OUTPUT)['sources']==pin,'Changed arm diagnosis')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                    for k in (arm.OUTPUT,'scripts/nine_chest_turn_cases.py')}}


def pilots(raw):
    affected = {i for i,r in enumerate(raw) for g in ('28','56') for v in r[g]
                if any(k.startswith('Chest / ') for k in v[1]['labels'])}
    require(len(affected)==3,'Changed chest control set')
    return sorted(affected|{0,64})


def verify(record,control):
    for g in ('28','56'):
        for (old,new),base in zip(record[g],control[g],strict=True):
            require(sorted(old['labels'])==sorted(k for k in base[1]['labels'] if 'Chest' in k)
                    and not old['gear'] and not base[1]['hits'],'Unmatched original')
            if set(new['labels'])-set(old['labels']) or new['gear']:
                return False
    return True


def generate(folder,prior):
    pin = sources()
    raw,digest = pair.load(prior)
    require(read(pair.OUTPUT)['rawHash']==digest,'Changed paired records')
    sample = pair.cases.prior.sample()
    left,right = pair.cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = dict(turns=[step,*[r['pose'] for r in left+right]],layout=pair.cases.prior.rows.geometry('LBD',10))
    folder.mkdir()
    def worker(indices):
        data = dict(args,tasks=[dict(p=sample[i]['profile'],drop=SHIFT) for i in indices])
        result = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(data,allow_nan=False),
                                                   cwd=ROOT,timeout=240,text=True))
        valid,removed = True,0
        for i,record in zip(indices,result,strict=True):
            with (folder/f'{i}.json').open('x',encoding='utf8') as fp:
                json.dump(record,fp,allow_nan=False,separators=(',',':'))
            valid &= verify(record,raw[i])
            removed += sum(len(set(a['labels'])-set(b['labels'])) for g in ('28','56') for a,b in record[g])
        return valid,removed
    initial = pilots(raw)
    valid,removed = worker(initial)
    print('Pilot',valid,removed,flush=True)
    if valid and removed:
        rest = [i for i in range(128) if i not in initial]
        with ThreadPoolExecutor(max_workers=3) as pool:
            for a in range(0,len(rest),24):
                outcomes = list(pool.map(worker,[rest[i:min(i+8,a+24)] for i in range(a,min(a+24,len(rest)),8)]))
                if not all(v[0] for v in outcomes):
                    break
                print(a+sum(len(rest[i:min(i+8,a+24)]) for i in range(a,min(a+24,len(rest)),8)),flush=True)
    require(pin==sources(),'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--prior',type=Path,required=True)
    args = parser.parse_args()
    generate(args.folder,args.prior)
