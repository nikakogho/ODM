'use strict';
// Outer bounds on the available distance from one round centre to the battery.
const fs=require('node:fs'),assert=require('node:assert/strict');
const lib=require('./nine_pair'),s=require('./nine_stagger');

function bound(rounds,boxes,width,height){
  let upper=0,witness=null;
  for(const r of rounds)for(const b of boxes){
    const x=Math.max(0,s.distance(r.x,b.x)-width/2);
    const y=Math.max(0,s.distance(r.y,b.y)-height/2);
    const d=Math.hypot(x,y);
    if(d>upper){upper=d;witness={r,b};}
  }
  return {upper,witness,rounds:rounds.length,boxes:boxes.length};
}

function run({file,count}){
  const values=lib.read(file,count);
  const points=[...lib.vertices(values,count),...lib.samples(values)];
  const cells=s.allowed(points,{dx:1,dz:2});
  const rounds=s.project(cells),both=s.project(lib.bothSides(cells));
  const control=s.farthest(rounds).upper;
  const fixed=bound(rounds,[{x:[0,0],y:[199.2,199.2]}],76.2,152.4);
  const result={control,fixed,reflectedControl:s.farthest(both).upper};
  // All three depths exceed the 30 mm travel. Dropping depth after the
  // body screen gives an optimistic rectangle for every surviving strip.
  for(const [name,width,height] of [['upright',76.2,152.4],['sideways',152.4,76.2]]){
    const boxes=s.project(s.allowed(points,{width,height,depth:71.12,round:false,dx:1,dz:2}));
    result[name]=bound(rounds,boxes,width,height);
    // Discard depth and allow either depth independently in the two motions.
    // Intersect projected strips, including neighbouring strips at seams.
    const common=[];
    for(const a of boxes)for(const b of boxes){
      const x=[Math.max(a.x[0],-b.x[1]),Math.min(a.x[1],-b.x[0])];
      const y=[Math.max(a.y[0],b.y[0]),Math.min(a.y[1],b.y[1])];
      // Expand through rounding noise at reflected boundaries.
      x[0]-=1e-8;x[1]+=1e-8;y[0]-=1e-8;y[1]+=1e-8;
      if(x[0]<=x[1]&&y[0]<=y[1])common.push({x,y});
    }
    result[name+'Both']=bound(both,common,width,height);
  }
  assert.ok(control>150);
  return result;
}

if(require.main===module)console.log(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={bound,run};
