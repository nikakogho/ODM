// Insert one band row in the raw scene, before the existing contour operation.
// Only replace the triangles between the two inner waist rows.
const waistRing=(()=>{
  function insert(raw,shared){
    const original=raw.zones.find(part=>part.name==='Waist');
    const p=original.positions,n=p.length/12;
    const tau=2*Math.PI,angle=i=>tau*i/n;
    const middle=Array.from({length:n},(_,i)=>({
      a:angle(i),point:[0,1,2].map(k=>(p[3*(n+i)+k]+p[3*(2*n+i)+k])/2)
    }));
    const w=Math.max(...middle.map(q=>q.point[0])),d=middle[0].point[2];
    if(n%4||original.indices.length!==18*n||!(w>0&&d>0))throw Error('Unexpected waist mesh');
    let row=middle;
    if(shared){
      for(const panel of raw.panels.filter(z=>z.family==='upper')){
        const ends=Array.from({length:5},(_,i)=>{
          const point=panel.positions.slice(i*3,i*3+3),[x,y,z]=point;
          if(Math.abs(y-middle[0].point[1])>1e-8||Math.abs(Math.hypot(x/w,z/d)-1)>1e-8)
            throw Error('Panel root is off the waist ellipse');
          return {point,a:(Math.atan2(x/w,z/d)+tau)%tau};
        }).sort((a,b)=>a.a-b.a);
        if(ends[4].a-ends[0].a>1)throw Error('Unexpected arc');
        row=row.filter(q=>q.a<ends[0].a||q.a>ends[4].a).concat(ends);
      }
      row.sort((a,b)=>a.a-b.a);
    }
    // Original indices stay stable. Walk around each pair in angular order.
    const positions=p.concat(row.flatMap(q=>q.point));
    const indices=original.indices.slice(0,6*n);
    const ring=k=>middle.map((r,i)=>({id:n*k+i,a:r.a}));
    const center=row.map((r,i)=>({id:4*n+i,a:r.a}));
    function strip(lo,hi){
      let i=0,j=0;
      const at=(q,t)=>q[t%q.length].id;
      const next=(q,t)=>t<q.length?q[t+1]?.a??tau:Infinity;
      while(i<lo.length||j<hi.length){
        const a=at(lo,i),b=at(hi,j);
        if(next(lo,i)<=next(hi,j))indices.push(a,at(lo,++i),b);
        else indices.push(b,a,at(hi,++j));
      }
    }
    strip(ring(1),center);strip(center,ring(2));
    indices.push(...original.indices.slice(12*n));
    const replacement={...original,positions,indices};
    return {...raw,zones:raw.zones.map(z=>z===original?replacement:z)};
  }
  return {insert};
})();
if(typeof module!=='undefined')module.exports=waistRing;
