'use strict';
// Compare the same drawings across every shape, marker height, translation zero and grid.
const fs=require('node:fs'),{setup}=require('./head_shape'),{translate}=require('./head_shift');
const {crossingFaces}=require('./rig_audit'),{grids,bodyAndStrips}=require('./shoulder_front');
const {rounded}=require('../desk/head-outline'),blend=require('../desk/shoulder-blend'),m=require('../desk/rig-model');
const {score}=require('./choice_motion'),{reference}=require('./front_joint'),{yokes}=require('./shoulder_map');
const settings={long:1,half:.5,short:0};
function run(task,power,frames,arms){
  const p=task.profile,out={};
  for(const n of grids){
    const {forms:{linked:{head,trunk,neck}},g}=setup(task,n);
    const {scene}=bodyAndStrips({...p,torso:task.vertical},m.standing(),n);
    const strips=Object.values(settings).map(x=>yokes(scene).map(z=>blend.move(z,g,x)));
    const hits=part=>strips.map(pair=>pair.some(z=>crossingFaces(z,[part]).length>0));
    const alt=rounded(head,n,power);
    const top=g.h+g.neck+18;
    const rows=frames.map(({rotation,deltas})=>{
      const tests=[];
      for(const shape of [head,alt])for(const j of [3,4])for(const shift of deltas){
        const centre=[0,head.positions[3*j*n+1],0];
        const moved=translate(shape,rotation,centre,shift.map(x=>x*2*g.S));
        const gap=Math.min(...moved.positions.filter((_,i)=>i%3===1))>top+1e-7;
        const suspect=gap||!!crossingFaces(moved,[trunk]).length;
        tests.push([suspect,...hits(moved)]);
      }
      return tests;
    });
    const ref=reference(p,n);
    const limbs=arms.map(([q,wrist])=>{
      const result=score(p,q,wrist,n,ref,settings);
      return ['original','midpoint'].map(mode=>Object.values(result).map(r=>
        r[mode].some(v=>/ (arm|forearm|hand|thumb)$/.test(v))));
    });
    out[n]={standing:hits(alt),neck:hits(neck),rows,limbs};
  }
  return out;
}
if(require.main===module){
  const {task,power,frames,arms}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(task,power,frames,arms)));
}
module.exports={run};
