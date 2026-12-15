'use strict';
// Distance from both straight virtual lines to body surfaces, plus a box screen.
const fs=require('node:fs'), assert=require('node:assert/strict');
const g=require('./guided_fit'),m=require('../desk/rig-model'),prev=require('./nine_detour');
const {near,gap}=require('./arm_gaps'),{inside}=require('./pull_occupancy');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const axis=(v,M)=>M.map(d=>m.dot(v,d));
const I=[[1,0,0],[0,1,0],[0,0,1]],original=new Set(['legs','torso',...g.postures.map(p=>p.id)]);

function blank(){
  return {gapMm:31,witness:null,affected:0,first:null,last:null,boxFlags:0};
}
function distance(model,{segments,frames,boxes,radius},extended){
  const groups=Object.entries(model.groups).filter(([key])=>extended||original.has(key));
  const zero=blank(),positive=blank(),byPose={};
  for(const f of frames){
    const rec=f.t===0?zero:positive;
    let hit=false,box=false;
    const hits=new Set();
    for(let j=0;j<2;j++){
      const line=[segments[5*j+2][1],f.anchors[j]];
      const upper=line.map(v=>axis(v,f.upper));
      for(const [,centre,mm] of boxes){
        // Expansion of the rectangular solid contains the rounded dilation.
        if(prev.inside(...upper,centre,mm.map(u=>u+2*radius+1e-7)))box=true;
      }
      for(const [key,items] of groups){
        const local=key==='legs'?line:upper;
        for(const {p,o,axes} of items){
          const a=axis(m.sub(local[0],o),axes),b=axis(m.sub(local[1],o),axes);
          const tree=p.arm?p.solid:p.tree;
          const enclosed=p.arm&&inside(p,a);
          const d=enclosed?0:near(tree,a,b,Math.max(radius+1e-7,rec.gapMm));
          if(d<=radius){hit=true;hits.add(key);}
          if(d<rec.gapMm){
            rec.gapMm=d;
            rec.witness={i:f.t,side:j?'right':'left',part:p.name,pose:key};
            if(p.arm&&!enclosed){
              const brute=p.closed.reduce((best,t)=>Math.min(best,gap(a,b,t)),Infinity);
              assert.ok(Math.abs(brute-d)<1e-7);
            }
          }
        }
      }
    }
    if(hit){
      rec.first??=f.t;
      rec.last=f.t;
      rec.affected++;
    }
    if(box)rec.boxFlags++;
    for(const key of hits)(byPose[key]??=[]).push(f.t);
  }
  return {zero,positive,byPose};
}

function supports(model,{segments,frames,boxes},projected,byPose){
  const entries=Object.entries(model.groups).map(([key,items])=>({
    key,items,rec:{...g.init(),gap:Array(6).fill(0)},wall:0,body:0,away:0,lineOnly:0,first:null
  }));
  let boxesHit=0;
  for(const f of frames){
    const links=[];
    for(let j=0;j<2;j++){
      const [under,out,rise,low,high]=segments.slice(5*j,5*j+5);
      links.push(under,out,rise,projected?[low[0],f.contacts[j]]:low,projected?[high[0],f.contacts[j+2]]:high,
                 [high[0],f.anchors[j]]);
    }
    const masks=entries.map(v=>g.inspect(v.items,f,links,[0,0,0],v.key==='legs'?I:f.upper,v.rec));
    const coreWall=entries.some(({key},i)=>(key==='legs'||key==='torso')&&(masks[i]&64));
    for(const [i,v] of entries.entries()){
      const mask=masks[i];
      if(mask&64)v.wall++;
      if(byPose[v.key]?.includes(f.t)&&!(mask&95)&&!coreWall)v.lineOnly++;
      if(mask&31){
        v.body++;
        if(!(mask&64)&&!coreWall){
          v.away++;
          if(!v.first){
            const r=g.init();
            g.inspect(v.items,f,links,[0,0,0],v.key==='legs'?I:f.upper,r);
            const k=r.witness.slice(0,5).findIndex(Boolean);
            assert.ok(k>=0);
            v.first={...r.witness[k],link:['under','rear','rise','low','high'][k],wallMm:r.wall};
          }
        }
      }
    }
    const boxHit=links.some(link=>{
      const [a,b]=link.map(q=>axis(q,f.upper));
      return boxes.some(([,centre,mm])=>prev.inside(a,b,centre,mm));
    });
    if(boxHit)boxesHit++;
  }
  const baseline=entries.filter(v=>original.has(v.key));
  return {boxesHit,baseline:baseline.every(v=>!v.body&&!v.wall&&v.rec.floor>=-1e-6),
    conflicts:entries.filter(v=>v.wall||v.body||v.lineOnly).map(({key,wall,body,away,lineOnly,first})=>({key,wall,body,away,lineOnly,first}))};
}

function run(input){
  const profile=profiles.find(p=>p.id===input.shape);
  if(input.extended){
    for(const pose of poses)if(!g.postures.some(p=>p.id===pose.id))g.postures.push(pose);
    assert.equal(g.postures.length,17);
  }
  return input.meshes.map(mesh=>{
    const model=g.shape(profile,mesh);
    const baseline=distance(model,input,false);
    const extended=input.extended?distance(model,input,true):null;
    const screen=input.quick?null:[true,false].map(projected=>supports(model,input,projected,(extended||baseline).byPose));
    for(const result of [baseline,extended])if(result){
      result.byPose=Object.fromEntries(Object.entries(result.byPose).map(([k,t])=>[k,t.length]));
    }
    return {mesh,baseline,extended,screen};
  });
}
if(require.main===module)console.log(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={blank,distance,run};
