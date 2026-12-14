'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),s=require('./pull_occupancy');
const {profiles}=require('../project/rig-profiles');
// Accumulate a single minimum per fixed symmetric setting, shape and frame.
function run({rows,positions,resolution}){
  const result={};
  for(const profile of profiles){
    const t=s.template(profile,resolution);
    const totals=result[profile.id]=positions.map(()=>({hits:0,within10:0,within30:0,minimum:31,
      modes:[0,0,0],all:0,clips:[0,0]}));
    for(const row of rows){
      const g=m.shape(profile,row.pose);
      const modes=[null,...row.changes].map(q=>s.parts(t,g,row,q));
      for(let j=0;j<positions.length;j++){
        const r=totals[j];
        let minimum=31,blocked=0;
        for(let i=0;i<3;i++){
          const d=s.measure(modes[i],positions[j],false)[2];
          minimum=Math.min(minimum,d);
          if(d<=1e-7){r.modes[i]++;blocked++;}
        }
        if(blocked){r.hits++;r.clips[row.clip]++;}
        if(blocked===3)r.all++;
        if(minimum<=10)r.within10++;
        if(minimum<=30)r.within30++;
        r.minimum=Math.min(r.minimum,minimum);
      }
    }
  }
  return result;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
