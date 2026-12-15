"""Check whether a volume assumption explains the position failures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_place as place, nine_packspace as capacity

read, ROOT, require = place.read, place.ROOT, place.require
OUTPUT = 'project/nine-space-scale.json'

# Reuse the paired geometry checks unchanged. Scale away from the near face
# rather than moving a larger block through the wearer's centre.
EXPAND = """
const sizes=JSON.parse(process.argv[1]);
function expanded(p,variant,u){
  const axis=variant==='sides'?0:2;
  const ratio=Math.cbrt(u.litres/require('./project/nine-reserve.json').reserveL);
  return place.boxes(p,variant).map(b=>{
    const c=b.center.slice(),h=b.half.map(t=>t*ratio);
    const reach=half=>b.axes.reduce((s,a,i)=>s+Math.abs(a[axis])*half[i],0);
    c[axis]+=Math.sign(c[axis])*(reach(h)-reach(b.half));
    const before=Math.abs(b.center[axis])-reach(b.half);
    if(before<0||Math.abs(Math.abs(c[axis])-reach(h)-before)>1e-8)throw Error('Face shifted');
    return {...b,half:h,center:c};
  });
}
"""
WORKER = (place.WORKER.replace('function run(p){',EXPAND+'function run(p){')
          .replace('place.variants.map(variant=>{','place.variants.flatMap(variant=>sizes.map(u=>{')
          .replace('const b=place.boxes(p,variant);','const b=expanded(p,variant,u);')
          .replace('return {shape:p.id,variant,','return {size:u.name,shape:p.id,variant,')
          .replace('  });\n  const refs','  }));\n  const refs'))


def sources():
    pins = {}
    for model in (place,capacity):
        current = model.sources()
        require(read(model.OUTPUT)['sources']==current,'Input changed '+model.OUTPUT)
        for name,value in current.items():
            require(pins.setdefault(name,value)==value,'Conflicting pin '+name)
    for name in (place.OUTPUT,capacity.OUTPUT,'scripts/nine_space_scale.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


def sizes():
    volumes = read(capacity.volume.OUTPUT)['rows']
    result = [dict(name=f"{v['carriedM']:g} m ideal",litres=v['maxReserveL']) for v in volumes]
    for v in read(capacity.OUTPUT)['examples']:
        full, = [r for r in v['projects'] if r['carriedM']==50]
        result.append(dict(name=v['name'],litres=full['maxL']))
    result.append(dict(name='15 L control',litres=15))
    return sorted(result,key=lambda r:r['litres'])


def report():
    pin = sources()
    control = read(place.OUTPUT)
    levels = sizes()
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    cases = place.prior.pair.cases
    left,right = cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = dict(tasks=[profiles[k] for k in place.prior.SHAPES],
                turns=[step,*[r['pose'] for r in left+right]],layout=cases.prior.rows.geometry('LBD',10))
    raw = json.loads(subprocess.check_output(['node','-e',WORKER,json.dumps(levels)],
                                            input=json.dumps(args,allow_nan=False),text=True,cwd=ROOT,timeout=180))
    require(len(raw)==len(levels)*len(control['rows']),'Incomplete cases')
    rows = []
    for ref in control['rows']:
        key = ref['shape'],ref['variant']
        mm = profiles[key[0]]['stature']/640
        runs = [r for r in raw if (r['shape'],r['variant'])==key]
        previous = None
        for c,r in zip(levels,runs,strict=True):
            total = sum(8*x*y*z*mm**3 for x,y,z in (b['half'] for b in r['boxes']))
            require(abs(total*1e-6-c['litres'])<1e-9 and r['size']==c['name'],'Volume changed')
            both = [[set(s) for s in r[g]] for g in ('28','56')]
            scenes = [a|b for a,b in zip(*both,strict=True)]
            if previous is not None:
                require(all(a<=b for a,b in zip(previous,scenes,strict=True)),'Lost nested hit')
            previous = scenes
            stats = place.prior.summarize(scenes)
            if c['litres']==control['reserveL']:
                require(stats==ref['byMesh']['either'] and r['boxes']==ref['boxes'],'Changed baseline')
            rows.append(dict(shape=key[0],variant=key[1],size=c['name'],
                             standing=bool(scenes[0]),**{k:stats[k] for k in ('poses','body','gear','harness')}))
    require(pin==sources(),'Source changed')
    return dict(sources=pin,levels=levels,rows=rows,poses=51,position='pelvis',
                physicalFit=None,installedVolume=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
