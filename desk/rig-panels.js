// A geometric projection benchmark with pinned ends. No force calculation.
const rigPanels=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const {add,sub,mul,len,mix,shape,standing,figure,palette,surface,normals}=m;
  const layouts={separate:'Open control',direct:'Blended',whole:'Continuous',split:'Split',guided:'Contoured',floating:'Moving ends',arc:'Waist curve',wrap:'Extended curve'};
  const columns=4,rows=8;
  function seeds(g,waist=false,drop=0,matchGap=false){
    const out=[];
    const {spine,h,W,D,A,B,H,P,Q}=g;
    const {r,d,center}=m.bandShape(g,drop,matchGap);
    for(const {side,s,thigh} of g.sides){
      const grid=fn=>Array.from({length:rows+1},(_,j)=>
        Array.from({length:columns+1},(_,i)=>fn(j/rows,i/columns-.5)));
      for(const f of [1,-1]){
        const name=side+(f>0?' front':' back');
        // Chest and pelvis remain separate coordinate frames. The row weighting
        // prescribes correspondence only, before any distance relaxation.
        const points=grid((t,u)=>{
          const angle=s*(.48+.12*t)+u*f*.45;
          if(waist){
            const a=[(Math.max(W,P)+7)*Math.sin(angle),h-10,f*(Math.max(D,Q)+6)*Math.cos(angle)];
            const b=spine.point((A+7)*Math.sin(angle),H,f*(B+5)*Math.cos(angle));
            return mix(a,b,t);
          }
          const x=(W+(A-W)*t+7)*Math.sin(angle);
          const z=f*(D+(B-D)*t+8)*Math.cos(angle);
          return mix([x,h+t*H,z],spine.point(x,t*H,z),t);
        });
        out.push({name,family:'upper',side,points});
      }
      const points=grid((t,u)=>{
        const top=[s*(Math.max(W,P)+6)*Math.cos(.65*u),h-16,-s*(Math.max(D,Q)+6)*Math.sin(.65*u)];
        const bottom=thigh.point(s*(r+5)*Math.cos(.91*u),center+2,-s*(d+5)*Math.sin(.91*u));
        const p=mix(bottom,top,t);
        p[0]+=s*7*Math.sin(Math.PI*t);
        return p;
      });
      out.push({name:side+' hip',family:'lower',side,points});
    }
    return out;
  }
  function lengths(grid){
    const width=grid[0].length,points=grid.flat(),constraints=[];
    const free=i=>i>=width&&i<width*rows;
    function edge(i,j){
      const distance=len(sub(points[i],points[j]));
      if(!(distance>1e-8))throw Error('Collapsed reference');
      constraints.push({i:3*i,j:3*j,distance,wi:+free(i),wj:+free(j)});
    }
    for(let j=0;j<=rows;j++)for(let i=0;i<width;i++){
      const a=j*width+i;
      if(i)edge(a-1,a);
      if(j)edge(a-width,a);
      if(i&&j){edge(a-width-1,a);edge(a-width,a-1)}
    }
    return constraints;
  }
  function contour(g,start,extend=false){
    const rings=m.trunk(g),{o,x,y,z,point}=g.spine;
    return p=>{
      let peak=0;
      for(let i=start;i<p.length-15;i+=3){
        const v=[p[i]-o[0],p[i+1]-o[1],p[i+2]-o[2]],height=m.dot(v,y);
        // Carry the waist cross-section past the virtual hinge, so a chord
        // approaching the first ring from below sees the bend in advance.
        const h=extend?Math.max(0,height):height;
        if(h<rings[0][0])continue;
        const j=rings.findIndex(r=>r[0]>h);
        if(j<1)continue;
        const a=rings[j-1],b=rings[j],t=(h-a[0])/(b[0]-a[0]);
        const radius=k=>a[k]+t*(b[k]-a[k])+1.5;
        const u=m.dot(v,x),w=m.dot(v,z),q=Math.hypot(u/radius(1),w/radius(2));
        if(q>=1||q<1e-9)continue;
        const target=point(u/q,height,w/q);
        peak=Math.max(peak,Math.hypot(u,w)*(1/q-1));
        for(let k=0;k<3;k++)p[i+k]=target[k];
      }
      return peak;
    };
  }
  function relax(p,constraints,iterations,project){
    // Alternate sweep order to limit directional bias. Pinned points never move.
    let peak=0;
    for(let pass=0;pass<iterations;pass++){
      peak=0;
      for(let k=0;k<constraints.length;k++){
        const {i,j,distance,wi,wj}=constraints[pass%2?constraints.length-1-k:k];
        if(!(wi+wj))continue;
        const x=p[j]-p[i],y=p[j+1]-p[i+1],z=p[j+2]-p[i+2];
        const d=Math.hypot(x,y,z);
        if(d<1e-10)continue;
        const q=.65*(d-distance)/((wi+wj)*d);
        peak=Math.max(peak,Math.abs(q*d));
        p[i]+=wi*q*x;p[i+1]+=wi*q*y;p[i+2]+=wi*q*z;
        p[j]-=wj*q*x;p[j+1]-=wj*q*y;p[j+2]-=wj*q*z;
      }
      if(project)peak=Math.max(peak,project(p));
    }
    return peak;
  }
  function stats(p,edges){
    let min=1,max=1;
    for(const {i,j,distance} of edges){
      const f=Math.hypot(p[j]-p[i],p[j+1]-p[i+1],p[j+2]-p[i+2])/distance;
      min=Math.min(min,f);max=Math.max(max,f);
    }
    return {elongation:100*(max-1),shortening:100*(1-min)};
  }
  // Space each column evenly along its contoured path. Preserve both end rows.
  function space(p,project){
    project(p);
    const source=p.slice();
    for(let i=0;i<5;i++){
      const points=Array.from({length:9},(_,j)=>source.slice(15*j+3*i,15*j+3*i+3));
      const distance=[0];
      for(let j=1;j<=8;j++)distance.push(distance[j-1]+len(sub(points[j],points[j-1])));
      for(let j=1;j<8;j++){
        const target=distance[8]*j/8,k=distance.findIndex(x=>x>=target);
        const v=mix(points[k-1],points[k],(target-distance[k-1])/(distance[k]-distance[k-1]));
        for(let a=0;a<3;a++)p[15*j+3*i+a]=v[a];
      }
    }
    project(p);
  }
  function simulate(profile,pose,layout='whole',{ratio=1.2,iterations=48,resolution=28,reference=profile,drop=0,matchGap=false}={}){
    if(!Object.hasOwn(layouts,layout))throw Error('Unknown layout');
    const wrap=layout==='wrap',arc=wrap||layout==='arc',g=shape(profile,pose,ratio),rest=seeds(shape(reference,standing(),ratio),arc,drop,matchGap);
    const scene=figure(g,resolution,drop,matchGap);
    const panels=[],scores=[];
    if(layout!=='separate')seeds(g,arc,drop,matchGap).forEach(({name,side,family,points},i)=>{
      const divided=layout==='split',parts=[],values=[];
      const cuts=divided?[[0,2],[2,4]]:[[0,4]];
      for(const [k,[a,b]] of cuts.entries()){
        const cut=grid=>grid.map(row=>row.slice(a,b+1));
        const edges=lengths(cut(rest[i].points));
        const part=surface(name+(divided?' '+k:''),'Transition',
          family==='upper'?(k?palette.denim:palette.navy):(k?palette.mint:palette.denim),cut(points));
        part.family=family;part.side=side;part.region=name;part.width=b-a+1;
        const guide=family==='upper'&&['guided','floating'].includes(layout);
        const project=guide?contour(g,layout==='floating'?0:15):null;
        if(arc&&family==='upper'){
          space(part.positions,contour(g,15,wrap));
          const neutral=surface(name,'Reference','',cut(rest[i].points)).positions;
          space(neutral,contour(shape(reference,standing(),ratio),15,wrap));
          for(const e of edges)e.distance=len(sub(neutral.slice(e.i,e.i+3),neutral.slice(e.j,e.j+3)));
        }
        const step=relax(part.positions,edges,layout==='direct'||arc&&family==='upper'?0:iterations,project);
        const drift=Math.max(...points[0].slice(a,b+1).map((v,j)=>
          len(sub(v,part.positions.slice(3*j,3*j+3)))));
        const score={...stats(part.positions,edges),step,drift};
        part.score=score;
        values.push(score);parts.push(part);panels.push(part);
      }
      let seam=0,normalized=0;
      if(divided){
        for(let j=0;j<=rows;j++){
          const x=parts[0].positions.slice(9*j+6,9*j+9),y=parts[1].positions.slice(9*j,9*j+3);
          const w=len(sub(rest[i].points[j][0],rest[i].points[j][4]));
          seam=Math.max(seam,len(sub(x,y)));
          normalized=Math.max(normalized,100*len(sub(x,y))/w);
        }
      }
      const worst=key=>Math.max(...values.map(s=>s[key]));
      scores.push({name,side,family,elongation:worst('elongation'),shortening:worst('shortening'),
        step:worst('step'),drift:worst('drift'),seam,separation:normalized});
    });
    return {...scene,panels,scores};
  }
  function view(scene,highlight=false){
    // Center a single view-independent bounding cylinder for head/foot clearance.
    const all=[...scene.body,...scene.zones,...scene.panels];
    let top=-Infinity,low=Infinity,radius=0;
    for(const {positions:p} of all)for(let k=0;k<p.length;k+=3){
      top=Math.max(top,p[k+1]);low=Math.min(low,p[k+1]);radius=Math.max(radius,Math.hypot(p[k],p[k+2]));
    }
    const scale=Math.min(652/(top-low),263/radius);
    const parts=[];
    const worst=scene.scores.reduce((r,v)=>!r||v.elongation>r.elongation?v:r,null);
    for(const part of all){
      const p=part.positions.map((v,i)=>i%3===1?(v-(top+low)/2)*scale+162:v*scale);
      const mesh=normals({...part,positions:p});
      if(highlight&&part.group==='Transition'){
        mesh.color=part.region===worst.name?'#e63924':'#496784';
      }
      parts.push(mesh);
      // Include reverse faces on open strips for inspection from either side.
      if(part.group==='Transition'||/yoke|inset/.test(part.name)){
        parts.push({...mesh,indices:mesh.indices.slice().reverse(),normals:mesh.normals.map(x=>-x)});
      }
    }
    return parts;
  }
  return {simulate,view,layouts,seeds,lengths,relax,stats};
})();
if(typeof module!=='undefined')module.exports=rigPanels;
