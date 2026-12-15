'use strict';
// Retain only candidate triangle surfaces, expressed in the torso frame.
const fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands'),curve=require('../desk/belt-curve');
const trial=require('./nine_boxes'),front=require('./nine_front'),split=require('./nine_split');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

function collect(p,n,plane,frames,emit){
  const w=curve.reference(p,n);
  const box={centre:[0,219.2,plane+42.45],mm:[303,418.4,84.9]};
  for(const q of frames){
    const s=m.shape(p,q).spine,scene=trial.drawing(p,q,n,w,.5);
    for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
      if(!split.overlaps(split.bounds(part,s,p.stature/640),box))continue;
      const v=part.positions,indices=part.indices,points=[],masks=[];
      for(let k=0;k<v.length;k+=3){
        const d=m.mul(m.sub(v.slice(k,k+3),s.o),p.stature/640);
        const x=m.dot(d,s.x),y=m.dot(d,s.y),z=m.dot(d,s.z)-plane;
        assert.ok(Number.isFinite(x+y+z));
        points.push([x,y,z]);
        masks.push((x< -151.51?1:x>151.51?2:0)|(y<9.99?4:y>428.41?8:0)|(z<-.01?16:z>84.91?32:0));
      }
      for(let i=0;i<indices.length;i+=3){
        const a=indices[i],b=indices[i+1],c=indices[i+2];
        if(!(masks[a]&masks[b]&masks[c]))emit(points[a],points[b],points[c]);
      }
    }
  }
}

function generate({n,base,extra,file}){
  const profile=profiles.find(p=>p.id==='short');
  const brake=front.layout(profile,0)[7];
  assert.deepEqual(brake.mm,[150,150,54.9]);
  const plane=brake.centre[2]-27.45;
  const fd=fs.openSync(file,'wx'),hash=crypto.createHash('sha256');
  const chunk=Buffer.alloc(72*2048);
  let used=0,count=0;
  function flush(){
    const data=chunk.subarray(0,used);
    assert.equal(fs.writeSync(fd,data),used);
    hash.update(data);
    used=0;
  }
  function emit(a,b,c){
    for(const row of [a,b,c])for(const v of row){
      chunk.writeDoubleLE(v,used);
      used+=8;
    }
    count++;
    if(used===chunk.length)flush();
  }
  try{
    collect(profile,n,plane,[m.standing(),...poses,...base],emit);
    const prior=count;
    collect(profile,n,plane,extra,emit);
    flush();
    return {prior,count,sha256:hash.digest('hex')};
  }finally{
    fs.closeSync(fd);
  }
}
if(require.main===module)process.stdout.write(JSON.stringify(generate(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={collect};
