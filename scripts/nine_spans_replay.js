'use strict';
// Replay every matched pose with the refitted torso, including lines and wall losses.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),g=require('./guided_fit');
const {drawing}=require('./nine_lower'),{prepare}=require('./nine_branch');

function checkRoute({trial,high,low},radius){
  const {f}=trial,unchanged=prepare(trial,radius);
  return items=>{
    const ref=unchanged(items);
    if(!ref)return -1;
    const scan=links=>{
      const rec=g.init();
      rec.gap.fill(0);
      const mask=g.inspect(items,f,links,[0,0,0],f.upper,rec);
      assert.equal(mask&64,0);
      return !!(mask&63);
    };
    return (scan(high)?4:0)|(scan(low)?8:0)|(ref.back?16:0)|(ref.line?32:0);
  };
}

function run({payload,baseline,route}){
  const {kg,id,radius,groups}=payload;
  const profile=profiles.find(p=>p.id===id),model=g.shape(profile,64);
  const check=checkRoute(route,radius);
  const results=groups.map(({label,rows})=>{
    const ref=baseline.results.find(g=>g.label===label).records;
    const codes=new Map(ref.map(x=>[x.index*4+x.mode,x.code]));
    const counts=Array.from({length:4},()=>({before:0,blocked:0,wall:0,wallNew:0,added:0,
      removed:0,clean:0,high:0,low:0,line:0,back:0}));
    const problems=[];
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const before=codes.get(row.index*4+mode)||0;
      const code=check(drawing({...row,mode},profile,model));
      const v=counts[mode];
      if(before)v.before++;
      if(code){
        problems.push({mode,index:row.index,code});
        if(!before)v.added++;
        if(!row.flag)v.clean++;
      }else if(before)v.removed++;
      if(code<0){
        v.wall++;
        if(before>=0)v.wallNew++;
        continue;
      }
      if(code&4)v.high++;
      if(code&8)v.low++;
      if(code&16)v.back++;
      if(code&32)v.line++;
      if(code)v.blocked++;
    }
    return {label,n:rows.length,counts,problems};
  });
  return {kg,shape:id,results};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,checkRoute};
