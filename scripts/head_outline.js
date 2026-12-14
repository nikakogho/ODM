'use strict';
const fs=require('node:fs'),{setup,rings}=require('./head_shape'),{rounded}=require('../desk/head-outline');
const {grids}=require('./shoulder_front'),{crossingFaces}=require('./rig_audit');
function inspect(task,n,power){
  const {forms:{linked:{head,neck,trunk}},strips}=setup(task,n),scale=640/task.profile.stature;
  const contact=(group,body)=>group.some(z=>crossingFaces(z,[body]).length>0);
  const neckHits=strips.map(group=>contact(group,neck));
  function score(part){
    const rows=rings(part,n),[longHead,shortHead]=strips.map(group=>contact(group,part));
    const long=longHead||neckHits[0],short=shortHead||neckHits[1];
    if(rows[0].height<=rings(trunk,n).at(-1).height)throw Error('Overlapping height intervals');
    return {long,short,longHead,shortHead,switch:long&&!short,
      perimeter:Math.max(...rows.map(r=>r.perimeter))/scale};
  }
  return {ellipse:score(head),outline:score(rounded(head,n,power))};
}
function run({task,power}){return Object.fromEntries(grids.map(n=>[n,inspect(task,n,power)]))}
if(require.main===module)process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(run)));
module.exports={inspect,run};
