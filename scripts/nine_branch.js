'use strict';
// Compare upper support paths from different points on the two existing lower spans.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {profiles}=require('../project/rig-profiles');
const g=require('./guided_fit'),m=require('../desk/rig-model'),v=require('./nine_via');
const {arms}=require('./nine_ends'),{inside,winding,signed}=require('./pull_occupancy');
const axis=(q,M)=>M.map(a=>m.dot(a,q));
const origin=[0,0,0];

function prepare({segments,f,via,branch},radius){
  const links=[],rear=[],points=[];
  for(let j=0;j<2;j++){
    const [under,out,rise,low,high]=segments.slice(5*j,5*j+5),mid=via[j];
    const upper=branch<=1?m.mix(low[0],mid,branch):m.mix(mid,low[1],branch-1);
    const projected=branch<=1?upper:m.mix(mid,f.contacts[j],branch-1);
    links.push([low[0],mid],[mid,low[1]],[mid,f.contacts[j]],[upper,high[1]],[projected,f.contacts[j+2]],
               [low[0],f.anchors[j]]);
    rear.push(under,out,rise);
    for(const q of [low[0],high[1],f.contacts[j+2],upper,projected])points.push(axis(q,f.upper));
  }
  return items=>{
    const rec=g.init();
    rec.gap=[0,0,0,0,0,31];
    const mask=g.inspect(items,f,links,origin,f.upper,rec);
    if(mask&64)return null;
    const line=rec.gap[5]<=radius,other=g.init();
    other.gap.fill(0);
    const back=!!(g.inspect(items,f,rear,origin,f.upper,other)&63);
    const low=!!(mask&7),high=!!(mask&24),fixed=!!(mask&8),projected=!!(mask&16);
    let point=null;
    if(high||line)for(const {p,o,axes} of items)for(let i=0;i<points.length;i++){
      const q=axis(m.sub(points[i],o),axes);
      if(q.some((x,k)=>x<p.lo[k]||x>p.hi[k])||!inside(p,q))continue;
      const turn=winding(p,q);
      assert.ok(Math.abs(Math.abs(turn)-1)<1e-6);
      point??={side:i<5?'left':'right',slot:i%5,part:p.name,insideMm:-signed(p,q),turn};
    }
    return {line,low,high,fixed,projected,back,any:line||low||high||back,
            wallMm:rec.wall,point,part:rec.witness.find(Boolean)?.part??other.witness.find(Boolean)?.part};
  };
}

function tally(){
  return {eligible:0,any:0,high:0,low:0,fixed:0,projected:0,line:0,back:0,occupied:0,
          firstPoint:null,firstHigh:null};
}
function add(row,value,index){
  row.eligible++;
  for(const k of ['any','low','high','fixed','projected','line','back'])if(value[k])row[k]++;
  if(value.point){
    row.occupied++;
    row.firstPoint??={index,...value.point};
  }
  if(value.high)row.firstHigh??={index,part:value.part,wallMm:value.wallMm};
}

function run({shape,mesh,groups,trials,radius}){
  const profile=profiles.find(p=>p.id===shape),model=g.shape(profile,mesh);
  const checks=trials.map(t=>prepare(t,radius));
  const control=v.build(trials[0],radius);
  assert.equal(trials[0].branch,0);
  return groups.map(({label,poses,times})=>{
    const stats=checks.map(tally),common=checks.map(tally);
    for(const [i,pose] of poses.entries()){
      const items=arms(model,profile,pose),values=checks.map(fn=>fn(items));
      const ref=control(items);
      assert.equal(!!ref,!!values[0]);
      if(ref)for(const k of ['any','low','high','line','back'])assert.equal(ref[k],values[0][k]);
      const all=values.every(Boolean);
      for(const [j,r] of values.entries())if(r){
        add(stats[j],r,times[i]);
        if(all)add(common[j],r,times[i]);
      }
    }
    return {label,stats,common};
  });
}
if(require.main===module)console.log(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={prepare,run};
