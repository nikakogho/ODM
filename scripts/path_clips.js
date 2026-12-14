'use strict';
// Choose while standing. Only target panel lengths vary between settings.
const fs=require('node:fs'),axis=require('./path_axis'),m=require('../desk/rig-model');
const curve=require('../desk/belt-curve'),{profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const middle=profiles.find(p=>p.id==='middle'),metrics=['path','edge'],eps=1e-8;
const names=['L front','L back','L hip','R front','R back','R hip'];
const levels=[0,.25,.5,.75,1];
function peak(values,target){
  let worst=-1,at=-1,sign='';
  for(let i=0;i<values.length;i++){
    const d=values[i]/target[i]-1;
    if(Math.abs(d)>worst){worst=Math.abs(d);at=i;sign=d<0?'shorter':'longer'}
  }
  return {v:100*worst,at,sign};
}
function select(observed,refs){
  const old=refs.originalUniform.map(r=>peak(observed.path,r.path).v);
  const idx=old.findIndex(v=>v<=Math.min(...old)+eps);
  const base=refs.originalUniform[idx];
  const ok=[0,8].filter(i=>metrics.every(k=>
    peak(observed[k],refs.half20Axis[i][k]).v<peak(observed[k],base[k]).v-eps));
  if(!ok.length)return null;
  ok.sort((i,j)=>peak(observed.path,refs.half20Axis[i].path).v-peak(observed.path,refs.half20Axis[j].path).v);
  return {idx,extra:ok[0]};
}
function targets({idx,extra},n=28){
  const panels=axis.panels(middle,m.standing(),curve.reference(middle,n),n);
  if(panels.some((p,i)=>p.name!==names[i]))throw Error('Panel order changed');
  const sign=extra===0?-1:1;
  return levels.map(t=>axis.vector(middle,panels.map(p=>{
    const a=axis.adjust(p,1+(idx-4)*.025,false);
    const b=axis.adjust(p,1+sign*(p.family==='upper'?.2:.1),true);
    return {...p,positions:a.positions.map((x,i)=>t===1?b.positions[i]:x+t*(b.positions[i]-x))};
  })));
}
function detail(samples,metric,ref){
  const history=samples.map(s=>({...peak(s[metric],ref),group:s.group}));
  const {v,at,sign,group}=history.reduce((a,b)=>a.v>=b.v?a:b);
  const sorted=history.map(o=>o.v).sort((a,b)=>a-b);
  const panel=names[Math.floor(at/(metric==='path'?5:140))];
  if(!panel||!Number.isFinite(v))throw Error('Invalid worst case');
  return {v,group,panel,sign,p95:sorted[Math.ceil(.95*sorted.length)-1]};
}
function summary(samples,refs){
  if(!samples.length)throw Error('No retained samples');
  const out={n:samples.length};
  for(const k of metrics){
    const ext=axis.extreme(samples,k);
    const floor=Math.max(...ext.high.map((hi,i)=>100*(hi-ext.low[i])/(hi+ext.low[i])));
    const values=refs.map(r=>axis.peak(ext,r[k]));
    const base=detail(samples,k,refs[0][k]),next=detail(samples,k,refs[4][k]);
    if(Math.abs(values[0]-base.v)>eps||Math.abs(values[4]-next.v)>eps||Math.min(...values)<floor-eps)
      throw Error('Extreme check failed');
    out[k]={base,next,values,floor};
  }
  return out;
}
function run(p,frames,refs,n=28){
  const w=curve.reference(p,n),sample=q=>axis.vector(p,axis.panels(p,q,w,n));
  const standing=sample(m.standing()),choice=select(standing,refs);
  if(!choice)return null;
  const options=targets(choice,n);
  const take=([clip,group,q])=>({clip,group,...sample(q)});
  const rows=frames.map(take),clips=[...new Set(rows.map(v=>v.clip))];
  const representative=poses.map(q=>take(['library',q.id,q]));
  return {choice,standing:summary([{...standing,group:'stand'}],options),
    representative:summary(representative,options),all:summary(rows,options),
    clips:Object.fromEntries(clips.map(c=>[c,summary(rows.filter(r=>r.clip===c),options)]))};
}
if(require.main===module){
  const {method,tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8')),refs=axis.references();
  const result=method==='select'?tasks.map(p=>select(axis.vector(p,axis.panels(p,m.standing(),curve.reference(p))),refs)):
    tasks.map(p=>run(p,frames,refs));
  process.stdout.write(JSON.stringify(result));
}
module.exports={peak,select,targets,detail,summary,run};
