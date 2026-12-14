'use strict';
const fs=require('node:fs');
const w=require('./waist_route'), m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');

function bend(t,c,{back,up,out}){
  const low=c.low.map((p,i)=>m.add(p,[i?out:-out,up,-back]));
  return w.paths(t,{...c,low},0,{depth:0});
}
function run({rows,standing,options,resolution}){
  const table={};
  for(const profile of profiles){
    const t=w.template(profile,resolution);
    function test(row){
      const g=m.shape(profile,row.pose), out={};
      for(const [kg,c] of Object.entries(row.cases)){
        const paths=[w.paths(t,c,0),...[0,100,200,300].map(depth=>w.paths(t,c,0,{depth})),
                     ...options.map(b=>bend(t,c,b))];
        const base=w.screen(t,g,row,c,paths,null,null);
        out[kg]=[null,...row.changes].map(q=>w.screen(t,g,row,c,paths,q,base));
      }
      return out;
    }
    const fixed=pose=>test({pose,hands:null,changes:[],cases:standing});
    table[profile.id]={standing:fixed(m.standing()),poses:poses.map(fixed),frames:rows.map(test)};
  }
  const t=w.template(profiles.find(p=>p.id==='middle'),resolution);
  const preview=options.map(b=>bend(t,standing['120'],b).segments.slice(3,5)
    .map(([a,z])=>[a,z].map(point=>point.map(x=>Math.round(x)))));
  return {table,preview};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={bend};
