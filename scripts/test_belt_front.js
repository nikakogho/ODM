'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),front=require('../desk/belt-front'),rim=require('../desk/chest-rim');
const belt=require('../desk/waist-rims'),{step,directions}=require('./band_order');
const {reference,scenes}=require('./belt_front'),{run}=require('./front_motion');
const {profiles}=require('../project/rig-profiles');

test('front weight is symmetric and bounded, and vanishes on the sides and back',()=>{
  const val=a=>front.weight(a*Math.PI/180);
  for(let a=0;a<=180;a++){
    assert.equal(val(a),val(-a));
    assert.ok(val(a)>=0&&val(a)<=1);
    if(a<=42)assert.equal(val(a),1);
    if(a>=72)assert.equal(val(a),0);
  }
  assert.ok(Math.abs(val(57)-.5)<1e-7);
});

test('endpoint order and local directions can disagree on a folded path',()=>{
  const line=values=>({positions:values.flatMap(y=>Array.from({length:5},(_,j)=>[j,y,0]).flat())});
  const g={spine:{y:m.Y}};
  const rising=directions(line([0,1,2,3,4,5,6,7,8]),g);
  assert.deepEqual(rising,{low:[],high:[],first:[],last:[]});
  const turning=directions(line([0,-1,2,3,4,5,6,7,6]),g);
  assert.deepEqual(turning.first,[0,1,2,3,4]);
  assert.deepEqual(turning.last,turning.first);
  assert.deepEqual(turning.low,[]);
  assert.deepEqual(directions(line([0,1,2,3,4,5,6,7,0]),g).high,turning.first);
});

test('front changes preserve the other four panels, lower edge and both joins',()=>{
  for(const p of [profiles[0],profiles.at(-1)])for(const n of [28,56]){
    const ref=reference(p,n);
    for(const q of [step,m.standing()]){
      const versions=scenes(p,q,n,ref,front.drops);
      const base=versions[0],old=belt.waist(base),half=old.positions.length/2;
      for(const drop of front.drops.slice(1)){
        const v=versions[drop],b=belt.waist(v);
        assert.equal(rim.check(v),0);
        assert.equal(belt.check(v),0);
        assert.equal(v.body,base.body);
        assert.equal(rim.chest(v),rim.chest(base));
        assert.deepEqual(b.positions.slice(0,half),old.positions.slice(0,half));
        assert.notDeepEqual(b.positions,old.positions);
        for(const [i,panel] of v.panels.entries()){
          const before=base.panels[i].positions;
          if(panel.name.endsWith('front')){
            assert.deepEqual(panel.positions.slice(-15),before.slice(-15));
            assert.notDeepEqual(panel.positions.slice(0,15),before.slice(0,15));
          }else assert.deepEqual(panel.positions,before);
        }
      }
      assert.throws(()=>front.change(base,m.shape(p,q),ref.waist,23));
    }
  }
});

test('use a separate standing reference for each belt shape',()=>{
  const [standing]=run(profiles[2],[m.standing()],28,front.drops);
  for(const row of Object.values(standing))
    for(const k of ['path','edge','pathAll','edgeAll'])assert.equal(row[k],0);
});
