const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {encode}=require('./fit-glb.js');

const triangle={
  name:'Panel é',group:'Outer',color:'#0a80ff',
  positions:[-500,0,0, 750,0,0, 0,1200,0],
  normals:[0,0,1, 0,0,2, 0,0,1],indices:[0,1,2]
};

// Independent little-endian reader. No glTF libraries or browser dependencies.
function inspect(bytes){
  assert.ok(bytes instanceof Uint8Array);
  const b=Buffer.from(bytes);
  assert.equal(b.toString('ascii',0,4),'glTF');
  assert.equal(b.readUInt32LE(4),2);
  assert.equal(b.readUInt32LE(8),b.length);
  const split=20+b.readUInt32LE(12);
  assert.equal(split%4,0);
  assert.equal(b.toString('ascii',16,20),'JSON');
  const text=b.toString('utf8',20,split);
  assert.match(text,/\} {0,3}$/);
  const doc=JSON.parse(text);
  assert.equal(doc.asset.version,'2.0');
  assert.equal(doc.asset.extras.notice,'Unoccupied visual fit study only. Not for fabrication or lifting.');
  assert.equal(b.toString('ascii',split+4,split+8),'BIN\0');
  const bin=b.subarray(split+8);
  assert.equal(b.readUInt32LE(split),bin.length);
  assert.equal(bin.length%4,0);
  assert.deepEqual(doc.buffers,[{byteLength:bin.length}]);
  let end=0;
  for(const v of doc.bufferViews){
    assert.equal(v.buffer,0);
    assert.equal(v.byteOffset%4,0);
    assert.ok(v.byteOffset>=end && v.byteOffset-end<4);
    assert.ok(bin.subarray(end,v.byteOffset).every(x=>x===0));
    end=v.byteOffset+v.byteLength;
    assert.ok(end<=bin.length);
  }
  assert.ok(bin.length-end<4 && bin.subarray(end).every(x=>x===0));
  const read=id=>{
    const a=doc.accessors[id],v=doc.bufferViews[a.bufferView];
    const [bytes,fn]=({5123:[2,'readUInt16LE'],5125:[4,'readUInt32LE'],5126:[4,'readFloatLE']})[a.componentType];
    const width=a.type==='VEC3'?3:1;
    assert.equal(v.target,width===3?34962:34963);
    assert.equal(a.count*width*bytes,v.byteLength);
    const data=Array.from({length:a.count*width},(_,i)=>bin[fn](v.byteOffset+i*bytes));
    const min=Array(width).fill(Infinity),max=Array(width).fill(-Infinity);
    data.forEach((x,i)=>{
      min[i%width]=Math.min(min[i%width],x);
      max[i%width]=Math.max(max[i%width],x);
    });
    assert.deepEqual(a.min,min);
    assert.deepEqual(a.max,max);
    return data;
  };
  return {doc,read};
}

test('round trip in metres preserves winding, Y-up axes, names and unit normals',()=>{
  const {doc,read}=inspect(encode([triangle]));
  assert.equal(doc.meshes[0].name,triangle.name);
  const p=doc.meshes[0].primitives[0];
  assert.equal(p.mode,4);
  assert.deepEqual(read(p.attributes.POSITION),[-.5,0,0,.75,0,0,0,Math.fround(1.2),0]);
  assert.deepEqual(read(p.attributes.NORMAL),[0,0,1,0,0,1,0,0,1]);
  assert.deepEqual(read(p.indices),[0,1,2]);
  assert.equal(doc.accessors[p.indices].componentType,5123);
});

test('multiple groups preserve mesh order and reuse linear double-sided materials',()=>{
  const {doc,read}=inspect(encode([triangle,{...triangle,name:'Inside',group:'Inside',color:'#ffffff'},
                                  {...triangle,name:'Panel 右',color:'#0A80FF'}]));
  const roots=doc.scenes[doc.scene].nodes.map(i=>doc.nodes[i]);
  assert.deepEqual(roots.map(n=>n.name),['Outer','Inside']);
  assert.deepEqual(roots.map(n=>n.children.map(i=>doc.nodes[i].mesh)),[[0,2],[1]]);
  assert.equal(doc.nodes[roots[0].children[1]].name,'Panel 右');
  assert.deepEqual(doc.meshes.map(m=>m.primitives[0].material),[0,1,0]);
  assert.ok(doc.materials.every(m=>m.doubleSided && m.pbrMetallicRoughness.metallicFactor===0));
  const [r,g,b,a]=doc.materials[0].pbrMetallicRoughness.baseColorFactor;
  assert.ok(Math.abs(r-.003035269835488375)<1e-12);
  assert.ok(Math.abs(g-.21586050011389926)<1e-12);
  assert.deepEqual([b,a],[1,1]);
  doc.accessors.forEach((_,id)=>read(id));
});

test('large typed input uses 32 bit indices when 65535 would be a restart marker',()=>{
  const positions=new Float32Array(65536*3),normals=new Float32Array(positions.length);
  positions[3]=1;
  positions[positions.length-2]=1;
  for(let i=2;i<normals.length;i+=3) normals[i]=1;
  const indices=new Uint32Array([0,1,65535]);
  const {doc,read}=inspect(encode([{...triangle,positions,normals,indices}]));
  const p=doc.meshes[0].primitives[0];
  assert.equal(doc.accessors[p.indices].componentType,5125);
  assert.deepEqual(read(p.indices),[0,1,65535]);
  assert.equal(read(p.attributes.POSITION)[3],Math.fround(.001));
  assert.equal(positions[3],1);
});

test('reject invalid geometry, non-finite floats, zero normals and bad colors',()=>{
  assert.throws(()=>encode([]));
  for(const patch of [{color:'fff'},{group:3},{positions:[]},{normals:[1,0,0]},
    {indices:[0,1,2,2]},{indices:[0,1,-1]},{indices:[0,.2,2]},{indices:[0,1,3]},
    {normals:Array(9).fill(0)},...([Infinity,NaN,1e90].map(x=>({positions:Array(9).fill(x)})))])
    assert.throws(()=>encode([{...triangle,...patch}]));
});

test('classic browser script and CommonJS return the same bytes',()=>{
  const context=vm.createContext({TextEncoder,parts:[triangle]});
  vm.runInContext(fs.readFileSync(require.resolve('./fit-glb.js'),'utf8'),context);
  const bytes=vm.runInContext('fitGLB.encode(parts)',context);
  assert.deepEqual(Buffer.from(bytes),Buffer.from(encode([triangle])));
});
