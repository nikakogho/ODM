'use strict';
// Carry only the inferred angular change into each drawing. Never substitute marker lengths.
const fs=require('node:fs');
const m=require('../desk/rig-model');
const hand=require('../desk/hand');
const reach=require('./reach_paths');
const {profiles}=require('../project/rig-profiles');
const {add,sub,mul,dot}=m;
function origins(t,g,change){
  const ends={};
  for(const {side,s} of g.sides){
    const q=change?.[side];
    const d=q?hand.rotation(q.fixed,q.pivot)([s,0,0]):[s,0,0];
    const v=mul(d,g.S);
    const end=g.spine.point(v[0],g.U+v[1],v[2]);
    ends[side]=mul(sub(end,g.spine.o),t.scale);
    if(Math.abs(m.len(sub(end,g.spine.point(0,g.U,0)))-g.S)>1e-7)
      throw Error('Changed shoulder radius');
  }
  return ends;
}
function rings(t,n){
  const shapes=[];
  for(const part of t.parts.filter(p=>['Head','Neck','Trunk'].includes(p.name))){
    const rows=[];
    for(let i=0;i<part.points.length;i+=n){
      const [x,y,z]=part.points[i];
      const mid=(z+part.points[i+n/2][2])/2;
      rows.push({y,mid,w:part.points[i+n/4][0]-x,d:z-mid});
    }
    for(let j=1;j<rows.length;j++){
      const a=rows[j-1],b=rows[j];
      if(!(b.y>a.y&&a.w>0&&a.d>0))throw Error('Unexpected body sections');
      shapes.push({a,b,part:part.name});
    }
  }
  return shapes;
}
function within([x,y,z],shapes){
  for(const {a,b,part} of shapes){
    if(y<a.y||y>b.y)continue;
    const u=(y-a.y)/(b.y-a.y);
    const w=a.w+u*(b.w-a.w),d=a.d+u*(b.d-a.d),mid=a.mid+u*(b.mid-a.mid);
    if((x/w)**2+((z-mid)/d)**2<1-1e-8)return part;
  }
  return null;
}
function probe(t,g,row,ends,map,shapes){
  const wrist=[],parts=new Set(),joined=new Set();
  const back=v=>[dot(v,g.spine.x),dot(v,g.spine.y),dot(v,g.spine.z)];
  for(const {side,arm,fore} of g.sides){
    const delta=sub(ends[side],mul(sub(arm.o,g.spine.o),t.scale));
    const drawn=add(delta,mul(sub(fore.point(0,-104,0),g.spine.o),t.scale));
    wrist.push(m.len(sub(drawn,row.wrist[side])));
    for(const p of t.parts){
      if(p.name[0]!==side||!/(arm|thumb|hand)$/.test(p.name))continue;
      const upper=p.name.endsWith(' arm');
      const f=map[p.name],o=back(add(mul(sub(f.o,g.spine.o),t.scale),delta));
      const a=back(f.x),b=back(f.y),c=back(f.z);
      for(const [x,y,z] of p.points){
        const point=add(o,add(mul(a,x),add(mul(b,y),mul(c,z))));
        const part=within(point,shapes);
        if(upper&&part==='Trunk'){joined.add(side);break;}
        if(!upper&&part){parts.add(p.name);break;}
      }
    }
  }
  return {wrist,inside:[...parts],unconfirmed:joined.size<2};
}
function run({rows,resolution}){
  const data={};
  for(const profile of profiles){
    const t=reach.template(profile,resolution),shapes=rings(t,resolution);
    data[profile.id]=rows.map(row=>{
      const g=m.shape(profile,hand.centered(row.pose,row.mid));
      const map=reach.frames(g,row.hands);
      const result={};
      for(const [key,change] of Object.entries({fixed:null,...row.changes})){
        const ends=origins(t,g,change);
        const out=probe(t,g,row,ends,map,shapes);
        for(const [kg,control] of Object.entries(row.cases)){
          const hit=reach.inspect(t,g,row.hands,control,null,ends);
          out[kg]={past:!!hit.past.length,shoulder:!!hit.shoulder.length,waist:!!hit.waist.length};
        }
        result[key]=out;
      }
      return result;
    });
  }
  return data;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={origins,rings,within,probe};
