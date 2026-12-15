'use strict';
// Skip a surface only if it lies wholly in front of every box in BOTH positions.
const fs=require('node:fs'),assert=require('node:assert/strict');
const trial=require('./nine_boxes'),shift=require('./nine_shift');
const curve=require('../desk/belt-curve'),model=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles'),saved=require('../project/nine-boxes');

function behind(spine,plane){
  const {o,z}=spine;
  return mesh=>{
    const p=mesh.positions;
    let rear=-Infinity;
    for(let i=0;i<p.length;i+=3){
      const depth=(o[0]-p[i])*z[0]+(o[1]-p[i+1])*z[1]+(o[2]-p[i+2])*z[2];
      if(depth>=plane-1e-5)return true;
      rear=Math.max(rear,depth);
    }
    assert.ok(Number.isFinite(rear));
    return false;
  };
}
function run({id,n,frames}){
  const p=profiles.find(v=>v.id===id),plane=trial.setting(p),w=curve.reference(p,n);
  assert.equal(plane,saved.planesMm[id]);
  const positions=[0,10].map(back=>['flat','stack'].map(mode=>{
    const items=shift.moved(mode,plane,{up:0,back});
    assert.ok(items.every(item=>-item.centre[2]-item.mm[2]/2>=plane-1e-8));
    return items;
  }));
  const hits=[];
  for(const [i,q] of frames.entries()){
    const scene=trial.drawing(p,q,n,w,.5);
    const keep=behind(model.shape(p,q).spine,plane*640/p.stature);
    const reduced={body:scene.body.filter(keep),panels:scene.panels.filter(keep),zones:scene.zones.filter(keep)};
    const inspect=s=>positions.map(groups=>groups.map(items=>trial.check(p,q,s,items)));
    const result=inspect(reduced);
    const flagged=result.some(group=>group.some(r=>r.body.length||r.harness.length));
    if(flagged||i===0||i===frames.length-1)assert.deepEqual(result,inspect(scene));
    if(flagged)hits.push([i,...result]);
  }
  return {count:frames.length,hits};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,behind};
