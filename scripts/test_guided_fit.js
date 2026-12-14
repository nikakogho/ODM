'use strict';
const assert=require('node:assert/strict'),view=require('../desk/guided-view'),study=require('./guided_fit');
const m=require('../desk/rig-model'),{hits}=require('./torso_routes');
const {profiles}=require('../project/rig-profiles'),{preview}=require('../project/guided-fit');
const {sub,dot,len,add,mul}=m;
let count=0,checks=0;
for(const profile of profiles.filter(p=>['middle','tall','chest-broad'].includes(p.id))){
  const model=study.shape(profile,32);
  for(const sample of Object.values(preview))for(const pose of study.postures){
    const body=view.mesh(profile,pose,sample,false);
    const lines=study.lines(model,sample,sample,sample.bend,sample.offset);
    const stats=study.replay(model,{...sample,frames:[sample]},sample.bend,true);
    for(const key of ['legs','torso',pose.id]){
      let mask=0,wall=Infinity,floor=Infinity;
      for(const {p,o,axes} of model.groups[key]){
        const part=body.find(v=>v.name===p.name);
        const M=key==='legs'?[[1,0,0],[0,1,0],[0,0,1]]:sample.upper;
        const transform=(q,b)=>b.reduce((v,e,i)=>add(v,mul(e,q[i])),[0,0,0]);
        for(const [i,q] of p.points.entries()){
          const actual=part.positions.slice(i*3,i*3+3);
          const target=add(sample.offset,transform(add(o,transform(q,axes)),M));
          assert.ok(len(sub(actual,target))<1e-7,p.name);
          count++;
          wall=Math.min(wall,sample.wall-dot(actual,sample.normal));
          floor=Math.min(floor,sample.floor+dot(actual,sample.up));
        }
        function local(v){
          const point=sub(v,sample.offset);
          const d=sub(M.map(x=>dot(x,point)),o);
          return axes.map(e=>dot(d,e));
        }
        lines.forEach(([a,b],j)=>{
          const x=local(a),y=local(b);
          if((p.closed||p.faces).some(f=>hits(x,y,f)))mask|=1<<(j%6);
        });
      }
      assert.ok(Math.abs(stats[key].floor-floor)<1e-7);
      assert.ok(Math.abs(stats[key].wall-wall)<1e-7);
      assert.equal(mask,stats[key].mask&63);
      assert.equal(stats[key].failed,Number(!!(stats[key].mask&223)));
      checks++;
    }
  }
}
console.log(count,'viewer vertices match,',checks,'direct mesh and boundary checks');
