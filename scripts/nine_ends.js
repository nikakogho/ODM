'use strict';
// Replay arm directions against both tip conventions and a finite-width line.
const assert=require('node:assert/strict'),fs=require('node:fs');
const g=require('./guided_fit'),m=require('../desk/rig-model'),{frames}=require('./reach_paths');
const {inside,winding,signed}=require('./pull_occupancy');
const {profiles}=require('../project/rig-profiles');
const axis=(v,M)=>M.map(a=>m.dot(v,a));
const zero=[0,0,0];

function arms(model,profile,pose){
  const body=m.shape(profile,pose),u=body.spine,T=[u.x,u.y,u.z],axes=frames(body);
  return model.groups.stand.map(({p})=>{
    const f=axes[p.name],o=axis(m.mul(m.sub(f.o,u.o),profile.stature/640),T);
    return {p,o,axes:[f.x,f.y,f.z].map(v=>axis(v,T))};
  });
}

function examine({segments,f},radius){
  const links=[],points=[];
  for(let j=0;j<2;j++){
    const [under,out,rise,low,high]=segments.slice(5*j,5*j+5);
    links.push(low,high,[low[0],f.contacts[j]],[high[0],f.contacts[j+2]],rise,[high[0],f.anchors[j]]);
    points.push(...[low[0],low[1],high[1],f.contacts[j],f.contacts[j+2]].map(q=>axis(q,f.upper)));
  }
  return items=>{
    const rec=g.init();
    rec.gap=[0,0,0,0,0,31];
    const mask=g.inspect(items,f,links,zero,f.upper,rec);
    if(rec.wall<=0)return null;
    let eye=null,tip=null;
    // A segment containing an endpoint must also hit if that point is inside.
    // Test every origin even when the support mask is clear.
    for(const {p,o,axes} of items)for(let i=0;i<points.length;i++){
      const v=axis(m.sub(points[i],o),axes);
      if(v.some((x,k)=>x<p.lo[k]||x>p.hi[k])||!inside(p,v))continue;
      const turn=winding(p,v);
      assert.ok(Math.abs(Math.abs(turn)-1)<1e-6);
      const hit={part:p.name,side:i<5?'left':'right',slot:i%5,insideMm:-signed(p,v),turn};
      if(i%5===0)eye??=hit;else tip??=hit;
    }
    const line=rec.gap[5]<=radius,low=!!(mask&5),high=!!(mask&10),rise=!!(mask&16);
    if(eye)assert.ok(line&&low&&high);
    if(tip)assert.ok(low||high);
    return {eye,tip,line,low,high,rise,bothLow:(mask&5)===5,bothHigh:(mask&10)===10,
      support:low||high||rise,any:line||low||high||rise,
      freeLow:low&&!eye&&!tip&&!line,freeHigh:high&&!eye&&!tip&&!line};
  };
}

const keys=['eye','tip','line','low','high','bothLow','bothHigh','rise','support','any','freeLow','freeHigh'];
function count(){
  return {eligible:0,...Object.fromEntries(keys.map(k=>[k,0])),firstEye:null,firstTip:null};
}
function add(row,value,index){
  row.eligible++;
  for(const k of keys)if(value[k])row[k]++;
  if(value.eye)row.firstEye??={index,...value.eye};
  if(value.tip)row.firstTip??={index,...value.tip};
}

function run({shape,mesh,poses,times,trials,radius}){
  const profile=profiles.find(p=>p.id===shape),model=g.shape(profile,mesh);
  for(const pose of g.postures)assert.deepEqual(arms(model,profile,pose),model.groups[pose.id]);
  const checks=trials.map(t=>examine(t,radius)),stats=checks.map(count),common=checks.map(count);
  assert.equal(poses.length,times.length);
  for(const [i,pose] of poses.entries()){
    const parts=arms(model,profile,pose),results=checks.map(check=>check(parts));
    const all=results.every(Boolean);
    for(const [j,r] of results.entries())if(r){
      add(stats[j],r,times[i]);
      if(all)add(common[j],r,times[i]);
    }
  }
  return {shape,mesh,stats,common};
}

if(require.main===module)console.log(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={arms,examine,run};
