'use strict';
// Rigid box placements in the torso frame. Each band's upright setting stays fixed.
const fs=require('node:fs'),assert=require('node:assert/strict');
const trial=require('./nine_boxes'),move=require('./nine_shift'),model=require('../desk/rig-model');
const curve=require('../desk/belt-curve'),{profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses'),saved=require('../project/nine-balance');
function positions(p,mode){
  const rear=trial.setting(p)+10;
  assert.equal(rear,saved.inventory.planesMm[p.id]);
  const side=5*Math.ceil(Math.max(p.hipWidth,p.chestWidth,p.waistWidth,p.shoulderWidth)/10)+10;
  const B=move.moved(mode,rear,{up:0,back:0});
  const F=B.map(v=>({...v,centre:[v.centre[0],v.centre[1],-v.centre[2]]}));
  // Side pairs retain the distance from the original plane and turn a quarter turn.
  // The single power box has no side option. Preserve indexing for the mesh checker.
  const S=B.map(v=>{
    if(v.key==='power')return v;
    const [x,y,z]=v.centre,[w,h,d]=v.mm;
    assert.ok(x!==0);
    return {...v,mm:[d,h,w],centre:[Math.sign(x)*(side-z-rear),y,0]};
  });
  return {B,F,S};
}
function run(p){
  const layouts=Object.fromEntries(['flat','stack'].map(k=>[k,positions(p,k)]));
  const actions=[model.standing(),...poses];
  const hits=[];
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    for(const q of actions){
      const scene=trial.drawing(p,q,n,w,.5);
      for(const [name,layout] of Object.entries(layouts))for(const [side,items] of Object.entries(layout)){
        const groups=trial.check(p,q,scene,items);
        for(const [kind,pairs] of Object.entries(groups))for(const [i,part] of pairs){
          if(side==='S'&&items[i].key==='power')continue;
          hits.push({name,side,i,n,pose:q.id,kind,part});
        }
      }
    }
  }
  return {id:p.id,layouts,hits,poses:actions.map(q=>q.id)};
}
if(require.main===module){
  const {id}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(profiles.find(p=>p.id===id))));
}
module.exports={positions,run};
