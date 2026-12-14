// Symmetric superellipses for a standing head mesh. Preserve row centres and axis extrema.
const headOutline=(()=>{
  function rounded(head,n,power){
    if(!(power>=2&&power<=4)||n%4||head.positions.length!==24*n)throw Error('Unexpected outline');
    if(power===2)return head;
    const v=head.positions.slice();
    const point=a=>Math.abs(a)<1e-12?0:Math.sign(a)*Math.pow(Math.abs(a),2/power);
    for(let i=0;i<v.length;i+=3*n){
      const w=v[i+3*n/4],front=v[i+2],back=v[i+3*n/2+2];
      for(let j=0;j<n;j++){
        const t=2*Math.PI*j/n;
        v[i+3*j]=w*point(Math.sin(t));
        v[i+3*j+2]=(front+back)/2+(front-back)/2*point(Math.cos(t));
      }
    }
    return {...head,positions:v};
  }
  return {rounded};
})();
if(typeof module!=='undefined')module.exports=headOutline;
