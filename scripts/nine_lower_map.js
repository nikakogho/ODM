// Cell coordinates are in units of one twelfth of the nominal cube edge.
const dims=[48,24,24],half=[.5,.5,.5],axes=[0,1,2];
function visit(lo,hi,action){
  for(let z=Math.max(0,Math.floor(lo[2]));z<24&&z<hi[2];z++)
   for(let y=Math.max(0,Math.floor(lo[1]));y<24&&y<hi[1];y++)
    for(let x=Math.max(0,Math.floor(lo[0]));x<48&&x<hi[0];x++)
     action(x+48*(y+24*z),x,y,z);
}
function mark(v,frame,n,surface,uncertain,ends){
  const pts=[],low=[Infinity,Infinity,Infinity],high=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<v.positions.length;i+=3){
    const pt=axes.map(k=>(v.positions[i+k]-frame.center[k])/frame.step);
    for(const k of axes){low[k]=Math.min(low[k],pt[k]);high[k]=Math.max(high[k],pt[k]);}
    pts.push(pt);
  }
  if(axes.some(k=>high[k]<=0||low[k]>=dims[k]))return;
  function tri(i,j,l){
    const a=pts[i],b=pts[j],c=pts[l];
    const lo=axes.map(k=>Math.min(a[k],b[k],c[k]));
    const hi=axes.map(k=>Math.max(a[k],b[k],c[k]));
    if(axes.some(k=>hi[k]<=0||lo[k]>=dims[k]))return;
    visit(lo,hi,(idx,x,y,z)=>{
      if(surface.has(idx))return;
      const local=p=>[p[0]-x-.5,p[1]-y-.5,p[2]-z-.5];
      if(carried.enters([local(a),local(b),local(c)],half))surface.add(idx);
    });
  }
  for(let i=0;i<v.indices.length;i+=3)tri(v.indices[i],v.indices[i+1],v.indices[i+2]);
  if(n){
    surface=ends;
    if(pts.length%n||v.indices.length!==6*(pts.length-n))throw Error('Unexpected tube');
    for(const j of [0,pts.length-n])for(let i=1;i<n-1;i++)tri(j,j+i,j+i+1);
    visit(low,high,(idx,x,y,z)=>{
      const lo=[x,y,z];
      if(axes.every(k=>low[k]<=lo[k]+1e-7&&high[k]>=lo[k]+1-1e-7))uncertain.add(idx);
    });
  }
}
const sorted=a=>[...a].sort((x,y)=>x-y);
function evaluate(p){
  const mm=p.stature/640,kits=boxes.place(layout,boxes.setting(p)+10);
  const out={shape:p.id,byMesh:{}};
  const step=tests.stepMm/mm,h=[24*step,12*step,12*step];
  const a=[[1,0,0],[0,1,0],[0,0,1]],pivot=m.shape(p,m.standing()).spine.o;
  const domain={axes:a,center:m.add(pivot,m.mul(tests.originMm,1/mm)),half:h};
  const frame={axes:a,center:m.sub(domain.center,h),step};
  for(const n of [28,56]){
    const w=curve.reference(p,n),ref=belt.reference(p,n);
    const body=new Set(),ends=new Set(),harness=new Set(),uncertain=new Set(),gear=new Set();
    const union=()=>new Set([...body,...ends,...harness,...uncertain,...gear]);
    let before;
    turns.forEach((pose,index)=>{
      const q=pose||m.standing(),g=m.shape(p,q);
      if(m.len(m.sub(g.spine.o,pivot))>1e-8)throw Error('Pivot moved');
      const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
      const {after:s,error}=together.variants(scene,g,ref);
      if(error>1e-8)throw Error('Changed joins');
      const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
      const existing=divided.boxes(p,q,kits);
      if(existing.length!==9)throw Error('Gear count');
      for(const v of s.body)mark(v,frame,n,body,uncertain,ends);
      for(const v of [...fixed,...s.zones.filter(bands.primary)])mark(v,frame,0,harness);
      for(const v of existing)if(overlap(domain,v)){
        const mid=carried.local(frame,v.center).map(x=>x/step);
        const radius=axes.map(k=>v.axes.reduce((sum,u,j)=>sum+Math.abs(u[k])*v.half[j],0)/step);
        visit(m.sub(mid,radius),m.add(mid,radius),(idx,x,y,z)=>{
          if(!gear.has(idx)&&overlap({axes:a,center:m.add(frame.center,m.mul([x+.5,y+.5,z+.5],step)),
                                   half:m.mul(half,step)},v))gear.add(idx);
        });
      }
      if(index===729)before=sorted(union());
    });
    out.byMesh[n]={openTube:sorted(body),body:sorted(new Set([...body,...ends])),
      harness:sorted(harness),gear:sorted(gear),first730:before,blocked:sorted(union())};
  }
  return out;
}
process.stdout.write(JSON.stringify(evaluate(tasks[0])));
