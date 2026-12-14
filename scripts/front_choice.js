'use strict';
// A virtual selector sees only the standing head and neck. Keep its decision during every pose.
const fs=require('node:fs'),m=require('../desk/rig-model'),front=require('../desk/shoulder-front');
const source=require('./shoulder_map'),joint=require('./front_joint'),screen=require('./shoulder_front');
function standing(p,n){
  const {scene,g}=screen.bodyAndStrips(p,m.standing(),n);
  const targets=source.targets(scene.body.filter(z=>['Head','Neck'].includes(z.name)));
  const count=k=>source.yokes(scene).some(z=>Object.keys(source.trace(front.move(z,g,k),targets)).length);
  return {medium:count('medium'),two:count('two')};
}
function choice(test){return test.medium&&!test.two?'two':'medium'}
function compare(row){
  const a=row.medium,b=row.two;
  return {before:a.harness,after:b.harness,gear:b.gear&&!a.gear,
    regained:b.contacts.filter(k=>!a.contacts.includes(k)),
    removed:a.contacts.filter(k=>!b.contacts.includes(k))};
}
function run(p){
  const standingChecks=Object.fromEntries(screen.grids.map(n=>[n,standing(p,n)]));
  const pick=choice(standingChecks[28]),row={standingChecks,pick};
  if(pick==='medium')return row;
  for(const n of screen.grids){
    const ref=joint.reference(p,n),poses=[m.standing(),...source.poses];
    row[n]=Object.fromEntries(poses.map(q=>[q.id,compare(joint.evaluate(p,q,n,ref))]));
  }
  return row;
}
if(require.main===module){
  const profiles=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(run)));
}
module.exports={standing,choice,compare,run};
