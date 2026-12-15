'use strict';
// Compare a bent lower path with both the fixed and projected wall endpoints.
const fs=require('node:fs'),assert=require('node:assert/strict'),g=require('./guided_fit');
const {arms}=require('./nine_ends'),{profiles}=require('../project/rig-profiles');
const origin=[0,0,0];

function build({segments,f,via},radius){
  const links=[],rear=[];
  for(let j=0;j<2;j++){
    const [under,out,rise,low,high]=segments.slice(5*j,5*j+5),mid=via[j];
    links.push([low[0],mid],[mid,low[1]],[mid,f.contacts[j]],high,[high[0],f.contacts[j+2]],
               [low[0],f.anchors[j]]);
    rear.push(under,out,rise);
  }
  return items=>{
    const rec=g.init();
    rec.gap=[0,0,0,0,0,31];
    const mask=g.inspect(items,f,links,origin,f.upper,rec);
    if(mask&64)return null;
    const line=rec.gap[5]<=radius;
    const other=g.init();
    other.gap.fill(0);
    const behind=g.inspect(items,f,rear,origin,f.upper,other);
    const low=!!(mask&7),high=!!(mask&24),back=!!(behind&63);
    return {low,high,line,back,any:low||high||line||back,wallMm:rec.wall,
            gap:rec.gap[5],part:rec.witness.find(Boolean)?.part??other.witness.find(Boolean)?.part};
  };
}

function stat(){
  return {eligible:0,low:0,high:0,line:0,back:0,any:0,first:null};
}
function record(row,value,index){
  row.eligible++;
  for(const k of ['low','high','line','back','any'])if(value[k])row[k]++;
  if(value.any)row.first??={index,...value};
}
function run({shape,mesh,groups,trials,radius}){
  const profile=profiles.find(p=>p.id===shape),model=g.shape(profile,mesh);
  const checks=trials.map(v=>build(v,radius));
  return groups.map(({label,poses,times})=>{
    assert.equal(times.length,poses.length);
    const results=checks.map(stat),common=checks.map(stat);
    for(const [i,pose] of poses.entries()){
      const items=arms(model,profile,pose);
      const values=checks.map(fn=>fn(items)),all=values.every(Boolean);
      for(const [k,v] of values.entries())if(v){
        record(results[k],v,times[i]);
        if(all)record(common[k],v,times[i]);
      }
    }
    return {label,results,common};
  });
}
if(require.main===module)console.log(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={build,stat,record};
