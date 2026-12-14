// Virtual comparison. Replace the overlap at the waist by two coincident boundaries.
const waistRims=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const {add,sub,mul,mix,len}=m;
  const vertex=(part,i)=>part.positions.slice(3*i,3*i+3);
  const upper=part=>part.family==='upper';
  const atBelt=part=>upper(part)?0:40;
  const waist=scene=>scene.zones.find(p=>p.name==='Waist');

  function grid(raw,g){
    const tau=2*Math.PI,band=waist(raw),n=band.positions.length/12;
    if(!Number.isInteger(n)||n%4!==0)throw Error('Unexpected ring size');
    const w=Math.max(g.W,g.P)+7,d=Math.max(g.D,g.Q)+6;
    // Keep the old angular grid outside the arcs covered by the panels.
    let columns=Array.from({length:n},(_,i)=>({a:i*tau/n}));
    for(const part of raw.panels){
      const arc=Array.from({length:5},(_,i)=>{
        const [x,y,z]=vertex(part,atBelt(part)+i);
        const u=x/(upper(part)?w:w-1),v=z/d;
        if(Math.abs(Math.hypot(u,v)-1)>1e-8||Math.abs(y-g.h+(upper(part)?10:16))>1e-8)
          throw Error('Unexpected original panel end');
        return {a:(Math.atan2(u,v)+tau)%tau,name:part.name,i};
      }).sort((a,b)=>a.a-b.a);
      if(arc[4].a-arc[0].a>1)throw Error('Arc straddles origin');
      columns=columns.filter(q=>q.a<arc[0].a||q.a>arc[4].a).concat(arc);
    }
    columns.sort((a,b)=>a.a-b.a);
    const rows=Array.from({length:4},(_,k)=>{
      const [,y,depth]=vertex(band,k*n),width=vertex(band,k*n+n/4)[0];
      return columns.map(({a})=>[width*Math.sin(a),y,depth*Math.cos(a)]);
    });
    const replacement=m.surface(band.name,band.group,band.color,rows,true);
    const matches=raw.panels.map(part=>{
      const ids=Array.from({length:5},(_,i)=>columns.findIndex(q=>q.name===part.name&&q.i===i));
      if(ids.includes(-1)||ids.slice(1).some((id,i)=>Math.abs(id-ids[i])!==1))
        throw Error('Discontinuous waist boundary');
      return ids.map(i=>i+(upper(part)?3*columns.length:0));
    });
    return {matches,zones:raw.zones.map(z=>z===band?replacement:z),replacement};
  }

  function reshape(part,targets,direct){
    const positions=part.positions.slice();
    for(let i=0;i<5;i++){
      const start=atBelt(part)+i,other=40-atBelt(part)+i;
      const offset=sub(targets[i],vertex(part,start));
      for(let j=0;j<8;j++){
        const id=start+(upper(part)?5:-5)*j;
        const point=!j?targets[i]:direct&&upper(part)?mix(targets[i],vertex(part,other),j/8):
          add(vertex(part,id),mul(offset,1-j/8));
        for(let k=0;k<3;k++)positions[3*id+k]=point[k];
      }
    }
    return {...part,positions,score:undefined};
  }

  function build(raw,g,direct=false){
    const {matches,zones,replacement}=grid(raw,g);
    const panels=raw.panels.map((p,k)=>reshape(p,matches[k].map(i=>vertex(replacement,i)),direct));
    const scene=b.shoulders(b.deform({...raw,panels,zones},g,b.combined.taper),g,-1);
    // The contour rule skips the hip panels. Propagate any correction of the
    // lower rim back along those panels while leaving the thigh ends unchanged.
    const band=waist(scene);
    scene.panels=scene.panels.map((p,k)=>upper(p)?p:reshape(p,matches[k].map(i=>vertex(band,i)),false));
    check(scene,matches);
    return {...scene,matches};
  }
  function check(scene,matches=scene.matches){
    const band=waist(scene);
    let max=0;
    for(const [k,p] of scene.panels.entries())for(let i=0;i<5;i++)
      max=Math.max(max,len(sub(vertex(p,atBelt(p)+i),vertex(band,matches[k][i]))));
    if(!(max<1e-7))throw Error('Unmatched rim');
    return max;
  }
  return {grid,reshape,build,check,waist,vertex,atBelt};
})();
if(typeof module!=='undefined')module.exports=waistRims;
