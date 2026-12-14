'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const crypto=require('node:crypto'),m=require('../desk/rig-model'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {surface,interior,buffer,stamp,size}=require('./flank_map');
const report=require('../project/flank-report'),view=require('../desk/divided-view');
const p=profiles.find(v=>v.id==='short');
function get(bits,i,j,k){
  const idx=(i*size[1]+j)*size[2]+k;
  return (bits[idx>>>3]>>>(idx&7))&1;
}
test('packed frame covers both sides with the original back and front limits',()=>{
  const bits=buffer();
  stamp(bits,-.1,-149.9,-419.9);
  stamp(bits,309.2,419.1,349.9);
  stamp(bits,-113.2,30.2,-222.5);
  stamp(bits,3,2,5);
  assert.equal(get(bits,0,0,0),1);
  assert.equal(get(bits,309,569,769),1);
  assert.equal(get(bits,113,180,197),1);
  assert.equal(get(bits,3,152,425),0);
});
test('standing solid and 17 surface drawings match the run',()=>{
  for(const n of [28,56]){
    const hash=v=>crypto.createHash('sha256').update(v).digest('hex');
    assert.equal(hash(surface(p,n,[m.standing(),...poses])),report.maps[n+'-selection']);
    const bits=interior(p,n);
    assert.equal(hash(bits),report.maps[n+'-interior']);
    assert.equal(get(bits,0,150,420),1);
    assert.equal(get(bits,305,180,420),0);
    // Independent rays through the standing triangle mesh. For regularly
    // spaced samples across height and depth, compare the fill to barycentric interpolation on the y,z plane.
    const q=m.standing(),o=m.shape(p,q).spine.o;
    const parts=front.scenes(p,q,n,front.reference(p,n),[13.5])['13.5'].body;
    const triangles=[];
    for(const part of parts.filter(t=>['Pelvis','Trunk','Neck','Head'].includes(t.name))){
      const v=part.positions,f=part.indices;
      const point=i=>m.mul(m.sub(v.slice(3*i,3*i+3),o),p.stature/640);
      for(let i=0;i<f.length;i+=3){
        const a=point(f[i]),b=m.sub(point(f[i+1]),a),c=m.sub(point(f[i+2]),a);
        const det=b[1]*c[2]-b[2]*c[1];
        if(Math.abs(det)>1e-10)triangles.push({a,b,c,det});
      }
    }
    for(let j=0;j<570;j+=13)for(let k=240;k<600;k+=9){
      let reach=0;
      for(const {a,b,c,det} of triangles){
        const y=j-149.5-a[1],z=k-419.5-a[2];
        const u=(y*c[2]-z*c[1])/det,v=(z*b[1]-y*b[2])/det;
        if(u>=0&&v>=0&&u+v<=1)reach=Math.max(reach,a[0]+u*b[0]+v*c[0]);
      }
      for(let i=0;i<310;i++)assert.equal(get(bits,i,j,k),Number(i+.5<reach-1e-5));
    }
  }
});
test('dashboard shows the wider option and does not claim success for smaller volumes',()=>{
  const s=report.cases.wide;
  const html=view.flank({'flank-report':{frames:report.motion,offset:-s.z[1],limits:s.limits}});
  for(const t of ['7,910','8.2 cm','7.0 cm','5%','60 kg'])assert.ok(html.includes(t));
});
