"""Render the recorded tall left-band crossing at its largest common witness."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_lower_view as lower, nine_offset_guard as guard

ROOT, read, require, view = lower.ROOT, lower.read, lower.require, lower.view
OUTPUT = 'project/nine-band-view.json'
EVENT = dict(clip='01_02',frame=1318,side='L',target='L thigh band')


def sources():
    pins = lower.sources()
    require(pins==read(lower.OUTPUT)['sources'],'Stale lower overlay')
    for name,digest in read(guard.OUTPUT)['sources'].items():
        require(pins.setdefault(name,digest)==digest,'Conflicting source '+name)
    for path in (lower.OUTPUT,guard.OUTPUT,'scripts/nine_band_view.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    for path,digest in pins.items():
        require(sha256((ROOT/path).read_bytes()).hexdigest()==digest,'Changed source '+path)
    return pins


CHECK = r"""
 const original=panels.view({...s,panels:changed,zones,scores:[]});
 const meshes=original.map(exportMesh);
 if(record.id==='band')for(const n of [28,56]){
   const sceneN=chest.change(boxes.drawing(p,q,n,curve.reference(p,n),.5),g,10.5).scene;
   const {after:d,error}=together.variants(sceneN,g,belt.reference(p,n));
   check(error<1e-8,'Changed join');
   const panelsN=d.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
   const parts=[...d.body,...panelsN,...d.zones.filter(bands.primary)];
   for(const [i,v] of pair.entries()){
     const u=640/p.stature;
     const b={axes:[m.X,m.Y,m.Z],center:m.add(g.spine.o,m.mul(v.centerMm,u)),half:m.mul(v.halfMm,u)};
     const hits=parts.filter(part=>carried.crosses(b,part));
     check(i===0?hits.length===1&&hits[0].name==='L thigh band':hits.length===0,'Unexpected crossing');
     if(i===0){
       const crosses=cut=>carried.crosses({...b,half:b.half.map(v=>v-cut*u)},hits[0]);
       check(crosses(shrink[n]-.001)&&!crosses(shrink[n]+.001),'Changed witness');
     }
   }
 }
"""


def worker(pair,shrink):
    code = view.WORKER
    overlay = ('const pair='+json.dumps(pair)+',shrink='+json.dumps(shrink)+';\n'+CHECK+
               lower.LOWER.split(' return {...record,meshes,high:')[0])
    changes = [
        ("p.id==='middle'","p.id==='tall'"),
        ('item=kits[index]',"item=box.reserve?{key:'reserve',mm:box.mm}:kits[index]"),
        ('const meshes=panels.view({...s,panels:changed,zones,scores:[]}).map(exportMesh);',overlay),
        ('return {...record,meshes};','return {...record,meshes,lowerPair};')]
    for a,b in changes:
        require(code.count(a)==1,'Changed scene exporter')
        code = code.replace(a,b)
    return code


def report():
    pins = sources()
    result = read(guard.OUTPUT)
    tall, = [r for r in result['rows'] if r['shape']=='tall']
    shrink = {}
    for row in tall['rows']:
        i = row['events'].index(EVENT)
        shrink[row['mesh']] = row['shrinkMm'][i]
        require(shrink[row['mesh']]==max(row['shrinkMm']),'Changed strongest event')
    require(set(shrink)=={28,56} and not tall['gear']['events'],'Changed geometry checks')
    records = guard.prior.records()
    args = guard.inputs(records)
    require(result['inputHash']==guard.prior.base.transfer.digest(args) and
            args['tests']['pair']==result['pair'],'Different guard replay')
    event, = [r for r in records if (r['clip'],r['frame'])==(EVENT['clip'],EVENT['frame'])]
    profile, = [r for r in args['tasks'] if r['id']=='tall']
    inputs = dict(tasks=[profile],turns=[dict(id='band',q=event['pose'])],layout=args['layout'])
    data = json.loads(subprocess.check_output(['node','-e',worker(result['pair'],shrink)],
                      cwd=ROOT,timeout=60,input=json.dumps(inputs,allow_nan=False),text=True))
    stand,hit = data['poses']
    require(stand['meshes']==read(lower.high.positions.sides.named.OUTPUT)['tall']['poses'][0]['meshes']
            and stand['lowerPair']==read(lower.OUTPUT)['variants']['tall'][0]['meshes'],
            'Changed standing comparison')
    meshes = hit['meshes']+hit['lowerPair']
    band, = [v for v in meshes if v['name']==EVENT['target']]
    band['color'] = '#cd452b'
    require(len(meshes)==49 and hit['id']=='band' and pins==sources(),'Incomplete or stale scene')
    return dict(sources=pins,conflict=dict(id='band',profile='tall',clip=event['clip'],
                frame=event['frame'],meshes=meshes))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
