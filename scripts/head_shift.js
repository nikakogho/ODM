'use strict';
const fs=require('node:fs'),{setup}=require('./head_shape'),{rotate}=require('./head_turn');
const {crossingFaces}=require('./rig_audit'),{rounded}=require('../desk/head-outline');
const {choice,standing}=require('./front_choice'),{grids}=require('./shoulder_front');

function select({task,power}){
  const {forms:{linked:{head,neck}},strips}=setup(task,28);
  const outline=rounded(head,28,power);
  const [long,short]=strips.map(group=>group.some(z=>crossingFaces(z,[outline,neck]).length>0));
  return {prior:choice(standing(task.profile,28))==='two',changed:long&&!short};
}
function translate(mesh,rotation,origin,delta){
  const moved=rotate(mesh,rotation,origin);
  return {...moved,positions:moved.positions.map((x,i)=>x+delta[i%3])};
}
function run(task,frames){
  const out={};
  for(const n of grids){
    const {forms:{linked:{head,neck,trunk}},strips,g}=setup(task,n);
    const centre=j=>[0,head.positions[3*j*n+1],0];
    const lower=centre(0),a=centre(3),b=centre(4),upper=g.spine.point(0,g.neck+18,0);
    function score(part){
      const gap=Math.min(...part.positions.filter((_,i)=>i%3===1))>upper[1]+1e-7;
      const torso=!!crossingFaces(part,[trunk]).length;
      const [long,short]=strips.map(group=>group.some(z=>crossingFaces(z,[part]).length>0));
      return {long,short,gap,torso,alone:long&&!gap&&!torso};
    }
    out[n]={neutral:score(head),rows:frames.map(({rotation,shift})=>{
      const delta=shift.map(x=>x*2*g.S);
      return {base:score(rotate(head,rotation,lower)),upper:score(rotate(head,rotation,upper)),
        middle:score(translate(head,rotation,a,delta)),high:score(translate(head,rotation,b,delta))};
    })};
  }
  return out;
}
if(require.main===module){
  const data=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(Array.isArray(data)?data.map(select):run(data.task,data.frames)));
}
module.exports={select,translate,run};
