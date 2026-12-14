'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {audit}=require('./rig_audit');
const {triangleContact}=require('../desk/fit-intersections');

const clear={body:[],self:[],other:[],degenerate:[]};
const tri=(name,points)=>({name,positions:points.flat(),indices:[0,1,2]});
const floor=tri('base',[[0,0,0],[4,0,0],[0,4,0]]);
const cut=tri('cut',[[1,1,-1],[1,1,1],[1,3,1]]);

test('body and other panel flags are independent, unique and in input order',()=>{
  const right={...cut,name:'right',family:'lower',side:'R'};
  const left={...floor,name:'left',family:'upper',side:'L'};
  assert.deepEqual(audit([right,left],[floor,floor]),{
    ...clear,body:['right','left'],other:['right','left']
  });
  assert.deepEqual(audit([left],[cut,cut]),{...clear,body:['left']});
  assert.deepEqual(audit([],[]),clear);
});

test('coplanar interior overlaps count with either winding, seams and point touches do not',()=>{
  const inside=tri('inside',[[1,1,0],[1,2,0],[2,1,0]]);
  const neighbour=tri('rim',[[0,4,0],[4,0,0],[4,4,0]]);
  const tip=tri('tip',[[1,1,0],[1,0,1],[2,0,1]]);
  const bent=tri('hinge',[[0,0,0],[0,4,0],[1,1,2]]);
  for(const touching of [neighbour,tip,bent])
    assert.deepEqual(audit([floor,touching],[]),clear);
  for(const indices of [[0,1,2],[2,1,0]])
    assert.deepEqual(audit([floor,{...inside,indices}],[]),{...clear,other:['base','inside']});
});

test('self checks ignore adjacent faces and detect non-adjacent sheets',()=>{
  const adjacent={name:'sheet',positions:[...floor.positions,4,4,0],indices:[0,1,2,1,3,2]};
  assert.deepEqual(audit([adjacent],[]),clear);
  const folded={...adjacent,positions:[...adjacent.positions,...cut.positions],
    indices:[...adjacent.indices,4,5,6]};
  assert.deepEqual(audit([folded],[]),{...clear,self:['sheet']});
  const vertex={name:'pin',positions:[...floor.positions,1,1,-1,1,1,1],indices:[0,1,2,0,3,4]};
  assert.deepEqual(audit([vertex],[]),{...clear,self:['pin']});
});

test('a crossing along an indexed interior edge differs from a tangency',()=>{
  const seam={name:'strip',positions:[1,1,0,1,2,0,1,1,1,1,1,-1],indices:[0,1,2,1,0,3]};
  assert.deepEqual(audit([seam],[floor]),{...clear,body:['strip']});
  assert.deepEqual(audit([floor],[seam]),{...clear,body:['base']});
  const tangent={...seam,positions:[...seam.positions.slice(0,9),1.5,1,1]};
  assert.deepEqual(audit([floor],[tangent]),clear);
  assert.deepEqual(audit([floor],[{...seam,indices:[0,1,2]}]),clear);
});

test('discard degenerate faces individually, report mesh names, reject malformed inputs',()=>{
  const collapsed={...floor,indices:[0,1,1,0,0,0,0,1,2]};
  const line=tri('line',[[1,1,1],[2,2,2],[3,3,3]]);
  assert.deepEqual(audit([collapsed],[line,cut]),{
    ...clear,body:['base'],degenerate:['base','line']
  });
  assert.deepEqual(audit([line],[cut]),{...clear,degenerate:['line']});
  assert.throws(()=>audit([{...cut,indices:[1,2,3]}],[]),/index/);
  assert.throws(()=>audit([],[{...floor,positions:[0,NaN,2]}]),/mesh/);
});

test('boxes alone and infinite plane intersections are insufficient',()=>{
  const distant=tri('far',[[3,3,-2],[3,3,2],[3,4,0]]);
  assert.deepEqual(audit([floor],[distant]),clear);
});

test('typed arrays, shared indices and many faces across the tree',()=>{
  const positions=[], indices=[];
  for(let y=0;y<=10;y++) for(let x=0;x<=10;x++){
    const i=y*11+x;
    positions.push(x,y,0);
    if(x && y) indices.push(i-12,i-1,i,i-12,i,i-11);
  }
  const grid={name:'grid',positions:Float64Array.from(positions),indices:Uint16Array.from(indices)};
  const nearCorner=tri('corner',[[9,8,-1],[9,10,1],[9,10,-1]]);
  assert.deepEqual(audit([grid],[nearCorner]),{...clear,body:['grid']});
  assert.deepEqual(audit([nearCorner],[grid]),{...clear,body:['corner']});
});

test('generic triangle cuts agree with the independent separating-axis test',()=>{
  let seed=47, hits=0;
  function random(){ seed=(Math.imul(seed,1664525)+1013904223)>>>0; return seed/2**32; }
  const draw=()=>Array.from({length:3},()=>[random(),random(),random()]);
  for(let i=0;i<1000;i++){
    const a=draw(), b=draw(), expected=triangleContact(a,b)==='crossing';
    hits+=Number(expected);
    assert.equal(audit([tri('A',a)],[tri('B',b)]).body.length>0,expected,'case '+i);
  }
  assert.ok(hits>100 && hits<900);
});
