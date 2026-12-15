"""Look for a reproducible intervening recorded collision with the earlier whole volume."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_box_witness as witness

ROOT,read,require = witness.ROOT,witness.read,witness.require
OUTPUT = 'project/nine-box-frames.json'
WORKER = witness.WORKER.split('function replay(p,n)')[0] + r"""
function scan(p,q,n){
  const g=m.shape(p,q);
  const b=elevated(p,'front-compact',reserveL,q,'torso','chest'),unit=b.half[0]/6;
  const {lo,hi}=tests.box;
  const center=carried.world(b,lo.map((x,k)=>((x+hi[k])/2-[16,12,6][k])*unit));
  const box={axes:b.axes,center,half:lo.map((x,k)=>(hi[k]-x)*unit/2)};
  const hits={};
  for(const v of m.figure(g,n,.5,true).body){
    if(!carried.crosses(box,v))continue;
    const local=[];
    for(let i=0;i<v.positions.length/3;i++)local.push(carried.local(box,position(v,i)));
    const depth=pt=>Math.min(...pt.map((x,k)=>box.half[k]-Math.abs(x)));
    let d=Math.max(...local.map(depth)),edge=false;
    if(d<=0){
      edge=true;
      for(let j=0;j<v.indices.length;j+=3)for(let k=0;k<3;k++){
        const a=local[v.indices[j+k]],z=local[v.indices[j+(k+1)%3]];
        for(let t=1;t<64;t++)d=Math.max(d,depth(m.mix(a,z,t/64)));
      }
    }
    hits[v.name]={insideMm:d>0?+(d*p.stature/640).toFixed(6):null,edge};
  }
  return hits;
}
function run(){
  const unmatched=[];
  for(const p of tasks)for(const [index,q] of turns.entries()){
    const coarse=scan(p,q,28);
    if(!Object.keys(coarse).length)continue;
    const fine=scan(p,q,56);
    const common=Object.keys(coarse).filter(k=>coarse[k].insideMm>0&&fine[k]?.insideMm>0);
    const row={shape:p.id,index,common,coarse,fine};
    if(common.length)return {found:row,unmatched};
    unmatched.push(row);
  }
  return {found:null,unmatched};
}
process.stdout.write(JSON.stringify(run()));
"""


def records(include_prior=False):
    import numpy as np
    from scripts import rig_replay as replay
    rig = replay.rig
    data = read('project/rig-poses.json')
    require(data['hashes']==rig.source.PLAN['files'],'Changed recordings')
    windows = {(v['clip'],v['frame']+d) for r in read(witness.grid.hand.OUTPUT)['rows']
               for v in r['events'] for d in v['sampledOffsets']}
    seen = set()
    rows = []
    for name in sorted(data['hashes']):
        raw = rig.source.load(name,rig.LABELS)
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        projected,counts = rig.project(raw)
        require(counts==data['counts'][name],'Changed frame selection')
        vectors,_ = rig.features(projected)
        for i,v in zip(map(int,np.flatnonzero(valid)),vectors,strict=True):
            if i%replay.STRIDE==0 or (name,i) in windows:
                seen.add((name,i))
                if not include_prior:
                    continue
            rows.append(dict(clip=name,frame=i,pose=replay.pose(v)))
    require(len(seen)==728 and len(rows)==(7910 if include_prior else 7182),'Different sample counts')
    return rows


def scan(rows):
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    args = dict(tasks=[profiles[k] for k in witness.field.transfer.SHAPES],
                turns=[r['pose'] for r in rows],tests=dict(box=read(witness.OUTPUT)['box']))
    result = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                                text=True,cwd=ROOT,timeout=160))
    for row in result['unmatched']+([result['found']] if result['found'] else []):
        r = rows[row['index']]
        row.update(clip=r['clip'],frame=r['frame'],poseDigest=witness.field.transfer.digest(r['pose']))
    return result


def sources():
    pin = witness.sources()
    require(pin==read(witness.OUTPUT)['sources'],'Changed whole box')
    for k in (witness.OUTPUT,'scripts/nine_box_frames.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def window(found):
    profile, = [p for p in read('project/rig-profiles.json')['profiles'] if p['id']==found['shape']]
    frames = [r for r in records(True) if r['clip']==found['clip'] and abs(r['frame']-found['frame'])<=12]
    clock = [r['frame'] for r in frames]
    center = clock.index(found['frame'])
    require(found['poseDigest']==witness.field.transfer.digest(frames[center]['pose']),'Clock changed')
    layout = witness.grid.e.prior.pair.cases.prior.rows.geometry('LBD',10)
    args = dict(tasks=[profile],turns=[r['pose'] for r in frames],
                tests=dict(box=read(witness.OUTPUT)['box']),layout=layout)
    out = json.loads(subprocess.check_output(['node','-e',witness.WORKER],input=json.dumps(args,allow_nan=False),
                                              text=True,cwd=ROOT,timeout=40))
    require([r['mesh'] for r in out]==[28,56],'Missing mesh')
    walls = read(witness.grid.hand.space.OUTPUT)['standing']
    rows = []
    for r,key in zip(out,('coarse','fine'),strict=True):
        require(sorted(part for i,part in r['body'] if i==center)==sorted(found[key]),'Changed crossing')
        body,front = r['wall'][center]
        wall = [v for v in walls if v['shape']==profile['id'] and v['mesh']==r['mesh']]
        require(sorted(v['kg'] for v in wall)==[60,120],'Missing wall comparison')
        rows.append(dict(mesh=r['mesh'],nominalHits=[clock[i] for i in r['control']],
                         bodyHits=[[clock[i],part] for i,part in r['body']],
                         possible=[[clock[i],part] for i,part in r['possible']],
                         harnessHits=[clock[i] for i in r['harness']],
                         equipmentHits=[clock[i] for i in r['equipment']],
                         centralBodyReachMm=body,centralFrontMm=front,
                         centralMargins=[dict(kg=v['kg'],planeMm=v['wallFromJointMm'],
                                              bodyMm=v['wallFromJointMm']-body,boxMm=v['wallFromJointMm']-front)
                                         for v in wall]))
    return dict(frames=clock,missing=sorted(set(range(found['frame']-12,found['frame']+13))-set(clock)),
                rows=rows)


def report():
    pin = sources()
    original = read(witness.OUTPUT)
    require(original['box']==witness.choose() and all(not r['body'] and r['samples']==730
            for r in original['rows']),'Changed reference')
    rows = records()
    result = scan(rows)
    found = result['found']
    require(found and found['shape']=='short','Expected the first drawing to have a confirmed failure')
    detail = window(found)
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,box=original['box'],eligible=len(rows),screened=found['index']+1,
                **result,window=detail,
                scope='Short drawing first. Stop on matching positive interior samples in both body meshes. '
                      'Original 120 Hz clip indices. Window uses the prior whole-box replay and standing planes.',
                continuousContact=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
