'use strict';
// A sufficient obstruction independent of elbow angle and hand orientation.
const assert=require('node:assert/strict'),fs=require('node:fs');
const m=require('../desk/rig-model'),{profiles}=require('../project/rig-profiles');
const g=require('./guided_fit'),{arms}=require('./nine_ends'),{inside,winding}=require('./pull_occupancy');
const {joints,swivel,paths}=require('./nine_elbow');
const {dot,len,mix,mul,sub,unit}=m;
const axis=(q,M)=>M.map(v=>dot(q,v));

function cylinder(part,scale){
  // For each sector, both triangles between the wrist and next ring
  // lie beyond this radius when projected onto the sector bisector.
  const n=part.n,r=12*scale*Math.cos(Math.PI/n)-1e-7;
  const y=-104*scale,h=30*scale;
  const faces=new Set(part.faces.map(f=>f.p.map(x=>part.points.indexOf(x)).join(',')));
  for(let i=0;i<n;i++){
    const a=2*Math.PI*(i+.5)/n,dir=[Math.sin(a),0,Math.cos(a)];
    const j=(i+1)%n;
    assert.ok(faces.has([i,j,i+n].join(','))&&faces.has([i+n,j,j+n].join(',')));
    for(const k of [i,j,i+n,j+n]){
      const p=part.points[k];
      assert.ok(dot(p,dir)>r&&Math.abs(p[1]-y-(k>=n?h:0))<1e-7);
    }
  }
  for(const t of [.01,.5,.99])assert.ok(inside(part,[0,y+h*t,0]));
  return {r,h};
}

function bound(items,scale,links){
  const fore=items.find(x=>x.p.name.endsWith(' forearm'));
  const {r,h}=cylinder(fore.p,scale);
  const {shoulder,elbow,wrist}=joints(items,scale);
  const n=unit(sub(shoulder,wrist)),u=unit(sub(elbow,wrist));
  const c=dot(n,u),s=len(m.cross(n,u));
  const evidence=[];
  for(const link of links){
    // Each tested point belongs to the virtual support itself. The grid
    // only locates a witness. The angular bound below is continuous.
    const {a,b,name,side}=link;
    if(name==='line')continue;
    let best=null;
    for(let i=0;i<=512;i++){
      const point=mix(a,b,i/512),v=sub(point,wrist);
      const z=dot(v,n),rho=len(sub(v,mul(n,z)));
      const lo=c*z-s*rho,hi=c*z+s*rho;
      if(lo<=0||hi>=h)continue;
      const radial=Math.sqrt(Math.max(0,dot(v,v)-lo*lo));
      const margin=Math.min(lo,h-hi,r-radial);
      if(margin>1e-5&&(!best||margin>best.margin))
        best={name,side,i,point,lo,hi,radial,margin};
    }
    if(best){
      for(const deg of [0,45,90,135,180,225,270,315]){
        const test=swivel(items,scale,deg,false).find(x=>x.p===fore.p);
        const q=axis(sub(best.point,test.o),test.axes);
        assert.ok(inside(fore.p,q)&&Math.abs(Math.abs(winding(fore.p,q))-1)<1e-6);
      }
      evidence.push(best);
    }
  }
  return {r,h,c,s,shoulder,wrist,evidence};
}

function run({payload,row}){
  const {kg,shape,chosen,radius,selected}=payload;
  const profile=profiles.find(p=>p.id===shape),result=[];
  assert.ok(kg===row.kg&&shape===row.shape);
  const models=new Map();
  for(const group of row.groups)for(const record of group.cases){
    for(const [j,test] of record.trials.entries()){
      if(!test||test.rigid!==null)continue;
      const ref=selected.find(x=>x.label===group.label).blocked.find(x=>x.index===record.index);
      for(const side of test.sides){
        if(side.rigid?.deg!=null)continue;
        const runs=[32,64,128].map(mesh=>{
          if(!models.has(mesh))models.set(mesh,g.shape(profile,mesh));
          const all=arms(models.get(mesh),profile,ref.pose);
          const one=all.filter(x=>x.p.name[0]===side.side);
          return {mesh,...bound(one,profile.stature/640,paths(chosen[j],radius))};
        });
        result.push({kg,shape,branch:chosen[j].branch,group:group.label,index:record.index,side:side.side,runs});
      }
    }
  }
  return result;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={cylinder,bound,run};
