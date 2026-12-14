// Inert visual envelopes only. No mechanism, structural or material model.
const carried=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const bands=typeof module==='undefined'?rigBands:require('./rig-bands');
  const panels=typeof module==='undefined'?rigPanels:require('./rig-panels');
  const labels={pelvis:'Back · follows waist',trunk:'Back · follows torso',sides:'Both sides',off:'Harness only'};
  const axes=[0,1,2];
  const pelvis=m.frame([0,0,0],m.Y);
  function boxes(g,layout,size=1,gap=10){
    if(!Object.hasOwn(labels,layout)||!(size>0&&Number.isFinite(size)))throw Error('Unknown envelope');
    if(layout==='off')return [];
    // Two identical blocks per scenario. At standing the two rear drawings coincide.
    const w=26*size,h=41*size,d=17*size;
    return [-1,1].map(s=>{
      const rear=layout!=='sides',basis=layout==='trunk'?g.spine:pelvis;
      const offset=layout==='trunk'?0:g.h;
      const center=rear?basis.point(s*(w+2),offset+5,-Math.max(g.B,g.Q,g.D)-gap-d):
        basis.point(s*(Math.max(g.W,g.P)+gap+d),offset+5,-8);
      return {name:(s<0?'Left':'Right')+' pack',center,half:[w,h,d],
        axes:rear?[basis.x,basis.y,basis.z]:[basis.z,basis.y,m.mul(basis.x,-1)]};
    });
  }
  function world(b,v){
    return b.axes.reduce((p,axis,i)=>m.add(p,m.mul(axis,v[i])),b.center);
  }
  function local(b,v){
    const delta=m.sub(v,b.center);
    return b.axes.map(axis=>m.dot(delta,axis));
  }
  function meshes(box,hit=false){
    const parts=[];
    // Split faces for flat normals. Coloured stripes stay inside the envelope.
    for(const k of axes)for(const sign of [-1,1]){
      const a=(k+1)%3,c=(k+2)%3;
      const cuts=k===1?[-1,1]:[-1,-.82,-.72,.72,.82,1];
      for(let j=1;j<cuts.length;j++){
        const v=(i,t)=>{
          const p=[0,0,0];
          p[k]=sign*box.half[k];p[a]=i*box.half[a];p[c]=t*box.half[c];
          return world(box,p);
        };
        const start=cuts[j-1],end=cuts[j];
        const row=t=>k===0?[v(start,t),v(end,t)]:[v(-1,t),v(1,t)];
        const rows=k===0?[row(-1),row(1)]:[row(start),row(end)];
        if(sign<0)rows.reverse();
        const color=hit?'#e63924':j===2||j===4?'#ffc474':j===3?'#226f84':'#173e54';
        parts.push(m.surface(box.name,'Equipment',color,rows));
      }
    }
    return parts;
  }
  // Clip the triangle against every box half-space. An interior patch counts
  // even when a triangle or entire drawn surface lies inside the block.
  function enters(triangle,half){
    let points=triangle;
    for(const k of axes)for(const sign of [-1,1]){
      const limit=half[k]-1e-7;
      let prev=points.at(-1),a=sign*prev[k]-limit;
      const out=[];
      for(const v of points){
        const b=sign*v[k]-limit;
        if((a<0)!==(b<0))out.push(m.mix(prev,v,a/(a-b)));
        if(b<0)out.push(v);
        prev=v;a=b;
      }
      if(!out.length)return false;
      points=out;
    }
    return true;
  }
  function crosses(box,mesh){
    const p=mesh.positions,indices=mesh.indices,verts=[],masks=[];
    let all=63;
    for(let i=0;i<p.length;i+=3){
      const v=local(box,[p[i],p[i+1],p[i+2]]);
      let code=0;
      for(let k=0;k<3;k++){
        const r=box.half[k]-1e-7;
        if(v[k]>=r)code|=1<<(2*k);
        if(v[k]<=-r)code|=2<<(2*k);
      }
      if(!code)return true;
      verts.push(v);masks.push(code);all&=code;
    }
    if(all)return false;
    for(let i=0;i<indices.length;i+=3){
      const a=indices[i],b=indices[i+1],c=indices[i+2];
      if(masks[a]&masks[b]&masks[c])continue;
      if(enters([verts[a],verts[b],verts[c]],box.half))return true;
    }
    return false;
  }
  function inspect(scene,g,layout,size=1,gap=10,rise=0,direction=m.Y){
    const harness=[...scene.panels,...scene.zones.filter(bands.primary)];
    const volumes=boxes(g,layout,size,gap);
    if(layout!=='trunk')for(const box of volumes)box.center=m.add(box.center,m.mul(direction,rise*36));
    return volumes.map(box=>({
      box,body:scene.body.filter(p=>crosses(box,p)).map(p=>p.name),
      harness:harness.filter(p=>crosses(box,p)).map(p=>p.name)
    }));
  }
  // Imposed translation in fractions of the drawn waist band height. The
  // chest and thigh ends remain fixed. No assumption about friction or load.
  function shifted(scene,reference,rise,direction=m.Y){
    if(!rise)return scene;
    const move=(part,weight)=>{
      const positions=part.positions.map((v,i)=>v+direction[i%3]*36*rise*weight(Math.floor(i/15)/8));
      return {...part,positions};
    };
    const zones=scene.zones.map(z=>z.name.startsWith('Waist')?move(z,()=>1):z);
    const parts=scene.panels.map(p=>move(p,t=>p.family==='upper'?1-t:t));
    const scores=parts.map((p,i)=>{
      const score=panels.stats(p.positions,reference[i]);
      p.score=score;
      return {...score,name:p.name};
    });
    return {...scene,zones,panels:parts,scores};
  }
  return {inspect,boxes,world,local,meshes,labels,enters,crosses,shifted};
})();
if(typeof module!=='undefined')module.exports=carried;
