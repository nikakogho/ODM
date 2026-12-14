'use strict';
// Compare vertical references without changing the stored build or any shoulder rows.
const fs=require('node:fs'),m=require('../desk/rig-model'),blend=require('../desk/shoulder-blend');
const {bodyAndStrips,grids}=require('./shoulder_front'),{crossingFaces}=require('./rig_audit');
const {yokes}=require('./shoulder_map');
function inspect(p,n){
  const {scene,g}=bodyAndStrips(p,m.standing(),n);
  const [head,neck,trunk]=['Head','Neck','Trunk'].map(name=>scene.body.find(z=>z.name===name));
  const contact=amount=>{
    const strips=yokes(scene).map(z=>blend.move(z,g,amount));
    return [head,neck].map(part=>strips.some(z=>crossingFaces(z,[part]).length>0));
  };
  const [longHead,longNeck]=contact(1),[shortHead,shortNeck]=contact(0);
  const long=longHead||longNeck,short=shortHead||shortNeck;
  return {long,short,longHead,longNeck,shortHead,shortNeck,switch:long&&!short,
    inverted:g.neck<=g.U+9,trunk:!!crossingFaces(head,[trunk]).length};
}
function run({profile,vertical,crown}){
  const references={original:profile.torso,vertical,crown:crown-91*profile.stature/640};
  return Object.fromEntries(grids.map(n=>[n,Object.fromEntries(Object.entries(references)
    .map(([key,torso])=>[key,inspect({...profile,torso},n)]))]));
}
if(require.main===module)process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(run)));
module.exports={inspect,run};
