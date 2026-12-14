'use strict';
// Keep the limb directions fixed to their segment throughout each virtual climb.
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const s=require('./pull_occupancy'),{frames}=require('./reach_paths'),{near}=require('./arm_gaps');
const {dot,sub,mul,add}=m;
const ZERO=[0,0,0],I=[[1,0,0],[0,1,0],[0,0,1]];
const axis=(v,M)=>[dot(v,M[0]),dot(v,M[1]),dot(v,M[2])];
const labels=['top','bottom','rear','rise','line','belt'];
const postures=[m.standing(),...['arms-low','hands-in','elbows-high'].map(id=>poses.find(p=>p.id===id))];

function shape(profile,n){
  const t=w.template(profile,n);
  const groups={legs:[],torso:[]};
  for(const p of t.parts)if(p.arm)Object.assign(p,s.seal(p,n));
  for(const pose of postures){
    const g=m.shape(profile,pose),axes=frames(g),u=g.spine;
    const torso=[u.x,u.y,u.z];
    groups[pose.id]=[];
    for(const p of t.parts){
      const lower=/thigh|shin|foot|Pelvis/.test(p.name);
      if(!p.arm&&pose.id!=='stand')continue;
      const f=axes[p.name],M=lower?I:torso;
      const o=axis(mul(sub(f.o,u.o),t.scale),M);
      groups[p.arm?pose.id:lower?'legs':'torso'].push({p,o,axes:[f.x,f.y,f.z].map(v=>axis(v,M))});
    }
  }
  return {groups,rear:t.rear,belt:t.belt};
}

function lines(model,c,f,bend,origin){
  const segments=[];
  for(let j=0;j<2;j++){
    const mid=[(j?1:-1)*bend[0],bend[1],bend[2]];
    const hi=c.high[j],low=f.contacts[j];
    segments.push([hi,f.contacts[j+2]],[hi,low],[add(origin,model.rear[j]),mid],[mid,hi],
                  [hi,f.anchors[j]],[add(origin,model.belt[j]),low]);
  }
  return segments;
}

function scan(points,d){
  let best=-Infinity;
  for(const p of points){
    const x=dot(p,d);
    if(x>best)best=x;
  }
  return best;
}

function inspect(items,frame,segments,origin,M,record){
  const forward=axis(frame.normal,M),down=axis(mul(frame.up,-1),M);
  const wall=frame.wall-dot(origin,frame.normal),ground=frame.floor+dot(origin,frame.up);
  const coords=segments.map(pair=>pair.map(q=>axis(sub(q,origin),M)));
  let mask=0;
  for(const {p,o,axes} of items){
    const margin=(v,h)=>h-dot(v,o)-scan(p.points,axis(v,axes));
    const space=margin(forward,wall),floor=margin(down,ground);
    if(space<record.wall)Object.assign(record,{wall:space,wallPart:p.name,wallTime:frame.t});
    if(floor<record.floor)Object.assign(record,{floor,floorPart:p.name,floorTime:frame.t});
    if(space<=0)mask|=64;
    if(floor<=0)mask|=128;
    const tree=p.arm?p.solid:p.tree;
    for(let i=0;i<coords.length;i++){
      const k=i%6,[a,b]=coords[i],x=axis(sub(a,o),axes),y=axis(sub(b,o),axes);
      if(w.hit(tree,x,y)||(p.arm&&s.inside(p,x))){
        mask|=1<<k;
        record.gap[k]=0;
        record.witness[k]??={part:p.name,t:frame.t,side:i<6?'L':'R'};
      }else if(p.arm&&record.gap[k]>0){
        record.gap[k]=near(tree,x,y,record.gap[k]);
      }
    }
  }
  return mask;
}
function init(){
  return {wall:Infinity,floor:Infinity,gap:labels.map(()=>31),witness:labels.map(()=>null),counts:Array(8).fill(0),mask:0,failed:0};
}
function replay(model,c,bend,joint){
  const origin=joint?c.offset:ZERO,entries=Object.entries(model.groups);
  const results=Object.fromEntries(entries.map(([key])=>[key,init()]));
  for(const f of c.frames){
    const segments=lines(model,c,f,bend,origin);
    for(const [key,group] of entries){
      const rec=results[key],mask=inspect(group,f,segments,origin,key==='legs'?I:f.upper,rec);
      rec.mask|=mask;
      if(mask&127||mask&128)for(let j=0;j<8;j++)rec.counts[j]+=mask>>j&1;
      if(mask&223)rec.failed++;
    }
  }
  return results;
}
function run(input,n){
  const table={};
  for(const profile of profiles){
    const q=shape(profile,n);
    table[profile.id]=input.cases.map(c=>[replay(q,c,input.bend,true),replay(q,c,input.bend,false)]);
  }
  return table;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')),Number(process.argv[2]))));
module.exports={shape,lines,inspect,init,replay,postures,run};
