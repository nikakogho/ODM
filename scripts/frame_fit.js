'use strict';
const fs=require('node:fs'),g=require('./guided_fit');
const {profiles}=require('../project/rig-profiles');
const [n,start,step]=process.argv.slice(2).map(Number);
const input=JSON.parse(fs.readFileSync(0,'utf8'));
// On a close approach, repeat only that pose to locate the closest arm and time.
function examine(model,c,joint){
  const rows=g.replay(model,c,input.bend,joint),origin=joint?c.offset:[0,0,0];
  for(const {id} of g.postures){
    const row=rows[id],gap=Math.min(...row.gap.slice(0,5)),k=row.gap.indexOf(gap);
    if(gap===31)continue;
    if(!gap){row.closest=row.witness[k];continue;}
    const record=g.init();
    scan:for(const f of c.frames){
      const links=g.lines(model,c,f,input.bend,origin);
      for(const item of model.groups[id]){
        g.inspect([item],f,links,origin,f.upper,record);
        if(record.gap[k]===gap){
          row.closest={part:item.p.name,t:f.t};
          break scan;
        }
      }
    }
    if(!row.closest)throw Error('Missing gap witness');
  }
  return rows;
}
const table={};
for(let i=start;i<profiles.length;i+=step){
  const profile=profiles[i],model=g.shape(profile,n);
  table[profile.id]=input.cases.map(c=>[true,false].map(joint=>examine(model,c,joint)));
}
process.stdout.write(JSON.stringify(table));
