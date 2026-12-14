'use strict';
// Local support vs arms only. Use the third flag for the last quarter of the second segment.
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {bend}=require('./bent_support'),{profiles}=require('../project/rig-profiles');
function split(t,c,setting){
  const segments=[];
  for(const [a,b,bit] of bend(t,c,setting).segments){
    if(bit===1)segments.push([a,b,1]);
    if(bit===2){
      const p=m.mix(a,b,.75);
      segments.push([a,p,2],[p,b,4]);
    }
  }
  return {segments,past:0};
}
function run({rows,standing,options,resolution}){
  const result={};
  for(const profile of profiles){
    const t=w.template(profile,resolution);
    const paths=Object.values(standing).flatMap(c=>options.map(q=>split(t,c,q)));
    const base=paths.map(()=>0),control={normal:[0,0,0],wall:Infinity};
    result[profile.id]=rows.map(row=>{
      const g=m.shape(profile,row.pose);
      const arms=[null,...row.changes].map(q=>w.screen(t,g,row,control,paths,q,base));
      // Keep only segment identities for the union of shoulder assumptions.
      return base.map((_,i)=>(arms[0][i]|arms[1][i]|arms[2][i])&7);
    });
  }
  return result;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={split};
