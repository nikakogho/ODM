'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),{setup,rotate}=require('./head_turn');
const {crossingFaces}=require('./rig_audit'),{bodyAndStrips,grids}=require('./shoulder_front');
const {select}=require('./choice_motion');
function run(p,matrices){
  const settings=select(p),rows={};
  for(const n of grids){
    const {head,g,shapes}=setup(p,n,settings);
    const trunk=bodyAndStrips(p,m.standing(),n).scene.body.find(z=>z.name==='Trunk');
    function check(mesh){
      const hits=new Map([...shapes].map(([amount,s])=>[amount,s.hit(mesh)]));
      return {trunk:!!crossingFaces(mesh,[trunk]).length,
        ...Object.fromEntries(['long','short','three'].map(k=>[k,hits.get(settings[k])]))};
    }
    rows[n]={fixed:check(head)};
    for(const [mode,h] of [['base',3],['upper',18]]){
      const origin=g.spine.point(0,g.neck+h,0);
      rows[n][mode]=matrices.map(matrix=>check(rotate(head,matrix,origin)));
    }
  }
  return rows;
}
if(require.main===module){
  const {profile,matrices}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(profile,matrices)));
}
module.exports={run};
