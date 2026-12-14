// Separate collisions in the mannequin itself from those involving the thigh bands.
const legAudit=(()=>{
  const {audit}=typeof module==='undefined'?rigAudit:require('../scripts/rig_audit');
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  function stance(degrees){
    const q=m.standing();
    if(degrees===0)return q;
    for(const [side,sign] of [['left',-1],['right',1]]){
      const [x,y]=q[side].upperLeg;
      const angle=Math.atan2(sign*x,-y)+degrees*Math.PI/180;
      q[side].upperLeg=[sign*Math.sin(angle),-Math.cos(angle),0];
    }
    return q;
  }
  function bounds(mesh){
    const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
    for(let i=0;i<mesh.positions.length;i++){
      const k=i%3,v=mesh.positions[i];
      if(v<lo[k])lo[k]=v;
      if(v>hi[k])hi[k]=v;
    }
    return {lo,hi,mesh};
  }
  function crosses(a,b){
    if(!a||!b)throw Error('Missing surface');
    if(a.lo.some((x,k)=>x>b.hi[k]+1e-7||b.lo[k]>a.hi[k]+1e-7))return false;
    return audit([a.mesh],[b.mesh]).body.length!==0;
  }
  function inspect(scene){
    const body=scene.body.map(bounds);
    const side=s=>body.find(v=>v.mesh.name===s+' thigh');
    const band=s=>bounds(scene.zones.find(v=>v.name===s+' thigh band'));
    const l=band('L'),r=band('R');
    const hits=a=>body.filter(b=>crosses(a,b)).map(v=>v.mesh.name);
    return {thighs:crosses(side('L'),side('R')),bands:crosses(l,r),left:hits(l),right:hits(r)};
  }
  function describe({left,right,bands,thighs}){
    const sentences=[];
    const label=s=>s.replace(/^L /,'left ').replace(/^R /,'right ').toLowerCase();
    for(const [side,hits] of [['Left',left],['Right',right]]){
      if(hits.length)sentences.push(side+' thigh band crosses the '+hits.map(label).join(' and the ')+'.');
    }
    if(bands)sentences.push('The two thigh bands cross each other.');
    if(sentences.length)sentences.push(thighs?'The model’s thighs also cross.':'The model’s thighs do not cross each other.');
    return sentences.join(' ');
  }
  return {inspect,describe,stance};
})();
if(typeof module!=='undefined')module.exports=legAudit;
