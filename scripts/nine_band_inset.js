// Independent witness for the middle hand at 1.30 L. Intersect the hand's
// triangles with an inset box, carrying the barycentric weights through each cut.
const p=tasks[0],q=turns[0],g=m.shape(p,q),mm=p.stature/640,b=tests.pair[0];
const center=m.add(g.spine.o,m.mul(b.centerMm,1/mm));
function witness(n){
  const hand=m.figure(g,n,.5,true).body.find(v=>v.name==='L hand');
  const relative=i=>m.mul(m.sub(position(hand,i),center),mm);
  const half=b.halfMm.map(h=>h-.134);
  for(let j=0;j<hand.indices.length;j+=3){
    const ids=hand.indices.slice(j,j+3),vertices=ids.map(relative);
    const point=w=>vertices.reduce((pt,v,i)=>m.add(pt,m.mul(v,w[i])),[0,0,0]);
    let polygon=[[1,0,0],[0,1,0],[0,0,1]];
    for(const k of [0,1,2])for(const sign of [-1,1]){
      const next=[];
      for(let i=0;i<polygon.length;i++){
        const a=polygon[i],z=polygon[(i+1)%polygon.length];
        const u=sign*point(a)[k]-half[k],v=sign*point(z)[k]-half[k];
        if(u<=0)next.push(a);
        if((u<0&&v>0)||(v<0&&u>0))next.push(m.mix(a,z,u/(u-v)));
      }
      polygon=next;
    }
    if(!polygon.length)continue;
    const weights=m.mul(polygon.reduce(m.add),1/polygon.length);
    const xyz=point(weights);
    const depthMm=Math.min(...xyz.map((x,i)=>b.halfMm[i]-Math.abs(x)));
    if(depthMm>.134)return {mesh:n,triangle:j/3,vertices,weights,depthMm};
  }
  throw Error('Lost 0.134 mm hand witness');
}
process.stdout.write(JSON.stringify([28,56].map(witness)));
