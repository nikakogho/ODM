'use strict';
// Re-evaluate the moving support roots at a newly balanced static pose.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),{shape}=require('./guided_fit');
const {drawing}=require('./nine_lower'),{inspect}=require('./nine_grip_cases');
const {prepare}=require('./nine_branch');

function run({kg,id,trial,radius,groups}){
  const profile=profiles.find(x=>x.id===id),model=shape(profile,64);
  const check=prepare(trial,radius);
  return {kg,shape:id,results:groups.map(({label,rows})=>{
    const counts=Array.from({length:4},()=>({blocked:0,wall:0,wallOldBlocked:0,added:0,
      removed:0,clean:0,cleanWall:0,high:0,low:0,line:0,back:0}));
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const items=drawing({...row,mode},profile,model);
      const code=inspect(items,check),before=row.control[mode];
      assert.ok(before>=0);
      const d=counts[mode];
      if(code<0){
        d.wall++;
        if(!row.flag)d.cleanWall++;
        if(before)d.wallOldBlocked++;
        continue;
      }
      if(code&4)d.high++;
      if(code&8)d.low++;
      if(code&16)d.back++;
      if(code&32)d.line++;
      if(code)d.blocked++;
      if(code&&!row.flag)d.clean++;
      if(code&&!before)d.added++;
      if(!code&&before)d.removed++;
    }
    return {label,n:rows.length,counts};
  })};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run};
