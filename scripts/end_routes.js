'use strict';
// Fixed bilateral paths in the virtual pelvic frame. Reject a direction on its first crossing.
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const s=require('./pull_occupancy'),{profiles}=require('../project/rig-profiles');
const {near}=require('./arm_gaps');
const {sub,len}=m;

function nodes(){
  const points=[];
  for(let x=155;x<=655;x+=100)for(let y=-150;y<=750;y+=150)
    for(let z=-500;z<=0;z+=100)points.push([[-x,y,z],[x,y,z]]);
  return points;
}
function priority([clip,i]){
  return clip==='01_02'?(i===1383||i===1395||(i>=2604&&i<=2621)):
    clip==='01_04'&&i>=2521&&i<=2554;
}
function check(arms,a,b,gap=0){
  for(const {p,local} of arms){
    for(let j=0;j<2;j++){
      const u=local(a[j]),v=local(b[j]);
      if(gap?near(p.solid,u,v,gap+1e-6)<=gap:w.hit(p.solid,u,v))return true;
    }
  }
  return false;
}
function run({rows,times,points,resolution}){
  const lattice=nodes(),kg=Object.keys(points);
  const models=profiles.map(profile=>({profile,t:s.template(profile,resolution)}));
  const live=[lattice.map((_,i)=>i),...kg.map(()=>lattice.map((_,i)=>i))];
  const counts=live.map(()=>({inside:0,within10:0,within30:0,min:31}));
  const passes=[true,false].map(flag=>rows.map((r,i)=>i).filter(i=>priority(times[i])===flag));
  const kept=[];
  for(const ids of passes){
    for(const {profile,t} of models){
      const ends=[t.rear,...Object.values(points)];
      for(const i of ids){
        const row=rows[i],g=m.shape(profile,row.pose);
        const minimum=ends.map(()=>31);
        for(const q of [null,...row.changes]){
          const arms=s.parts(t,g,row,q);
          for(const [j,a] of ends.entries()){
            minimum[j]=Math.min(minimum[j],s.measure(arms,a,true)[2]);
            live[j]=live[j].filter(k=>!check(arms,a,lattice[k]));
          }
        }
        minimum.forEach((d,j)=>{
          const c=counts[j];
          c.min=Math.min(c.min,d);c.inside+=d<=1e-7;c.within10+=d<=10;c.within30+=d<=30;
        });
      }
    }
    kept.push(live.map(v=>v.slice()));
  }
  const common=live[0].filter(k=>live.slice(1).every(ids=>ids.includes(k)));
  const sizes=common.map(k=>{
    const lengths=models.flatMap(({t})=>kg.flatMap(key=>lattice[k].map((p,j)=>
      len(sub(t.rear[j],p))+len(sub(points[key][j],p)))));
    return {k,max:Math.max(...lengths),min:Math.min(...lengths)};
  });
  sizes.sort((a,b)=>a.max-b.max||a.k-b.k);
  return {counts,kept,sizes};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={nodes,priority,check,run};
