// Replay one whole box. The per-cell bounding guard does not enter this check.
function tube(box,v,n){
  const count=v.positions.length/3;
  if(count%n||v.indices.length!==6*(count-n))throw Error('Unexpected tube');
  const low=[Infinity,Infinity,Infinity],high=low.map(x=>-x),cap=[];
  for(let j=0;j<count;j++){
    const q=carried.local(box,position(v,j));
    for(let k=0;k<3;k++){
      low[k]=Math.min(low[k],q[k]);
      high[k]=Math.max(high[k],q[k]);
    }
  }
  for(const j of [0,count-n])for(let i=1;i<n-1;i++)cap.push(j,j+i,j+i+1);
  return {surface:carried.crosses(box,v)||carried.crosses(box,{positions:v.positions,indices:cap}),
    possible:box.half.every((h,k)=>low[k]<=-h+1e-7&&high[k]>=h-1e-7)};
}
function replay(p,n){
  const mm=p.stature/640,w=curve.reference(p,n),ref=belt.reference(p,n);
  const kits=boxes.place(layout,boxes.setting(p)+10);
  const out={shape:p.id,mesh:n,samples:turns.length,control:[],body:[],possible:[],harness:[],equipment:[],wall:[]};
  turns.forEach((pose,i)=>{
    const q=pose||m.standing(),g=m.shape(p,q);
    const scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
    const {after:s,error}=together.variants(scene,g,ref);
    if(error>1e-8)throw Error('Changed joins');
    const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
    const harness=[...fixed,...s.zones.filter(bands.primary)];
    const gear=divided.boxes(p,q,kits);
    if(gear.length!==9)throw Error('Gear count');
    const b=elevated(p,'front-compact',reserveL,q,'torso','chest'),unit=b.half[0]/6;
    const {lo,hi}=tests.box;
    const center=carried.world(b,lo.map((x,k)=>((x+hi[k])/2-[16,12,6][k])*unit));
    const box={axes:b.axes,center,half:lo.map((x,k)=>(hi[k]-x)*unit/2)};
    if(s.body.some(v=>carried.crosses(b,v))||harness.some(v=>carried.crosses(b,v))||
       gear.some(v=>overlap(b,v)))out.control.push(i);
    let reach=-Infinity;
    for(const v of s.body){
      for(let j=2;j<v.positions.length;j+=3)reach=Math.max(reach,v.positions[j]);
      const result=tube(box,v,n);
      if(result.surface)out.body.push([i,v.name]);
      if(result.possible)out.possible.push([i,v.name]);
    }
    if(harness.some(v=>carried.crosses(box,v)))out.harness.push(i);
    if(gear.some(v=>overlap(box,v)))out.equipment.push(i);
    const front=center[2]+box.axes.reduce((a,axis,k)=>a+Math.abs(axis[2])*box.half[k],0);
    out.wall.push([(reach-g.spine.o[2])*mm,(front-g.spine.o[2])*mm]);
  });
  return out;
}
process.stdout.write(JSON.stringify([28,56].map(n=>replay(tasks[0],n))));
