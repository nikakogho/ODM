// Evaluate all presets against the same surface geometry before changing pose.
function run(p){
  const mm=p.stature/640,pivot=[0,57,0],plane=boxes.setting(p)+10,kits=boxes.place(layout,plane);
  const choices=Object.entries(tests).map(([name,pair])=>{
    const items=pair.map(v=>({center:m.add(pivot,m.mul(v.centerMm,1/mm)),
                              half:m.mul(v.halfMm,1/mm),axes:[m.X,m.Y,m.Z]}));
    if(items.length!==2||overlap(...items))throw Error('Changed pair');
    return {name,items,events:[]};
  });
  const refs=[28,56].map(n=>({n,w:curve.reference(p,n),ref:belt.reference(p,n)}));
  turns.forEach((pose,index)=>{
    const q=pose||m.standing(),g=m.shape(p,q),gear=divided.boxes(p,q,kits);
    if(gear.length!==9||m.len(m.sub(g.spine.o,pivot))>1e-8)throw Error('Changed gear or hinge');
    for(const choice of choices)for(const [side,b] of choice.items.entries())
      for(const part of gear)if(overlap(b,part))
        choice.events.push([index,0,'LR'[side],'gear',part.index]);
    for(const {n,w,ref} of refs){
      const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
      const {after:s,error}=together.variants(scene,g,ref);
      if(error>1e-8)throw Error('Broken joins');
      const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
      const harness=[...fixed,...s.zones.filter(bands.primary)];
      for(const [kind,parts] of [['harness',harness],['body',s.body]])for(const v of parts){
        const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
        for(let j=0;j<v.positions.length;j++){
          const k=j%3,t=v.positions[j];
          lo[k]=Math.min(lo[k],t);hi[k]=Math.max(hi[k],t);
        }
        if(!lo.concat(hi).every(Number.isFinite))throw Error('Invalid surface');
        for(const choice of choices)for(const [side,b] of choice.items.entries()){
          if(b.center.some((x,k)=>x-b.half[k]>hi[k]||x+b.half[k]<lo[k]))continue;
          const record=category=>choice.events.push([index,n,'LR'[side],category,v.name]);
          if(kind==='body'){
            const result=tube(b,v,n);
            if(result.surface)record(carried.crosses(b,v)?'body':'cap');
            else if(result.possible)record('unresolved');
          }else if(carried.crosses(b,v))record('harness');
        }
      }
    }
  });
  return {stature:p.stature,plane,poses:turns.length,
          events:Object.fromEntries(choices.map(c=>[c.name,c.events]))};
}
process.stdout.write(JSON.stringify(tasks.map(run)));
