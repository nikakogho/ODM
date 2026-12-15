'use strict';
// Put recorded arm directions on a fixed virtual torso. Do not import leg or floor motion.
const assert=require('node:assert/strict'),fs=require('node:fs');
const g=require('./guided_fit'),m=require('../desk/rig-model'),{frames}=require('./reach_paths');
const {poses}=require('../project/rig-poses'),{profiles}=require('../project/rig-profiles');
const axis=(v,M)=>M.map(a=>m.dot(v,a));
const {shape,mesh,groups,trials,radius}=JSON.parse(fs.readFileSync(0,'utf8'));
const profile=profiles.find(p=>p.id===shape);
const left=poses.find(p=>p.id==='left-forward');
g.postures.push(left);
const model=g.shape(profile,mesh);
function arms(pose){
  const body=m.shape(profile,pose),axes=frames(body),u=body.spine,T=[u.x,u.y,u.z];
  return model.groups.stand.map(({p})=>{
    const f=axes[p.name],o=axis(m.mul(m.sub(f.o,u.o),profile.stature/640),T);
    return {p,o,axes:[f.x,f.y,f.z].map(v=>axis(v,T))};
  });
}
for(const pose of g.postures)assert.deepEqual(arms(pose),model.groups[pose.id]);
function prepare({segments,f}){
  const links=[];
  for(let j=0;j<2;j++){
    const [under,out,rise,low,high]=segments.slice(5*j,5*j+5);
    // Six entries per side, with the free line last. Both versions of
    // each wall link are tested on the same arm configuration.
    links.push(low,high,[low[0],f.contacts[j]],[high[0],f.contacts[j+2]],rise,[high[0],f.anchors[j]]);
  }
  return items=>{
    const rec=g.init();
    rec.gap=[0,0,0,0,0,31];
    const mask=g.inspect(items,f,links,[0,0,0],f.upper,rec);
    const line=rec.gap[5]<=radius,wall=rec.wall<=0;
    return {line,wall,wallMm:rec.wall,gap:rec.gap[5],low:!!(mask&5),high:!!(mask&10),
            rise:!!(mask&16),bothLow:(mask&5)===5,bothHigh:(mask&10)===10,
            witness:rec.witness.slice(0,5)};
  };
}
const checks=trials.map(prepare);
const controls=checks.map(check=>({raised:check(model.groups['elbows-high']),forward:check(model.groups['left-forward'])}));
function count(){
  return {wall:0,line:0,lineAway:0,lowAway:0,highAway:0,riseAway:0,bothLowAway:0,bothHighAway:0,
          firstLine:null,firstLow:null,firstHigh:null};
}
const result=groups.map(({label,poses,times})=>{
  assert.equal(times.length,poses.length);
  const stats=checks.map(count);
  let fixed=0,added=0,common=0;
  for(const [i,pose] of poses.entries()){
    const items=arms(pose),rows=checks.map(check=>check(items));
    for(const [k,r] of rows.entries()){
      const a=stats[k];
      if(r.line)a.line++;
      if(r.wall){a.wall++;continue;}
      for(const key of ['line','low','high','rise','bothLow','bothHigh'])if(r[key])a[key+'Away']++;
      if(r.line)a.firstLine??={index:times[i],...r};
      if(r.low)a.firstLow??={index:times[i],...r};
      if(r.high)a.firstHigh??={index:times[i],...r};
    }
    if(rows.every(v=>!v.wall)){
      common++;
      if(rows[0].line&&!rows[1].line)fixed++;
      if(!rows[0].line&&rows[1].line)added++;
    }
  }
  return {label,size:poses.length,stats,common,fixed,added};
});
console.log(JSON.stringify({shape,mesh,controls,result}));
