const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {forms}=require('../project/fit-forms.json');
const {minimax}=require('../work/waist-shape-v1/summary.json');
const model=require('./fit-model');
const {draw}=require('./fit-render');
const {encode}=require('./fit-glb');
const {baseline,reference:referenceMesh}=require('../scripts/export_fit');
const {report,audit}=require('../scripts/fit_intersections');
const reference=forms.find(f=>f.id==='D5');

test('angular views show the whole subject and occlude the far side',()=>{
  const parts=model.build(reference,model.select(reference,'independent',minimax.ratio));
  const w=376,h=420;
  const views=[0,.54,Math.PI/2,Math.PI].map(yaw=>{
    const px=draw(parts,w,h,yaw,.16);
    let n=0;
    for(let i=0;i<w*h;i++)if(px[4*i+3]){
      n++;
      assert.ok(i%w>2&&i%w<w-3&&i>=3*w&&i<(h-3)*w);
    }
    assert.ok(n>w*h*.22);
    return Buffer.from(px);
  });
  for(let i=1;i<views.length;i++)assert.ok(!Buffer.from(views[i]).equals(views[0]));
  const panel=(z,color)=>({positions:[-130,50,z,130,50,z,0,280,z],indices:[0,2,1],
    normals:[0,0,-1,0,0,-1,0,0,-1],color});
  const a=panel(-100,'#ff0000'),b=panel(100,'#00ff00');
  for(const parts of [[a,b],[b,a]]){
    const px=draw(parts,200,200,0,0);
    const centre=(200*100+100)*4;
    assert.ok(px[centre]>155&&px[centre+1]<30);
  }
});

test('ten base drawings and GLBs have matching closed geometry and consistent scale',()=>{
  for(const f of forms)for(const mode of ['linked','independent']){
    const s=model.select(f,mode,minimax.ratio);
    if(mode==='independent')assert.deepEqual(s,{width:f.waistWidth,depth:f.waistDepth,height:f.shoulderHeight});
    else{
      assert.ok(Math.abs(s.depth/s.width-minimax.ratio)<1e-10);
      assert.ok(Math.abs(s.width+s.depth-f.waistDepth-f.waistWidth)<1e-10);
    }
    const parts=model.build(f,s);
    assert.equal(parts.length,52);
    assert.equal(new Set(parts.map(p=>p.name)).size,52);
    assert.equal(parts.filter(p=>p.group==='Torso').length,3);
    const bytes=Buffer.from(encode(parts));
    const doc=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
    assert.equal(doc.meshes.length,parts.length);
    for(const [j,p] of parts.entries()){
      const xyz=doc.accessors[doc.meshes[j].primitives[0].attributes.POSITION];
      assert.equal(xyz.count,p.positions.length/3);
      for(let k=0;k<3;k++)assert.ok(Math.abs(xyz.max[k]*1000-Math.max(...p.positions.filter((_,i)=>i%3===k)))<.001);
      const edges=new Map();
      for(let i=0;i<p.indices.length;i+=3)for(let k=0;k<3;k++){
        const a=p.indices[i+k],b=p.indices[i+(k+1)%3],key=Math.min(a,b)*xyz.count+Math.max(a,b);
        assert.notEqual(a,b);
        const sign=Math.sign(b-a);
        if(edges.has(key)){assert.equal(edges.get(key),-sign);edges.set(key,0)}
        else edges.set(key,sign);
      }
      assert.ok([...edges.values()].every(x=>x===0));
    }
  }
});

test('both committed meshes match dashboard exports',()=>{
  assert.ok(fs.readFileSync(require.resolve('../concepts/fit-shell-v1.glb')).equals(baseline()));
  assert.ok(fs.readFileSync(require.resolve('../concepts/fit-shell-v2.glb')).equals(encode(referenceMesh(true))));
});

test('wider hips illustration demonstrates a waist crossing and a change of outline',()=>{
  const f={...reference,hipWidth:reference.waistWidth+80};
  const parts=model.build(f,model.select(f,'independent',minimax.ratio));
  const {apply}=require('./fit-flare');
  const {budget}=require('../work/fit-profile-v1/summary.json');
  assert.ok(audit(parts).contacts.some(c=>c.part==='Inner liner'));
  assert.ok(audit(apply(parts,5)).contacts.some(c=>c.part==='Inner liner'));
  assert.equal(audit(apply(parts,budget.k*80)).contactPairs,0);
});

test('surface results reproduce, including the three contact cases',()=>{
  const current=report();
  assert.deepEqual(current,require('../work/fit-shell-v1/summary.json'));
  const overlaps=current.cases.filter(row=>row.contactPairs);
  assert.deepEqual(overlaps.map(row=>row.id),['C6','D4','D5-wide']);
  assert.ok(overlaps.every(row=>row.mode==='linked'&&row.contacts.every(c=>c.part==='Inner liner'&&c.crossing>0)));
});

test('height and width adjustments can introduce surface contacts',()=>{
  const s=model.select(reference,'independent',minimax.ratio);
  for(const [key,group] of [['height','Shoulder yoke'],['width','Waist surround']]){
    const meshes=model.build(reference,{...s,[key]:s[key]-25});
    assert.ok(audit(meshes).contacts.some(c=>c.group===group));
  }
  assert.throws(()=>model.build(reference,{...s,height:NaN}),/dimensions/);
});
