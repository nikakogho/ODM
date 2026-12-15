// Whole equipment and primary surfaces only. Skip the exact test on separated bounds.
function run(p){
 const kits=boxes.place(layout,boxes.setting(p)+10),mm=p.stature/640;
 const pair=tests.pair.map(v=>({center:m.add([0,57,0],m.mul(v.centerMm,1/mm)),
                          half:m.mul(v.halfMm,1/mm),axes:[m.X,m.Y,m.Z]}));
 const gear={checks:0,events:[]};
 const refs=[28,56].map(n=>({n,w:curve.reference(p,n),ref:belt.reference(p,n),
                              result:{mesh:n,counts:{},broad:{},events:[]}}));
 for(const [i,q] of turns.entries()){
   const g=m.shape(p,q);
   if(m.len(m.sub(g.spine.o,[0,57,0]))>1e-8)throw Error('Pivot changed');
   const existing=divided.boxes(p,q,kits);
   if(existing.length!==9)throw Error('Gear changed');
   for(const item of existing)for(const [side,b] of pair.entries()){
     gear.checks++;
     if(overlap(b,item))gear.events.push([i,side,item.index]);
   }
   for(const {n,w,ref,result:r} of refs){
     const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
     const {after:s,error}=together.variants(scene,g,ref);
     if(error>1e-8)throw Error('Changed joins');
     const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
     for(const v of [...fixed,...s.zones.filter(bands.primary)]){
       const low=[Infinity,Infinity,Infinity],high=low.map(x=>-x);
       for(let j=0;j<v.positions.length;j++){
          const k=j%3;
          low[k]=Math.min(low[k],v.positions[j]);
          high[k]=Math.max(high[k],v.positions[j]);
       }
       for(const [side,b] of pair.entries()){
          r.counts[v.name]=(r.counts[v.name]||0)+1;
          if(b.center.some((x,k)=>x-b.half[k]>high[k]||x+b.half[k]<low[k]))continue;
          r.broad[v.name]=(r.broad[v.name]||0)+1;
          if(carried.crosses(b,v))r.events.push([i,side,v.name]);
       }
     }
   }
   if(i===99||i%1000===999)console.error(p.id,i+1,new Date().toISOString());
 }
 return {shape:p.id,gear,rows:refs.map(v=>v.result)};
}
process.stdout.write(JSON.stringify(tasks.map(run)));
