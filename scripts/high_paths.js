'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {bend}=require('./bent_support'),{split}=require('./fixed_bends');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

function run({rows,standing,options,points,resolution}){
  const output={};
  for(const profile of profiles){
    const t=w.template(profile,resolution);
    const grid=output[profile.id]={};
    for(const [kg,start] of Object.entries(standing)){
      const layouts=points[kg].flatMap(high=>options.map(option=>({high,option})));
      const local=layouts.map(({high,option})=>split(t,{...start,high},option));
      const empty=local.map(()=>0),control={normal:[0,0,0],wall:Infinity};
      function complete(row,g,c){
        // Only the remote ends and the wall move relative to the pelvis.
        const paths=layouts.map(({high,option})=>bend(t,{...c,low:start.low,high},option));
        const base=w.screen(t,g,row,c,paths,null,null);
        return [null,...row.changes].map(q=>w.screen(t,g,row,c,paths,q,base));
      }
      const still=pose=>complete({pose,hands:null,changes:[]},m.shape(profile,pose),start)[0];
      const arms=[],registered=[];
      for(const row of rows){
        const g=m.shape(profile,row.pose);
        const modes=[null,...row.changes].map(q=>w.screen(t,g,row,control,local,q,empty));
        arms.push(empty.map((_,i)=>(modes[0][i]|modes[1][i]|modes[2][i])&7));
        if(row.cases[kg]){
          const flags=complete(row,g,row.cases[kg]);
          for(const [j,mode] of flags.entries())for(const [i,f] of mode.entries()){
            if(f&w.WALL)continue;
            const a=modes[j][i];
            if(((a&1)&&!(f&1))||((a&6)&&!(f&2)))throw Error('Lost arm crossing');
          }
          registered.push(flags);
        }
      }
      grid[kg]={arms,registered,still:[m.standing(),...poses].map(still)};
    }
  }
  return output;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
