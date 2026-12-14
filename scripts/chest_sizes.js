'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {resize}=require('./rig_arms'),{ringLength}=require('./arm_sections');
const {crossingFaces}=require('./rig_audit'),{variants}=require('./chest_shapes');

function check(p,ratio){
  const row={};
  for(const [pose,angle] of [['closer',-5],['original',0],['wider',5]]){
    const g=m.shape(p,m.armPose(angle)),scene={...m.figure(g),panels:[]};
    const arms=g.sides.map(({side})=>scene.body.find(v=>v.name===side+' arm'));
    const width=ringLength(arms[0],g.sides[0].arm)*p.stature/640;
    const direct=p.flexed/width,relative=p.flexed/p.stature/ratio;
    const chests=Object.entries(variants).map(([name,taper])=>
      [name,b.deform(scene,g,taper).zones.find(v=>v.name==='Chest')]);
    row[pose]={};
    for(const [size,factor] of Object.entries({original:1,relative,median:direct/relative,direct})){
      const body=arms.map((mesh,i)=>resize(mesh,g.sides[i].arm,factor));
      row[pose][size]=Object.fromEntries(chests.map(([name,chest])=>
        [name,crossingFaces(chest,body).length>0]));
    }
  }
  return row;
}
if(require.main===module){
  const {rows,medianRatio}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(rows.map(p=>check(p,medianRatio))));
}
module.exports={check};
