'use strict';
const assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const w=require('./waist_route'),m=require('../desk/rig-model');
const {drawing,hits}=require('./torso_routes'),{bend}=require('./bent_support');
const report=require('../project/bent-support.json');
let checked=0;
const control={normal:[0,0,1],wall:5000,
  low:[[-355,0,0],[355,0,0]],high:[[-390,300,39],[390,300,39]],
  anchors:[[-740,3330,340],[740,3330,340]]};
for(const profile of profiles.filter(p=>['short','middle','heavy'].includes(p.id))){
  const t=w.template(profile,32);
  const paths=report.cases['60'].rows.map(row=>bend(t,control,row));
  for(const pose of [m.standing(),...poses.filter(q=>['left-turn','elbows-high'].includes(q.id))]){
    const scene=drawing(profile,pose,32),g=m.shape(profile,pose),row={hands:null};
    const base=w.screen(t,g,row,control,paths,null,null);
    const flags=w.screen(t,g,row,control,paths,null,base);
    for(const [i,path] of paths.entries()){
      for(const [side,offset] of [[0,0],[1,3]]){
        assert.deepEqual(path.segments[offset][0],t.rear[side]);
        assert.deepEqual(path.segments[offset+1][1],control.high[side]);
        assert.deepEqual(path.segments[offset+2],[control.high[side],control.anchors[side],4]);
      }
      let mask=0;
      for(const [a,b,bit] of path.segments){
        if(scene.parts.some(p=>p.faces.some(f=>hits(a,b,f))))mask|=bit;
      }
      assert.equal(flags[i]&7,mask);
      checked++;
    }
  }
}
assert.equal(checked,108);
console.log(checked,'bent paths compared by direct triangle traversal');
