'use strict';
// Compare the accelerated plane and link checks with explicit vertex and triangle calculations.
const assert=require('node:assert/strict'),fit=require('./contact_fit');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const m=require('../desk/rig-model'),{hits}=require('./torso_routes');
const s=require('./pull_occupancy'),w=require('./waist_route');
const {layouts}=require('../project/contact-fit');
let positive=0,comparisons=0;
for(const profile of profiles.slice(0,3)){
  const model=w.template(profile,32),arms=s.template(profile,32);
  for(const pose of [m.standing(),...poses]){
    const g=m.shape(profile,pose);
    for(const {p,local} of s.parts(arms,g,{hands:null},null)){
      const o=local([0,0,0]);
      const toWorld=x=>[[1,0,0],[0,1,0],[0,0,1]].map(e=>m.dot(m.sub(x,o),m.sub(local(e),o)));
      const points=p.points.map(toWorld);
      for(const c of [...Object.values(layouts),{normal:m.unit([2,1,-3]),wall:113}]){
        assert.equal(fit.plane(p,local,c),points.some(x=>m.dot(x,c.normal)>=c.wall-1e-7));
      }
      for(const c of Object.values(layouts)){
        const paths=fit.paths(model,c);
        const mask=fit.overlap(p,local,paths,true);
        let expected=0;
        for(const ends of paths){
          const [a,b,h,v]=ends.map(local);
          const inside=x=>Math.abs(s.winding(p,x))>.5;
          if(inside(a))expected|=1|8|16|32;
          if(inside(b))expected|=2|4|16;
          if(inside(h))expected|=4|8;
          if(inside(v))expected|=32;
          for(const [x,y,flag] of [[h,b,4],[h,a,8],[a,b,16],[v,a,32]])
            if(p.closed.some(face=>hits(x,y,face)))expected|=flag;
        }
        assert.equal(mask,expected);
        comparisons++;
        if(mask)positive++;
      }
    }
  }
}
assert.ok(positive>0&&positive<comparisons);
console.log(comparisons,'part checks vs direct triangles and winding, including',positive,'crossings');
