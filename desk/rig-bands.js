// Follow-up to the panel-only comparison. One common deformation field for
// the torso bands and adjoining surfaces, including the ends where they meet.
const rigBands=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const r=typeof module==='undefined'?rigPanels:require('./rig-panels');
  const audit=typeof module==='undefined'?rigAudit.audit:require('../scripts/rig_audit').audit;
  const combined=Object.freeze({drop:.25,matchGap:true,taper:'dip'});
  const primary=z=>!/(inset|centre|accent)/.test(z.name);
  function outward(g){
    const rings=m.trunk(g),{x,y,z,o,point}=g.spine;
    return v=>{
      const a=m.sub(v,o),h=m.dot(a,y);
      if(h< -15||h>g.H+22)return v;
      const base=Math.max(h,0),j=rings.findIndex(row=>row[0]>base);
      if(j<1)return v;
      const l=rings[j-1],u=rings[j],t=(base-l[0])/(u[0]-l[0]);
      const radius=k=>l[k]+t*(u[k]-l[k])+2;
      const b=m.dot(a,x),c=m.dot(a,z),q=Math.hypot(b/radius(1),c/radius(2));
      if(q>=1||q<1e-9)return v;
      const fade=Math.min(1,(h+15)/10,(g.H+22-h)/10);
      const k=1+fade*(1/q-1);
      return point(k*b,h,k*c);
    };
  }
  // Pull in the outer sides only, then apply the usual trunk contour.
  // Leave the front and back arcs where the connecting panels end unchanged.
  function chestSide(v,g,shape='taper',angle){
    const x=m.dot(m.sub(v,g.spine.o),g.spine.x);
    const t=m.clamp((Math.abs(x)/(g.A+7)-.8)/.2);
    const narrow=m.sub(v,m.mul(g.spine.x,Math.sign(x)*4*t*t*(3-2*t)));
    if(shape==='taper')return narrow;
    // The normalised angle is shared across all four rows, including the rims.
    const q=m.clamp((Math.abs(Math.sin(angle))-.8)/.2);
    const h=m.dot(m.sub(v,g.spine.o),g.spine.y)-g.H;
    const weight=shape==='dip'?1:(h+10.5)/21;
    return m.sub(narrow,m.mul(g.spine.y,5.25*q*q*(3-2*q)*weight));
  }
  function deform(scene,g,taper=false){
    if(![false,true,'dip','trim'].includes(taper))throw Error('Unknown chest shape');
    const update=outward(g);
    let drift=0;
    function move(mesh){
      if(/thigh|hip|yoke|^[LR] inset/.test(mesh.name))return mesh;
      const side=taper&&/^Chest( inset)?$/.test(mesh.name);
      const p=mesh.positions.slice(),ring=p.length/12;
      for(let i=0;i<p.length;i+=3){
        const v=p.slice(i,i+3);
        const u=update(side?chestSide(v,g,taper===true?'taper':taper,2*Math.PI*(i/3%ring)/ring):v);
        if(mesh.group==='Transition'&&(i<15||i>=p.length-15))drift=Math.max(drift,m.len(m.sub(v,u)));
        for(let j=0;j<3;j++)p[i+j]=u[j];
      }
      return {...mesh,positions:p};
    }
    return {body:scene.body,zones:scene.zones.map(move),panels:scene.panels.map(move),drift};
  }
  function reference(p,ratio=1.2,drop=0,matchGap=false){
    const neutral=m.standing(),base=r.simulate(p,neutral,'wrap',{iterations:12,ratio,drop,matchGap});
    const {panels}=deform(base,m.shape(p,neutral,ratio));
    return panels.map(({positions:v})=>r.lengths(Array.from({length:9},(_,j)=>
      Array.from({length:5},(_,i)=>v.slice(15*j+3*i,15*j+3*i+3)))));
  }
  function simulate(p,q,options={},ref=reference(p,options.ratio,options.drop,options.matchGap)){
    const base=r.simulate(p,q,'wrap',{iterations:12,...options});
    const scene=deform(base,m.shape(p,q,options.ratio),options.taper);
    scene.scores=scene.panels.map((part,i)=>{
      const score=r.stats(part.positions,ref[i]);
      part.score=score;
      return {name:part.name,...score};
    });
    return scene;
  }
  function shoulders(scene,g,direction){
    // Retain width and chest endpoints. Move the arch along the shoulder line.
    const zones=scene.zones.map(mesh=>{
      if(!/^[LR] (inset|yoke)$/.test(mesh.name))return mesh;
      const p=mesh.positions,rows=p.length/9;
      const positions=p.map((v,i)=>{
        const row=Math.floor(i/9);
        if(row===0||row===rows-1)return v;
        const offset=(mesh.name[0]==='L'?-1:1)*g.S*.1*direction;
        return v+g.spine.x[i%3]*offset*Math.sin(Math.PI*row/(rows-1));
      });
      return {...mesh,positions};
    });
    return {...scene,zones};
  }
  function inspect(scene){
    const zones=scene.zones.filter(primary);
    const panels=audit(scene.panels,scene.body);
    const bands=audit(zones,scene.body);
    const thighs=zones.filter(z=>z.name.endsWith('thigh band'));
    return {panels,bands,opposite:audit([thighs[0]],[thighs[1]]).body.length>0};
  }
  return {simulate,inspect,reference,combined,primary,shoulders,deform,chestSide};
})();
if(typeof module!=='undefined')module.exports=rigBands;
