// Same camera and zoom in all three illustrations. Pose, harness and build stay paired.
const handView=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const h=typeof module==='undefined'?handMotion:require('./hand');
  const {audit}=typeof module==='undefined'?rigAudit:require('../scripts/rig_audit');
  const labels=['Original','Hand turns','Wrist centre'];
  function compare(profile,pose,directions,arms,index){
    const q=index===2?h.centered(pose,arms):pose;
    const g=m.shape(profile,q);
    let scene=b.shoulders(b.simulate(profile,q),g,-1);
    if(index===1)scene=h.apply(scene,g,directions);
    const palm=scene.body.filter(t=>h.distal(t)&&t.name.startsWith('L'));
    const torso=scene.body.filter(t=>t.name==='Trunk');
    const yoke=scene.zones.filter(t=>t.name==='L yoke');
    const trunkHit=!!audit(palm,torso).body.length,strapHit=!!audit(yoke,palm).body.length;
    const parts=[];
    const center=m.add(g.sides[0].arm.o,[22,0,35]);
    for(const part of [...scene.body,...scene.zones,...scene.panels]){
      const color=palm.includes(part)?'#fa9525':strapHit&&yoke.includes(part)?'#de3026':part.color;
      const positions=part.positions.map((v,i)=>(i%3===1?162:0)+3.1*(v-center[i%3]));
      const mesh=m.normals({...part,color,positions});
      parts.push(mesh);
      if(part.group==='Transition'||/yoke|inset/.test(part.name))
        parts.push({...mesh,indices:mesh.indices.slice().reverse(),normals:mesh.normals.map(x=>-x)});
    }
    return {parts,trunkHit,strapHit};
  }
  function draw(root,profile,pose,data,yaw){
    const cards=root.querySelectorAll('[data-hand]');
    cards.forEach((card,i)=>{
      const ctx=card.querySelector('canvas').getContext('2d');
      const {width:w,height:t}=ctx.canvas;
      const {parts,trunkHit,strapHit}=compare(profile,pose,data['hand-replay'].directions[pose.id],
        data['wrist-replay'].arms[pose.id],i);
      ctx.putImageData(new ImageData(fitRender.draw(parts,w,t,yaw,.04),w,t),0,0);
      card.querySelector('span').textContent=trunkHit&&strapHit?'Both crossed':
        trunkHit?'Torso crossed':strapHit?'Strap crossed':'Neither crossed';
    });
  }
  return {compare,draw,labels};
})();
if(typeof module!=='undefined')module.exports=handView;
