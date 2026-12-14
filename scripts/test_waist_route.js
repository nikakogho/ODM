'use strict';
const assert=require('node:assert/strict');
const m=require('../desk/rig-model');
const w=require('./waist_route'),previous=require('./torso_routes');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const c={normal:[0,0,1],wall:5000,anchors:[[-750,3300,445],[750,3300,445]],
         low:[[-355,0,0],[355,0,0]],high:[[-390,300,39],[390,300,39]]};
let checks=0,detected=0;
for(const p of profiles.filter(p=>['short','middle','heavy'].includes(p.id))){
  const t=w.template(p,32);
  assert.ok(t.rear.every(v=>v[2]<0));
  assert.ok(Math.abs(t.belt[0][0]+t.belt[1][0])<1e-7);
  for(const pose of [m.standing(),...poses.filter(q=>['forward-lean','left-turn','elbows-high'].includes(q.id))]){
    const scene=previous.drawing(p,pose,32);
    const g=m.shape(p,pose),row={hands:null};
    const paths=[-120,0,120].map(d=>w.paths(t,c,d)).concat([0,100,200,300].map(depth=>w.paths(t,c,0,{depth})));
    const base=w.screen(t,g,row,c,paths,null,null);
    const flags=w.screen(t,g,row,c,paths,null,base);
    for(const [i,path] of paths.entries()){
      // Independent world-coordinate mesh traversal, without bounding trees or part transforms.
      const actual=path.segments.reduce((mask,[a,b,bit])=>{
        const crossing=scene.parts.some(part=>part.faces.some(f=>previous.hits(a,b,f)));
        return crossing?mask|bit:mask;
      },0);
      assert.equal(flags[i]&7,actual);
      if(actual)detected++;
      checks++;
    }
    if(pose.id==='stand'){
      assert.ok(flags[1]&8192);
      assert.ok(!(flags[6]&7));
    }
  }
}
assert.ok(detected>0);
console.log(checks,'full mesh checks passed');
