// Pelvis-relative whole boxes against the original body surfaces and tube ends.
function scan(p,q,n){
  const g=m.shape(p,q),mm=p.stature/640;
  const boxes=tests.pair.map(v=>({center:m.add(g.spine.o,m.mul(v.centerMm,1/mm)),
                          half:m.mul(v.halfMm,1/mm),axes:[m.X,m.Y,m.Z]}));
  const contacts={},possible=[];
  for(const part of m.figure(g,n,.5,true).body){
    const pt=part.positions;
    let x0=Infinity,y0=Infinity,z0=Infinity,x1=-Infinity,y1=-Infinity,z1=-Infinity;
    for(let i=0;i<pt.length;i+=3){
      const x=pt[i],y=pt[i+1],z=pt[i+2];
      x0=Math.min(x0,x);x1=Math.max(x1,x);
      y0=Math.min(y0,y);y1=Math.max(y1,y);
      z0=Math.min(z0,z);z1=Math.max(z1,z);
    }
    for(const [j,b] of boxes.entries()){
      if(x1<=b.center[0]-b.half[0]||x0>=b.center[0]+b.half[0]||
         y1<=b.center[1]-b.half[1]||y0>=b.center[1]+b.half[1]||
         z1<=b.center[2]-b.half[2]||z0>=b.center[2]+b.half[2])continue;
      const name=(j?'R / ':'L / ')+part.name;
      const r=tube(b,part,n);
      if(r.possible)possible.push(name);
      if(!r.surface)continue;
      if(!carried.crosses(b,part)){contacts[name]={capOnly:true};continue;}
      // Positive witness by clipping against a strictly smaller box.
      let low=0,high=Math.min(...b.half);
      for(let pass=0;pass<24;pass++){
        const cut=(low+high)/2;
        if(carried.crosses({...b,half:b.half.map(x=>x-cut)},part))low=cut;
        else high=cut;
      }
      contacts[name]={shrinkMm:Math.floor(low*mm*1e6)/1e6};
    }
  }
  return {contacts,possible};
}
function run(){
  const events=[];
  for(const [index,q] of turns.entries())for(const p of tasks){
    const coarse=scan(p,q,28),fine=scan(p,q,56);
    const labels=new Set([...Object.keys(coarse.contacts),...Object.keys(fine.contacts)]);
    if(!labels.size&&!coarse.possible.length&&!fine.possible.length)continue;
    const common=[...labels].filter(k=>coarse.contacts[k]?.shrinkMm>0&&fine.contacts[k]?.shrinkMm>0);
    events.push({shape:p.id,index,common,coarse,fine});
    if(common.length)return {events,complete:false};
  }
  return {events,complete:true};
}
process.stdout.write(JSON.stringify(run()));
