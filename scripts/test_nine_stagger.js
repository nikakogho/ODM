'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {project,allowed,pack,farthest,complement}=require('./nine_stagger');
const fixed=(x,y)=>({x:[x,x],y:[y,y]});
const inside=(v,r)=>r[0]<=v&&v<=r[1];

test('Tangent cylinders and battery survive, a small penetration fails',()=>{
  const disks=[fixed(-75,85),fixed(75,85)];
  const y=161.2+Math.sqrt(75**2-36.9**2);
  for(const [delta,possible] of [[0,true],[-.01,false],[.01,true]]){
    const result=pack(disks,[fixed(0,y+delta)],76.2,152.4,true,4);
    assert.equal(Boolean(result.survivor),possible);
    assert.equal(result.unresolved,Number(possible));
  }
});

test('Two centres can lie in one region, including after subdivision',()=>{
  const region={x:[0,1],y:[85,235]};
  assert.equal(farthest([region]).upper,Math.hypot(1,150));
  const battery=fixed(-113.4,200);
  assert.ok(pack([region],[battery],76.2,152.4,true,14).survivor);
  assert.equal(pack([region],[fixed(0,160)],76.2,152.4,true,14).survivor,null);
});

test('Projection keeps every depth and distinct gaps',()=>{
  const x=[0,1];
  assert.deepEqual(project([{x,y:[1,4],z:[0,2]},{x,y:[3,7],z:[2,4]},{x,y:[9,12],z:[4,6]}]),
                   [{x,y:[1,7]},{x,y:[9,12]}]);
  assert.deepEqual(complement([[85,145],[180,200],[140,156]],85,353.4),[[156,180],[200,353.4]]);
});

test('Each actual point placement avoiding the witnesses survives the strip screen',()=>{
  const points=[[-42,114,42],[9,185,53],[42,310,79],[54,285,8]];
  for(const round of [true,false]){
    const [width,height,depth]=round?[150,150,54.9]:[71.12,152.4,71.12];
    const cells=allowed(points,{width,height,depth,round,dx:7,dz:6});
    let excluded=0,clear=0;
    for(let x=-75;x<=75;x+=5)for(let y=90;y<=350;y+=10)for(let z=0;z<=30;z+=3){
      const hit=points.some(([a,b,c])=>c>z&&c<z+depth&&
        (round?Math.hypot(a-x,b-y)<75:Math.abs(a-x)<width/2&&Math.abs(b-y)<height/2));
      const survives=cells.some(v=>inside(x,v.x)&&inside(y,v.y)&&inside(z,v.z));
      if(!survives){excluded++;assert.ok(hit);}
      if(!hit)clear++;
    }
    assert.ok(excluded>0&&clear>0);
  }
});
