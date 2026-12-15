'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const trial=require('./chest_turn'),legacy=require('./chest_rim');
const model=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {poses}=require('../project/rig-poses'),{profiles}=require('../project/rig-profiles');
const {inspect}=require('./relax_panels'),{targets}=require('./shoulder_map');
const rim=require('../desk/chest-rim'),waist=require('../desk/waist-rims');
const {crossingFaces}=require('./rig_audit'),bands=require('../desk/rig-bands');

test('right step matches earlier chest and belt checks with the original band height',()=>{
  const step=poses.find(q=>q.id==='right-step');
  for(const p of [profiles[0],profiles.at(-1)]){
    const screen=trial.screen(p,[]);
    assert.equal(screen.change,false);
    for(const n of [28,56]){
      const scenes=legacy.scenes(p,step,n,curve.reference(p,n));
      for(const [k,v] of [['overlap','remesh'],['direct','direct']]){
        const scene=scenes[v],chest=rim.chest(scene),belt=waist.waist(scene);
        const {hits,ends}=inspect(scene,[],targets([chest,belt]));
        const flags=screen[n][0][k];
        assert.equal(flags.beyond,hits.some(x=>x.endsWith(' / Chest')));
        assert.equal(flags.chest,hits.concat(ends).some(x=>x.endsWith(' / Chest')));
        assert.equal(flags.belt,hits.some(x=>x.endsWith(' / Waist')));
        const parts=[...scene.panels,...scene.zones.filter(bands.primary)];
        assert.equal(flags.body,parts.some(z=>crossingFaces(z,scene.body).length));
      }
    }
  }
});

test('changing only the chest join preserves the rest of the drawing',()=>{
  const q=model.standing(),p=profiles[0];
  const scenes=legacy.scenes(p,q,28,curve.reference(p,28));
  const {overlap,direct}=trial.pair(scenes.original,model.shape(p,q));
  assert.equal(overlap.body,direct.body);
  assert.equal(overlap.zones,direct.zones);
  assert.equal(rim.check(direct),0);
  assert.equal(waist.check(overlap),0);
  for(const [i,v] of overlap.panels.entries()){
    if(v.family==='lower')assert.equal(v,direct.panels[i]);
    else assert.deepEqual(v.positions.slice(0,15),direct.panels[i].positions.slice(0,15));
  }
});
