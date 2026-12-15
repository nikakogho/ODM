// Cell coordinates are in units of one sixth of the nominal cube edge.
const dims=[16,12,8],half=[.5,.5,.5],axes=[0,1,2];
function visit(lo,hi,action){
  for(let z=Math.max(0,Math.floor(lo[2]));z<8&&z<hi[2];z++)
   for(let y=Math.max(0,Math.floor(lo[1]));y<12&&y<hi[1];y++)
    for(let x=Math.max(0,Math.floor(lo[0]));x<16&&x<hi[0];x++)
     action(x+16*(y+12*z),x,y,z);
}
function mark(v,frame,n,surface,uncertain){
  const pts=[],low=[Infinity,Infinity,Infinity],high=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<v.positions.length;i+=3){
    const pt=carried.local(frame,v.positions.slice(i,i+3)).map(a=>a/frame.step);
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
  for(const n of [28,56]){
    const w=curve.reference(p,n),ref=belt.reference(p,n);
    const body=new Set(),harnessHits=new Set(),uncertain=new Set(),equipment=new Set(),control=[];
    const all=()=>new Set([...body,...harnessHits,...uncertain,...equipment]);
    let original=null;
    turns.forEach((pose,index)=>{
      const q=pose||m.standing(),g=m.shape(p,q);
      const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
      const {after:s,error}=together.variants(scene,g,ref);
      if(error>1e-8)throw Error('Changed joins');
      const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
      const harness=[...fixed,...s.zones.filter(bands.primary)];
      const gear=divided.boxes(p,q,kits);
      if(gear.length!==9)throw Error('Gear count');
      const b=elevated(p,'front-compact',reserveL,q,'torso','chest'),step=b.half[0]/3;
      const frame={axes:b.axes,center:carried.world(b,[-8*step,-6*step,-3*step]),step};
      const domain={axes:b.axes,center:carried.world(b,[0,0,step]),half:[8*step,6*step,4*step]};
      if(!index)out.originMm=[0,g.H*mm,(Math.max(g.B,g.Q,g.D)+10)*mm];
      if(s.body.some(v=>carried.crosses(b,v))||harness.some(v=>carried.crosses(b,v))||
         gear.some(v=>overlap(b,v)))control.push(index);
      for(const v of s.body)mark(v,frame,n,body,uncertain);
      for(const v of harness)mark(v,frame,0,harnessHits,uncertain);
      for(const v of gear)if(overlap(domain,v)){
        visit([0,0,0],dims,(idx,x,y,z)=>{
          if(!equipment.has(idx)&&overlap({axes:b.axes,center:carried.world(frame,m.mul([x+.5,y+.5,z+.5],step)),
                                       half:m.mul(half,step)},v))equipment.add(idx);
        });
      }
      if(index===50)original=sorted(all());
    });
    out.byMesh[n]={body:sorted(body),harness:sorted(harnessHits),gear:sorted(equipment),
      possibleOnly:sorted([...uncertain].filter(i=>!body.has(i))),control,first51:original,blocked:sorted(all())};
  }
  return out;
}
process.stdout.write(JSON.stringify(evaluate(tasks[0])));
