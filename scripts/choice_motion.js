'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const blend=require('../desk/shoulder-blend'),curve=require('../desk/belt-curve'),fixed=require('../desk/fixed');
const carried=require('../desk/carried'),hand=require('../desk/hand'),{height}=require('../project/belt-joint');
const choice=require('./front_choice'),source=require('./shoulder_map'),joint=require('./front_joint');
const {audit}=require('./rig_audit'),{bodyAndStrips,grids}=require('./shoulder_front');
function select(p){
  const {scene,g}=bodyAndStrips(p,m.standing(),28);
  const targets=source.targets(scene.body.filter(z=>['Head','Neck'].includes(z.name)));
  const blocked=blend.steps.map(amount=>source.yokes(scene).some(z=>
    Object.keys(source.trace(blend.move(z,g,amount),targets)).length>0));
  const settings=blend.choose(blocked);
  if(choice.choice(choice.standing(p,28))!==(settings.binary===0?'two':'medium'))
    throw Error('Standing selector mismatch');
  return settings;
}
function score(p,q,arms,n,ref,settings){
  const {scene,g}=source.make(p,q,n),current=curve.change(scene,ref.weights,height);
  const boxes=fixed.follow(ref.boxes,fixed.sample(current),fixed.scale(p),true);
  const neighbors=source.targets([...current.panels,...current.zones.filter(z=>b.primary(z)&&!z.name.endsWith(' yoke'))]);
  const main=source.targets(current.body);
  const distal=name=>/ (forearm|hand|thumb)$/.test(name);
  const midpoint=m.figure(m.shape(p,hand.centered(q,arms)),n,.25,true).body;
  const alternate=source.targets(midpoint.filter(z=>distal(z.name)));
  const byAmount=new Map();
  for(const amount of new Set(Object.values(settings))){
    const strips=source.yokes(current).map(z=>blend.move(z,g,amount)),check=audit(strips,[]);
    if(check.degenerate.length)throw Error('Degenerate strip');
    const pairs=targets=>strips.flatMap(z=>Object.keys(source.trace(z,targets)).map(v=>z.name+' / '+v));
    const original=pairs(main),fixedPairs=original.filter(v=>!distal(v));
    const checks=pairs(neighbors);
    if(check.self.length)checks.push('fold');
    if(check.other.length)checks.push('opposite');
    if(boxes.some(box=>strips.some(z=>carried.crosses(box,z))))checks.push('gear');
    byAmount.set(amount,{original,midpoint:fixedPairs.concat(pairs(alternate)),checks});
  }
  return Object.fromEntries(Object.entries(settings).map(([name,x])=>[name,byAmount.get(x)]));
}
function run(p,frames){
  const settings=select(p);
  if(settings.binary!==0)throw Error('Out of scope build');
  const refs=Object.fromEntries(grids.map(n=>[n,joint.reference(p,n)]));
  const rows=frames.map(([q,arms])=>Object.fromEntries(grids.map(n=>[n,score(p,q,arms,n,refs[n],settings)])));
  return {settings,rows};
}
if(require.main===module){
  const {profile,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(profile,frames)));
}
module.exports={select,run,score};
