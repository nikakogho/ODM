'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {moved}=require('./nine_shift'),saved=require('../project/nine-boxes');
test('standing adjustments translate every box rigidly along the intended torso axis',()=>{
  for(const mode of ['flat','stack'])for(const plane of Object.values(saved.planesMm)){
    const before=saved.layouts[mode].items;
    for(const [up,back] of [[0,0],[5,0],[0,5],[10,0],[0,10]]){
      const items=moved(mode,plane,{up,back});
      assert.equal(items.length,9);
      for(const [i,v] of items.entries()){
        const [x,y,z]=before[i].centre;
        assert.deepEqual(v.mm,before[i].mm);
        assert.deepEqual(v.centre,[x,y+up,z-(plane+back)]);
      }
    }
  }
});
