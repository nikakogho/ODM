'use strict';
// Keep only the hand(s) newly crossing the wall at their earlier world pose.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),g=require('./guided_fit');
const {drawing}=require('./nine_lower'),{contacts,segments}=require('./nine_radii');
const {joints}=require('./nine_elbow'),{rotation,distal}=require('../desk/hand');
const {add,sub,mul,mix,dot,cross,unit,len}=require('../desk/rig-model');
const axis=(v,M)=>M.map(u=>dot(v,u));
const inverse=(v,M)=>M.reduce((x,u,i)=>add(x,mul(u,v[i])),[0,0,0]);
const close=(x,y)=>assert.ok(len(sub(x,y))<1e-6);

function coords(f){
  const basis=[cross(f.up,f.normal),f.up,f.normal].map(u=>axis(u,f.upper));
  const joint=[0,f.floor,-f.wall];
  const world=x=>add(joint,axis(x,basis));
  const local=x=>inverse(sub(x,joint),basis);
  return {world,local,basis};
}

function solve(items,scale,from,to){
  const {shoulder:S,elbow:E,wrist:W}=joints(items,scale);
  const target=to.local(from.world(W)),delta=sub(target,S);
  const a=len(sub(E,S)),b=len(sub(W,E)),d=len(delta);
  const miss=Math.max(0,d-a-b,Math.abs(a-b)-d);
  if(miss>1e-8)return {miss};
  const n=unit(delta),t=(a*a-b*b+d*d)/(2*d);
  // Choose the nearest elbow on the intersection circle of the two spheres.
  const centre=add(S,mul(n,t)),offset=sub(E,centre);
  const lateral=sub(offset,mul(n,dot(n,offset)));
  assert.ok(len(lateral)>1e-8);
  const elbow=add(centre,mul(unit(lateral),Math.sqrt(Math.max(0,a*a-t*t))));
  const turnArm=rotation(sub(E,S),sub(elbow,S)),turnFore=rotation(sub(W,E),sub(target,elbow));
  const moved=items.map(({p,o,axes})=>{
    if(distal(p)){
      const origin=to.local(from.world(o)),frame=axes.map(v=>inverse(axis(v,from.basis),to.basis));
      close(to.world(origin),from.world(o));
      axes.forEach((v,i)=>close(axis(v,from.basis),axis(frame[i],to.basis)));
      return {p,o:origin,axes:frame};
    }
    const upper=p.name.endsWith(' arm');
    return {p,o:upper?S:elbow,axes:axes.map(upper?turnArm:turnFore)};
  });
  const check=joints(moved,scale);
  close(check.wrist,target);
  close(to.world(check.wrist),from.world(W));
  close(check.shoulder,S);
  return {moved,elbowMm:len(sub(E,elbow))};
}

function run({payload,routes,control,limit}){
  const {kg,id,groups}=payload,profile=profiles.find(p=>p.id===id),model=g.shape(profile,64);
  const ref=routes.find(x=>x.level===25).route,now=routes.find(x=>x.level===100).route;
  const earlier=ref.trial.f,f=now.trial.f,from=coords(earlier),to=coords(f);
  for(const [i,a] of earlier.anchors.entries()){
    close(from.world(axis(a,earlier.upper)),to.world(axis(f.anchors[i],f.upper)));
  }
  const links=segments(now,payload.radius);
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.bound=Math.max(...p.points.map(q=>len(sub(q,p.centre))))+1e-5;
  }
  const gap=(items,state)=>{
    const rec=g.init();
    g.inspect(items,state,[],[0,0,0],state.upper,rec);
    return rec.wall;
  };
  const records=[];
  for(const {label,events} of control.results){
    const rows=new Map(groups.find(x=>x.label===label).rows.map(x=>[x.index,x]));
    for(const {index,mode,seen} of events){
      if(!seen.some(x=>x.level===100&&x.wall)||seen.some(x=>x.level===25&&x.wall))continue;
      const items=drawing({...rows.get(index),mode},profile,model);
      assert.ok(gap(items,earlier)>0&&gap(items,f)<=0);
      const moved=[],arms=[];
      for(const side of ['L','R']){
        const parts=items.filter(x=>x.p.name.startsWith(side));
        if(gap(parts,f)>0){moved.push(...parts);continue;}
        const answer=solve(parts,profile.stature/640,from,to);
        if(answer.moved)moved.push(...answer.moved);
        arms.push({side,miss:answer.miss||0,elbowMm:answer.elbowMm??null});
      }
      assert.ok(arms.length);
      const result={index,mode,label,arms};
      if(moved.length!==items.length)result.status='outOfRange';
      else if(gap(moved,f)<=0)result.status='wall';
      else if(contacts(moved,links,limit).length)result.status='support';
      else result.status='clear';
      records.push(result);
    }
  }
  return {kg,shape:id,records};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,coords,solve};
