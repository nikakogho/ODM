'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),c=require('../desk/carried'),fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const front=require('./belt_front'),space=require('../desk/pack-size'),bands=require('../desk/rig-bands');
const {change,radius,pad}=require('./box_shift'),{compare}=require('./tilt_trials');
const {dimensions}=require('./pack_motion'),{shifted}=require('./pack_height');
const close=(x,y)=>assert.ok(Math.abs(x-y)<1e-7,x+' vs '+y);

function examples(p,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const neutral=fixed.reference(p,read(m.standing()));
  return [m.standing(),...poses.filter(q=>['right-step','left-bent','forward-lean'].includes(q.id))].map(q=>{
    const scene=read(q),parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)];
    const boxes=shifted(space.base(p,q,scene,neutral,'pivot'),p,dimensions.turned,1);
    return {parts,boxes,scale:p.stature/640};
  });
}
test('changes move both boxes rigidly around the shifted midpoint',()=>{
  for(const {boxes,scale} of examples(profiles[0],28)){
    const mid=pair=>m.mix(pair[0].center,pair[1].center,.5);
    const expected=m.sub(mid(boxes),m.mul(boxes[0].axes[2],11/scale));
    const angle=2*Math.PI/180;
    const r=radius(boxes,scale);
    for(const axis of [0,1,2])for(const deg of [-2,2]){
      const moved=change(boxes,scale,axis,deg,11);
      close(m.len(m.sub(mid(moved),expected)),0);
      close(radius(moved,scale),r);
      for(const [i,b] of moved.entries()){
        const k=(axis+1)%3;
        close(m.dot(b.axes[k],boxes[i].axes[k]),Math.cos(angle));
        close(m.dot(b.axes[axis],boxes[i].axes[axis]),1);
        close(m.dot(m.cross(...b.axes),b.axes[2]),1);
        const cover=change(boxes,scale,0,0,11,pad(r,2,5))[i];
        for(const x of [-1,1])for(const y of [-1,1])for(const z of [-1,1]){
          const pos=c.world(b,b.half.map((v,j)=>v*[x,y,z][j]));
          c.local(cover,pos).forEach((v,j)=>assert.ok(Math.abs(v)+5/scale<=cover.half[j]+1e-8));
        }
      }
    }
  }
});

test('filtered and full surfaces agree including an artificial near-face crossing',()=>{
  for(const n of [28,56])for(const {boxes,scale,parts} of examples(profiles.at(-1),n)){
    const b=boxes[0],dz=b.half[2]-10/scale;
    const artificial={name:'sample',indices:[0,1,2],positions:[[-10,50,dz],[10,50,dz],[0,65,dz]].flatMap(p=>c.world(b,p))};
    const all=parts.concat(artificial),expected=compare(boxes,all,scale,true);
    assert.deepEqual(compare(boxes,all,scale),expected);
    close(expected.control.sample,10-1e-7*scale);
    close(expected.slide5.sample,15-1e-7*scale);
    assert.ok(expected.turns['pitch2'].includes('sample'));
    assert.ok(!expected.turns['pitch-2']?.includes('sample'));
  }
});
