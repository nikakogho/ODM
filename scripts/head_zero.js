'use strict';
// Change only the translation zero. All three variants use the same rotations and the middle ring.
const fs=require('node:fs'),{setup}=require('./head_shape'),{translate}=require('./head_shift');
const {crossingFaces}=require('./rig_audit'),{grids}=require('./shoulder_front');
function run(task,frames){
  const out={};
  for(const n of grids){
    const {forms:{linked:{head,trunk}},strips,g}=setup(task,n);
    const centre=[0,head.positions[9*n+1],0],top=g.h+g.neck+18;
    out[n]=frames.map(({rotation,deltas})=>deltas.map(shift=>{
      const part=translate(head,rotation,centre,shift.map(x=>x*2*g.S));
      const gap=Math.min(...part.positions.filter((_,i)=>i%3===1))>top+1e-7;
      const torso=!!crossingFaces(part,[trunk]).length;
      const long=strips[0].some(z=>crossingFaces(z,[part]).length>0);
      return {long,torso,gap,alone:long&&!torso&&!gap};
    }));
  }
  return out;
}
if(require.main===module){
  const {task,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(task,frames)));
}
module.exports={run};
