// Joined drawing and both rows of boxes in the same hinge frame.
function run(p){
  const mm=p.stature/640,pivot=[0,57,0],kits=boxes.place(layout,boxes.setting(p)+10);
  const pair=tests.pair.map(v=>({center:m.add(pivot,m.mul(v.centerMm,1/mm)),
                                 half:m.mul(v.halfMm,1/mm),axes:[m.X,m.Y,m.Z]}));
  if(pair.length!==2||overlap(...pair))throw Error('Changed box pair');
  const refs=[28,56].map(n=>({n,w:curve.reference(p,n),ref:belt.reference(p,n),
                              row:{mesh:n,counts:{},broad:{}}}));
  const out={shape:p.id,tested:0,gearChecks:0,rows:refs.map(v=>v.row),events:[]};
  for(const [index,pose] of turns.entries()){
    const q=pose||m.standing(),g=m.shape(p,q),gear=[];
    if(m.len(m.sub(g.spine.o,pivot))>1e-8)throw Error('Moved hinge');
    const existing=divided.boxes(p,q,kits);
    if(existing.length!==9)throw Error('Lost equipment');
    for(const [side,b] of pair.entries())for(const item of existing){
      out.gearChecks++;
      if(overlap(b,item))gear.push('LR'[side]+' / gear '+item.index);
    }
    const [coarse,fine]=refs.map(({n,w,ref,row})=>{
      const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
      const {after:s,error}=together.variants(scene,g,ref);
      if(error>1e-8)throw Error('Broken joins');
      const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
      const hits={},caps=[],possible=[];
      function inspect(v,body){
        const pt=v.positions,name=v.name;
        let x0=Infinity,y0=Infinity,z0=Infinity,x1=-Infinity,y1=-Infinity,z1=-Infinity;
        for(let i=0;i<pt.length;i+=3){
          x0=Math.min(x0,pt[i]);x1=Math.max(x1,pt[i]);
          y0=Math.min(y0,pt[i+1]);y1=Math.max(y1,pt[i+1]);
          z0=Math.min(z0,pt[i+2]);z1=Math.max(z1,pt[i+2]);
        }
        if(!Number.isFinite(x0+x1+y0+y1+z0+z1))throw Error('Invalid surface');
        row.counts[name]=(row.counts[name]||0)+2;
        for(const [side,b] of pair.entries()){
          if(x1<b.center[0]-b.half[0]||x0>b.center[0]+b.half[0]||
             y1<b.center[1]-b.half[1]||y0>b.center[1]+b.half[1]||
             z1<b.center[2]-b.half[2]||z0>b.center[2]+b.half[2])continue;
          row.broad[name]=(row.broad[name]||0)+1;
          const label='LR'[side]+' / '+name;
          if(body){
            const r=tube(b,v,n);
            if(r.possible)possible.push(label);
            if(!r.surface)continue;
            if(!carried.crosses(b,v)){caps.push(label);continue;}
          }else if(!carried.crosses(b,v))continue;
          let lo=0,hi=Math.min(...b.half);
          for(let j=0;j<28;j++){
            const cut=(lo+hi)/2;
            if(carried.crosses({...b,half:b.half.map(x=>x-cut)},v))lo=cut;
            else hi=cut;
          }
          hits[label]=Math.floor(lo*mm*1e6)/1e6;
        }
      }
      for(const part of s.body)inspect(part,true);
      for(const part of [...fixed,...s.zones.filter(bands.primary)])inspect(part,false);
      return {hits,caps,possible};
    });
    out.tested++;
    const common=Object.keys(coarse.hits).filter(k=>coarse.hits[k]>0&&fine.hits[k]>0);
    if(gear.length||[coarse,fine].some(v=>Object.keys(v.hits).length||v.caps.length||v.possible.length))
      out.events.push({index,common,gear,coarse,fine});
    if(common.length||gear.length)break;
  }
  return out;
}
process.stdout.write(JSON.stringify(run(tasks[0])));
