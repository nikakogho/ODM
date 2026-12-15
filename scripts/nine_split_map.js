'use strict';
// Name the support segments at the longer path's actual quarter-support balance.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),{shape}=require('./guided_fit');
const {paths}=require('./nine_elbow'),{prepare}=require('./nine_branch');
const {inspect}=require('./nine_grip_cases'),{drawing,bounds}=require('./nine_lower');

function run({id,kg,trial,radius,groups}){
  const profile=profiles.find(p=>p.id===id),model=shape(profile,64);
  const links=paths(trial,radius).filter(x=>/^(bend|lower|upper)/.test(x.name));
  const check=prepare(trial,radius);
  const results=groups.map(({label,rows})=>{
    const records=[];
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const items=drawing({...row,mode},profile,model);
      const code=inspect(items,check);
      if(!code)continue;
      const spans=code<0?[]:bounds(items,links);
      if(code>=0){
        assert.equal(!!(code&8),spans.some(x=>!x.path.startsWith('upper')));
        assert.equal(!!(code&4),spans.some(x=>x.path.startsWith('upper')));
      }
      records.push({index:row.index,mode,code,spans});
    }
    return {label,records};
  });
  return {kg,shape:id,results};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run};
