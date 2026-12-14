// The connections are geometric correspondences on the drawn meshes only.
const rigJoins=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const {sub,add,mul,len,dot}=m;
  const groups=['chest','upperWaist','lowerWaist','thigh'];
  const vertex=(part,index)=>part.positions.slice(index*3,index*3+3);
  const sq=v=>dot(v,v);
  function apply(points,w){
    return add(add(mul(points[0],w[0]),mul(points[1],w[1])),mul(points[2],w[2]));
  }
  function project(p,points){
    const [a,b,c]=points,ab=sub(b,a),ac=sub(c,a),ap=sub(p,a);
    const aa=sq(ab),cc=sq(ac),q=dot(ab,ac),det=aa*cc-q*q;
    if(!(det>1e-14*aa*cc))throw Error('Collapsed band triangle');
    const v=(cc*dot(ap,ab)-q*dot(ap,ac))/det;
    const w=(aa*dot(ap,ac)-q*dot(ap,ab))/det;
    if(v>=0&&w>=0&&v+w<=1)return [1-v-w,v,w];
    let best=Infinity,weights;
    for(let i=0;i<3;i++){
      const j=(i+1)%3,x=points[i],edge=sub(points[j],x);
      const t=m.clamp(dot(sub(p,x),edge)/sq(edge));
      const d=sq(sub(p,add(x,mul(edge,t))));
      if(d<best){
        best=d;weights=[0,0,0];weights[i]=1-t;weights[j]=t;
      }
    }
    return weights;
  }
  function triangles(part){
    const out=[],ids=part.indices;
    for(let j=0;j<ids.length;j+=3){
      const indices=ids.slice(j,j+3);
      const points=indices.map(i=>vertex(part,i)),[a,b,c]=points;
      const lo=[0,1,2].map(k=>Math.min(a[k],b[k],c[k]));
      const hi=[0,1,2].map(k=>Math.max(a[k],b[k],c[k]));
      out.push({points,indices,lo,hi});
    }
    return out;
  }
  function nearest(p,faces){
    let best=Infinity,result;
    for(const face of faces){
      let limit=0;
      for(let k=0;k<3;k++){
        const d=Math.max(face.lo[k]-p[k],p[k]-face.hi[k],0);
        limit+=d*d;
      }
      if(limit>best)continue;
      const weights=project(p,face.points),position=apply(face.points,weights);
      const d=sq(sub(p,position));
      if(d<best){
        best=d;result={position,indices:face.indices,weights,distance:Math.sqrt(d)};
      }
    }
    if(!result)throw Error('No valid match');
    return result;
  }
  function basis(g,group,side){
    if(group==='chest')return g.spine;
    if(group==='thigh')return g.sides.find(s=>s.side===side).thigh;
    return {x:m.X,y:m.Y,z:m.Z};
  }
  function local(g,{group,side},v){
    const {x,y,z}=basis(g,group,side);
    return [dot(v,x),dot(v,y),dot(v,z)];
  }
  function surfaces(scene){
    const wanted=['Chest','Waist','L thigh band','R thigh band'];
    return Object.fromEntries(wanted.map(name=>{
      const part=scene.zones.find(p=>p.name===name);
      if(!part)throw Error('Missing band '+name);
      return [name,{part,faces:triangles(part)}];
    }));
  }
  function match(scene,g){
    const bands=surfaces(scene),links=[];
    for(const panel of scene.panels){
      const {name,side,family}=panel;
      if(panel.positions.length!==135)throw Error('Changed panel mesh');
      for(const row of [0,8]){
        const group=family==='upper'?(row?'chest':'upperWaist'):(row?'lowerWaist':'thigh');
        const band=group==='chest'?'Chest':group==='thigh'?side+' thigh band':'Waist';
        for(let column=0;column<5;column++){
          const index=5*row+column,point=vertex(panel,index);
          const {position,indices,weights,distance}=nearest(point,bands[band].faces);
          const link={name,side,group,band,index,indices,weights,distance};
          link.offset=local(g,link,sub(point,position));
          links.push(link);
        }
      }
    }
    if(links.length!==60)throw Error('Expected 60 end vertices');
    return {links,ringCount:bands.Chest.part.positions.length/12};
  }
  function target(band,link){
    return apply(link.indices.map(i=>vertex(band,i)),link.weights);
  }
  function measure(scene,g,ref){
    const bands=surfaces(scene);
    if(bands.Chest.part.positions.length!==ref.ringCount*12)throw Error('Changed band mesh');
    return ref.links.map(link=>{
      const {part,faces}=bands[link.band],anchor=target(part,link);
      const p=vertex(scene.panels.find(panel=>panel.name===link.name),link.index);
      const tracked=len(sub(p,anchor)),drift=len(sub(local(g,link,sub(p,anchor)),link.offset));
      const closest=nearest(p,faces).distance;
      if(!(closest<=tracked+1e-7))throw Error('Invalid nearest distance');
      return {group:link.group,panel:link.name,column:link.index%5,tracked,drift,closest};
    });
  }
  return {groups,vertex,apply,project,triangles,nearest,match,target,measure};
})();
if(typeof module!=='undefined')module.exports=rigJoins;
