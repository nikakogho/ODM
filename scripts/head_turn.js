'use strict';
// Rotate the head alone in the torso frame. The neck, shoulder strips and torso stay fixed.
const fs=require('node:fs'),m=require('../desk/rig-model'),blend=require('../desk/shoulder-blend');
const screen=require('./shoulder_front'),source=require('./shoulder_map'),{select}=require('./choice_motion');
const {crossingFaces}=require('./rig_audit');
function rotate(mesh,matrix,origin){
  const positions=mesh.positions.slice();
  for(let i=0;i<positions.length;i+=3){
    const point=m.sub(positions.slice(i,i+3),origin);
    for(let j=0;j<3;j++)positions[i+j]=origin[j]+m.dot(matrix[j],point);
  }
  return {...mesh,positions};
}
function setup(p,n,settings){
  const {scene,g}=screen.bodyAndStrips(p,m.standing(),n);
  const head=scene.body.find(v=>v.name==='Head'),neck=scene.body.find(v=>v.name==='Neck');
  const shapes=new Map();
  for(const v of new Set(Object.values(settings))){
    const strips=source.yokes(scene).map(z=>blend.move(z,g,v));
    const hit=mesh=>strips.some(z=>crossingFaces(z,[mesh]).length>0);
    shapes.set(v,{hit,neck:hit(neck),head:hit(head)});
  }
  return {shapes,head,g};
}
function replay(p,rotations){
  const settings=select(p);
  if(settings.binary!==0)throw Error('Expected the switched group');
  const rows={};
  for(const n of screen.grids){
    const {shapes,head,g}=setup(p,n,settings);
    const state=rows[n]={};
    for(const [k,v] of Object.entries(settings))state[k]={head:shapes.get(v).head,neck:shapes.get(v).neck,turns:[]};
    for(const matrix of rotations){
      const hits=new Map([...shapes.keys()].map(x=>[x,[]]));
      for(const h of [3,18]){
        const moved=rotate(head,matrix,g.spine.point(0,g.neck+h,0));
        for(const [v,shape] of shapes)hits.get(v).push(shape.hit(moved));
      }
      for(const [k,v] of Object.entries(settings))state[k].turns.push(hits.get(v));
    }
  }
  return rows;
}
if(require.main===module){
  const {profile,rotations}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(replay(profile,rotations)));
}
module.exports={rotate,setup,replay};
