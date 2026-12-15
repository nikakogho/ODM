'use strict';
// Isolated geometric alternatives at fixed shoulder and wrist points.
const fs=require('node:fs'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),{profiles}=require('../project/rig-profiles');
const g=require('./guided_fit'),{arms}=require('./nine_ends'),{prepare}=require('./nine_branch');
const {signed,winding}=require('./pull_occupancy');
const {add,sub,dot,mul,cross,unit,len,mix,clamp}=m;
const axis=(q,M)=>M.map(v=>dot(q,v));
const distal=x=>/hand|thumb/.test(x.p.name);
const close=(x,y)=>assert.ok(len(sub(x,y))<1e-7);

function joints(items,scale){
  const upper=items.find(x=>x.p.name.endsWith(' arm'));
  const fore=items.find(x=>x.p.name.endsWith(' forearm'));
  const shoulder=upper.o,elbow=fore.o,wrist=add(elbow,mul(fore.axes[1],-104*scale));
  close(add(shoulder,mul(upper.axes[1],-112*scale)),elbow);
  return {shoulder,elbow,wrist};
}

function swivel(items,scale,degrees,holdHand){
  const {shoulder,elbow,wrist}=joints(items,scale);
  const n=unit(sub(wrist,shoulder)),a=degrees*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  const rotate=v=>add(add(mul(v,c),mul(cross(n,v),s)),mul(n,(1-c)*dot(n,v)));
  const moved=items.map(x=>holdHand&&distal(x)?x:
    {p:x.p,o:add(shoulder,rotate(sub(x.o,shoulder))),axes:x.axes.map(rotate)});
  const pose=joints(moved,scale);
  close(pose.shoulder,shoulder);
  close(pose.wrist,wrist);
  for(const k of ['shoulder','wrist']){
    assert.ok(Math.abs(len(sub(elbow,pose[k]))-len(sub(pose.elbow,pose[k])))<1e-7);
  }
  if(holdHand)assert.ok(moved.filter(distal).every(x=>items.includes(x)));
  return moved;
}

// Each support segment in the same upper-body coordinates as the arm mesh.
function paths({segments,f,via,branch},radius){
  const out=[];
  for(let j=0;j<2;j++){
    const [under,outer,rise,low,high]=segments.slice(5*j,5*j+5),mid=via[j];
    const root=end=>branch<=1?mix(low[0],mid,branch):mix(mid,end,branch-1);
    const paths={under,outer,rise,bend:[low[0],mid],lower:[mid,low[1]],
      lowerProjected:[mid,f.contacts[j]],upper:[root(low[1]),high[1]],
      upperProjected:[root(f.contacts[j]),f.contacts[j+2]],line:[low[0],f.anchors[j]]};
    for(const [name,[a,b]] of Object.entries(paths))
      out.push({name,side:j?'R':'L',a:axis(a,f.upper),b:axis(b,f.upper),radius:name==='line'?radius:0});
  }
  return out;
}

function ball(items,scale,links){
  const {wrist}=joints(items,scale),hand=items.find(x=>x.p.name.endsWith(' hand'));
  const local=axis(sub(wrist,hand.o),hand.axes);
  const depth=-signed(hand.p,local);
  assert.ok(depth>0&&Math.abs(Math.abs(winding(hand.p,local))-1)<1e-6);
  // A sphere centred at the wrist and strictly inside the closed hand stays
  // occupied for every rigid hand orientation about that point.
  let best=null;
  for(const {name,side,a,b,radius} of links){
    const v=sub(b,a),t=clamp(dot(sub(wrist,a),v)/dot(v,v));
    const distance=len(sub(wrist,mix(a,b,t))),margin=depth+radius-distance;
    if(margin>1e-6&&(!best||margin>best.margin))
      best={name,side,t,distance,depth,radius,margin};
  }
  return best;
}

function search(items,scale,check,hold){
  let wall=0;
  for(let i=1;i<=180;i++){
    for(const deg of i===180?[180]:[i,-i]){
      const pose=swivel(items,scale,deg,hold);
      const hit=check(pose);
      if(!hit){wall++;continue;}
      if(!hit.any)return {deg,wall};
    }
  }
  return {deg:null,wall};
}

function compare(items,scale,check,links){
  const sides=[];
  for(const side of ['L','R']){
    const one=items.filter(x=>x.p.name[0]===side);
    assert.equal(one.length,4);
    const hit=check(one);
    if(!hit.any)continue;
    const hand=check(one.filter(distal)),arm=check(one.filter(x=>!distal(x)));
    assert.ok(hand.any||arm.any);
    const obstruction=ball(one,scale,links);
    if(obstruction)assert.ok(hand.any);
    const fixed=hand.any?null:search(one,scale,check,true);
    const rigid=obstruction?null:search(one,scale,check,false);
    sides.push({side,hand:hand.any,arm:arm.any,obstruction,fixed,rigid});
  }
  assert.ok(sides.length);
  const result={sides};
  for(const key of ['fixed','rigid']){
    const angles=sides.map(s=>s[key]?.deg);
    result[key]=angles.some(x=>x==null)?null:Math.max(...angles.map(Math.abs));
    if(result[key]==null)continue;
    const combined=['L','R'].flatMap(side=>{
      const one=items.filter(x=>x.p.name[0]===side),r=sides.find(x=>x.side===side);
      return r?swivel(one,scale,r[key].deg,key==='fixed'):one;
    });
    assert.equal(check(combined)?.any,false);
  }
  return result;
}

function run({shape,kg,mesh,radius,chosen,selected}){
  const profile=profiles.find(x=>x.id===shape),model=g.shape(profile,mesh);
  const checks=chosen.map(t=>prepare(t,radius)),links=chosen.map(t=>paths(t,radius));
  const groups=selected.map(({label,eligible,blocked})=>{
    const cases=blocked.map(({pose,index,hits})=>{
      const items=arms(model,profile,pose);
      const trials=checks.map((check,j)=>{
        assert.deepEqual(JSON.parse(JSON.stringify(check(items))),hits[j]);
        return hits[j].any?compare(items,profile.stature/640,check,links[j]):null;
      });
      return {index,trials};
    });
    return {label,eligible,cases};
  });
  return {shape,kg,groups};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={joints,swivel,paths,ball,run};
