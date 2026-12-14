// Compare equal-coverage layouts. Poses and profiles are stress cases, not probabilities.
const {audit}=require('./rig_audit');
const {simulate}=require('../desk/rig-panels');
const {standing}=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
const {poses,byRecording}=require('../project/rig-poses');
const variants=['direct','whole','split','guided','floating','arc','wrap'];
const flags=['body','self','other','degenerate'];
const round=x=>+x.toFixed(5);
function baseline({body,zones}){
  const pair=(parts,label)=>audit(['L'].map(s=>parts.find(m=>m.name===s+label)),
    [parts.find(m=>m.name==='R'+label)]).body.length>0;
  return {thighs:pair(body,' thigh'),bands:pair(zones,' thigh band')};
}
function measure(profile,pose,layout,options){
  const scene=simulate(profile,pose,layout,options);
  const hits=audit(scene.panels,scene.body);
  const regions=scene.scores.map(score=>({...score,...Object.fromEntries(flags.map(k=>[k,
    hits[k].some(x=>x===score.name||x.startsWith(score.name+' '))]))}));
  return {profile:profile.id,pose:pose.id,regions,...Object.fromEntries(flags.map(k=>[k,!!hits[k].length])),
    ...(layout==='direct'?baseline(scene):{})};
}
function peak(cases,key){
  let best=-1,where;
  const values=cases.map(c=>Math.max(...c.regions.map(s=>{
    if(s[key]>best){best=s[key];where=[c.profile,c.pose,s.name]}
    return s[key];
  }))).sort((a,b)=>a-b);
  const mid=(values.length-1)/2;
  return {median:round((values[Math.floor(mid)]+values[Math.ceil(mid)])/2),max:round(best),where};
}
function summary(cases,base){
  const count=fn=>cases.filter(fn).length;
  const total=Object.fromEntries(flags.map(k=>[k,count(c=>c[k])]));
  const added=Object.fromEntries(flags.map(k=>[k,count((c,i)=>c[k]&&!base[i][k])]));
  return {...total,added,opening:count(c=>c.regions.some(s=>s.seam>1e-7)),
    moved:count(c=>c.regions.some(s=>s.drift>1e-7)),
    ...Object.fromEntries(['elongation','shortening','separation','step','drift'].map(k=>[k,peak(cases,k)]))};
}
function cut(cases,key,value){
  return cases.map(c=>{
    const regions=c.regions.filter(s=>s[key]===value);
    return {...c,regions,...Object.fromEntries(flags.map(k=>[k,regions.some(s=>s[k])]))};
  });
}
function compare(bodies,groups,options={},detail=false,layouts=variants){
  const rows={},out={n:bodies.length*groups.length};
  for(const l of layouts){
    const cases=rows[l]=bodies.flatMap(p=>groups.map(q=>measure(p,q,l,options)));
    const base=rows.direct;
    if(!base)throw Error('Compare direct first');
    const sum=out[l]=summary(cases,base);
    if(detail){
      for(const [key,v] of [['family','upper'],['family','lower'],['side','L'],['side','R']]){
        sum[v]=summary(cut(cases,key,v),cut(base,key,v));
      }
      sum.hits=cases.filter(c=>flags.some(k=>c[k])).map(c=>
        [c.profile,c.pose,...flags.map(k=>c.regions.flatMap(s=>s[k]?[s.name]:[]).join(', '))]);
    }
    if(rows.whole&&l!=='whole')sum.addedVsWhole=summary(cases,rows.whole).added;
  }
  for(const k of ['thighs','bands'])out[k]=rows.direct.filter(c=>c[k]).length;
  return out;
}
function run(layouts=variants){
  const common=poses.filter(p=>Object.values(byRecording).every(groups=>groups.some(q=>q.id===p.id))).map(p=>p.id);
  const out={common,standing:compare(profiles,[standing()],{},true,layouts),
    pooled:compare(profiles,poses,{},true,layouts),clips:{},sensitivity:{}};
  for(const [k,groups] of Object.entries(byRecording)){
    out.clips[k]=compare(profiles,groups.filter(q=>common.includes(q.id)),{},false,layouts);
  }
  const subset=[standing(),...poses.filter(q=>['left-step','right-step','both-up','left-turn','right-turn','forward-lean'].includes(q.id))];
  for(const [k,options] of Object.entries({default:{},longer:{iterations:96},round:{ratio:1},oval:{ratio:1.3},fine:{resolution:56}})){
    out.sensitivity[k]=compare(profiles,subset,options,false,layouts);
  }
  return out;
}
if(require.main===module){
  const result=run();
  require('fs').writeFileSync('project/rig-comparison.json',JSON.stringify(result,null,2)+'\n');
}
module.exports={measure,summary,compare,run,variants};
