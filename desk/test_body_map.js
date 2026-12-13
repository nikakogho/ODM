const {test}=require('node:test');
const assert=require('node:assert/strict');
const {scene,regions}=require('./body-map');
const {draw}=require('./fit-render');

test('mannequin includes upper body, pelvis and both legs without using the vest model',()=>{
  const parts=scene();
  assert.deepEqual(new Set(parts.map(p=>p.group)),new Set(['Mannequin',...regions]));
  assert.equal(new Set(parts.map(p=>p.name)).size,parts.length);
  for(const side of ['L','R'])for(const label of ['shoulder zone','pelvis zone','thigh zone','foot']){
    assert.ok(parts.some(p=>p.name===side+' '+label));
  }
  for(const part of parts){
    assert.ok(part.positions.every(Number.isFinite));
    assert.equal(part.positions.length,part.normals.length);
    assert.ok(part.indices.every(i=>i>=0&&i<part.positions.length/3));
    for(let i=0;i<part.normals.length;i+=3)
      assert.ok(Math.abs(1-Math.hypot(...part.normals.slice(i,i+3)))<1e-6);
  }
});
test('head and feet are in frame in all views, including mobile',()=>{
  for(const [w,h] of [[285,330],[520,445]])for(const angle of [Math.PI,Math.PI/2,0,Math.PI-.38]){
    const px=draw(scene(),w,h,angle,.045);
    const rows=new Set();
    for(let q=0;q<w*h;q++)if(px[4*q+3]){
      assert.ok(q%w>1&&q%w<w-2);
      rows.add(Math.floor(q/w));
    }
    assert.ok(Math.min(...rows)>1&&Math.max(...rows)<h-2);
    assert.ok(rows.size>.75*h);
  }
});
