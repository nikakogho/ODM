// Dimensionless design study, no fabrication geometry, material law or load model.
const rigModel=(()=>{
  const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],O=[0,0,0];
  const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
  const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
  const mul=(a,s)=>[a[0]*s,a[1]*s,a[2]*s];
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const len=a=>Math.hypot(...a);
  const unit=a=>{const d=len(a);if(!(d>1e-9))throw Error('Undefined direction');return mul(a,1/d)};
  const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
  const mix=(a,b,t)=>add(mul(a,1-t),mul(b,t));
  const clamp=v=>Math.min(1,Math.max(0,v));
  function frame(o,y,x=X){
    y=unit(y);
    const z=unit(cross(Math.abs(dot(x,y))>.997?Z:x,y));
    x=cross(y,z);
    return {o,x,y,z,point:(a,b,c)=>add(o,add(mul(x,a),add(mul(y,b),mul(z,c))))};
  }
  function standing(){
    const limb=s=>({upperArm:unit([s*.26,-1,0]),lowerArm:unit([s*.16,-1,.14]),
      upperLeg:unit([s*.09,-1,0]),lowerLeg:unit([s*.06,-1,0])});
    return {id:'stand',label:'Standing',left:limb(-1),right:limb(1),torsoRight:X,torsoUp:Y};
  }
  function armPose(degrees){
    const q=standing();
    if(!degrees)return q;
    const angle=Math.atan(.26)+degrees*Math.PI/180;
    for(const [side,s] of [['left',-1],['right',1]])
      q[side].upperArm=[s*Math.sin(angle),-Math.cos(angle),0];
    return q;
  }
  function radii(perimeter,ratio){
    // Preserve circumference across shape assumptions. Midpoint quadrature.
    let sum=0;
    for(let i=0;i<128;i++){
      const t=Math.PI*(i+.5)/256;
      sum+=Math.hypot(Math.cos(t),ratio*Math.sin(t));
    }
    const r=perimeter/(sum*Math.PI/64);
    return [r,r*ratio];
  }
  function shape(p,pose,ratio=1.2){
    const scale=640/p.stature,h=57,W=p.waistWidth*scale/2,D=p.waistDepth*scale/2;
    const A=p.chestWidth*scale/2,B=p.chestDepth*scale/2,H=p.chestHeight*scale;
    const P=p.hipWidth*scale/2,Q=p.hipDepth*scale/2,S=p.shoulderWidth*scale/2;
    const U=p.shoulderHeight*scale,neck=p.torso*scale;
    const [r,d]=radii(p.thigh*scale,ratio);
    const spine=frame([0,h,0],pose.torsoUp,pose.torsoRight);
    const sides=[pose.left,pose.right].map((q,i)=>{
      const s=i?1:-1;
      const hip=[s*P*.53,0,-3],shoulder=spine.point(s*S,U,0);
      const thigh=frame(hip,mul(q.upperLeg,-1));
      const shin=frame(thigh.point(0,-148,0),mul(q.lowerLeg,-1));
      const arm=frame(shoulder,mul(q.upperArm,-1),spine.x);
      const fore=frame(arm.point(0,-112,0),mul(q.lowerArm,-1),spine.x);
      return {s,side:i?'R':'L',thigh,shin,arm,fore,foot:frame(shin.point(0,-140,0),Y)};
    });
    return {spine,sides,h,W,D,A,B,H,P,Q,S,U,neck,r,d};
  }
  const palette={skin:'#cddae1',shade:'#a3b9c6',navy:'#1c334e',denim:'#315373',
    orange:'#fc772f',mint:'#0cb9a4',edge:'#5c7993',trim:'#ffcd89'};
  const {skin,shade,navy,denim,orange,mint,edge}=palette;
  function surface(name,group,color,rows,closed=false){
    const width=rows[0].length,positions=rows.flat(2),indices=[];
    for(let j=0;j<rows.length-1;j++)for(let i=0;i<width-(closed?0:1);i++){
      const a=j*width+i,b=j*width+(i+1)%width;
      indices.push(a,b,a+width,a+width,b,b+width);
    }
    return {name,group,color,positions,indices};
  }
  function normals(mesh){
    const p=mesh.positions,n=new Array(p.length).fill(0),f=mesh.indices;
    for(let i=0;i<f.length;i+=3){
      const a=3*f[i],b=3*f[i+1],c=3*f[i+2];
      const gap=k=>[p[k]-p[a],p[k+1]-p[a+1],p[k+2]-p[a+2]];
      const v=cross(gap(b),gap(c));
      for(const k of [a,b,c])for(let j=0;j<3;j++)n[k+j]+=v[j];
    }
    for(let k=0;k<n.length;k+=3){
      const l=Math.hypot(n[k],n[k+1],n[k+2])||1;
      for(let j=0;j<3;j++)n[k+j]/=l;
    }
    return {...mesh,normals:n};
  }
  function trunk({W,D,H,A,B,U,S}){
    return [[-5,W*.93,D*.93],[0,W,D],[H*.42,(W+A)*.48,(D+B)*.5],
      [H,A,B],[H+.55*(U-H),S*.94,B*.97],[U,S,B*.8],[U+13,S*.82,B*.69],[U+22,S*.4,23]];
  }
  const bandHeight=26;
  function bandCenter(drop=0){
    if(![0,.25,.5].includes(drop))throw Error('Unknown thigh band position');
    return -54-bandHeight*drop;
  }
  function thighRows({r,d}){
    return [[-170,2,3],[-164,16,18],[-153,22,24],[-129,.69*r,.68*d],[-93,.84*r,.82*d],
      [-55,.96*r,.96*d],[-30,r,d],[-4,.97*r,.91*d],[9,.8*r,.72*d]];
  }
  function bandShape(g,drop=0,matchGap=false){
    const center=bandCenter(drop);
    if(!matchGap||!drop)return {center,r:g.r,d:g.d};
    // Preserve the axial gaps at the band centre, using the actual thigh mesh rings.
    const rows=thighRows(g);
    function section(y){
      const j=rows.findIndex(v=>v[0]>=y);
      if(j<1)throw Error('Band centre outside thigh');
      const a=rows[j-1],b=rows[j];
      return mix(a,b,(y-a[0])/(b[0]-a[0]));
    }
    const delta=sub(section(center),section(bandCenter()));
    return {center,r:g.r+delta[1],d:g.d+delta[2]};
  }
  function figure(g,count=28,drop=0,matchGap=false){
    const body=[],zones=[],{spine:t,h,W,D,A,B,H,P,Q,S,U,neck}=g;
    const {r,d,center}=bandShape(g,drop,matchGap);
    const root=frame(O,Y);
    function tube(name,color,basis,rows,isBody=true){
      const grid=rows.map(([v,w,b,z=0,x=0])=>Array.from({length:count},(_,i)=>{
        const a=2*Math.PI*i/count;
        return basis.point(x+w*Math.sin(a),v,z+b*Math.cos(a));
      }));
      (isBody?body:zones).push(surface(name,isBody?'Body':'Region',color,grid,true));
    }
    const belt=(name,color,basis,v,w,b,width)=>tube(name,color,basis,[
      [v-width/2,w-.9,b-.9],[v-width/2+1,w,b],[v+width/2-1,w,b],[v+width/2,w-.9,b-.9]],false);
    tube('Pelvis',skin,root,[[-28,P*.5,Q*.6,-4],[-19,.9*P,.91*Q,-4],[0,P,Q,-3],[25,P*.98,Q*.97,-1],[h,W,D],[h+3,W*.94,D*.92]]);
    tube('Trunk',skin,t,trunk(g));
    tube('Neck',shade,t,[[U+9,23,21],[neck,19,20],[neck+18,21,22]]);
    tube('Head',skin,t,[[neck+3,12,13,10],[neck+9,21,20,9],[neck+24,28,32,4],
      [neck+49,32,36],[neck+69,31,34],[neck+80,25,30],[neck+88,15,19],[neck+91,1,1]]);
    belt('Chest',navy,t,H,A+7,B+5,21);
    belt('Chest inset',orange,t,H,A+7.8,B+5.8,6);
    belt('Waist',navy,root,h-10,Math.max(W,P)+7,Math.max(D,Q)+6,36);
    belt('Waist centre',denim,root,h-10,Math.max(W,P)+8,Math.max(D,Q)+7,21);
    belt('Waist accent',mint,root,h-10,Math.max(W,P)+9,Math.max(D,Q)+8,5);
    for(const {s,side,thigh,shin,arm,fore,foot} of g.sides){
      const name=k=>side+' '+k;
      tube(name('thigh'),skin,thigh,thighRows(g));
      tube(name('shin'),shade,shin,[[-148,13,15],[-122,15,18],[-66,21,24,-5],
        [-40,24,27,-4],[-16,21,23],[0,23,26],[12,20,21],[20,11,12],[22,2,3]]);
      tube(name('foot'),edge,foot,[[-32,17,40,18],[-28,19,44,18],[-19,19,44,18],
        [-12,17,30,9],[0,16,18],[8,14,15]]);
      tube(name('arm'),shade,arm,[[-128,3,4],[-124,11,12],[-118,15,16],[-91,19,20],[-49,23,23],[-10,26,26],
        [4,25,25],[14,19,19],[20,11,11],[22,2,2]]);
      tube(name('forearm'),skin,fore,[[-104,12,12],[-74,14,15],[-32,19,19],[-8,18,18],[7,15,15],[13,9,9],[15,2,2]]);
      tube(name('hand'),shade,fore,[[-155,4,7,7],[-142,10,14,6],[-123,13,17,3],[-99,12,13]]);
      tube(name('thumb'),shade,fore,[[-137,3,4,19,-s*7],[-122,6,7,16,-s*9],[-108,5,7,8,-s*8]]);
      belt(name('thigh band'),navy,thigh,center,r+4,d+4,bandHeight);
      belt(name('thigh accent'),mint,thigh,center,r+5,d+5,8);
      // Open surfaces over the shoulders, with a narrow centre stripe.
      for(const [label,width,offset,color] of [['yoke',13,0,navy],['inset',6,1.2,orange]]){
        const grid=[[H,.57*A,.94*B],[H+.55*(U-H),.57*S,.9*B],
          [U,.64*S,.75*B],[U+15,.64*S,.53*B],[U+23,.62*S,10],
          [U+24,.62*S,0],[U+23,.62*S,-10],[U+15,.64*S,-.53*B],
          [U,.64*S,-.75*B],[H+.55*(U-H),.57*S,-.9*B],[H,.57*A,-.94*B]];
        zones.push(surface(name(label),'Region',color,grid.map(([v,x,z])=>
          [-1,0,1].map(u=>t.point(s*x+u*width,v+(Math.abs(z)<15?offset:0),
            z+Math.sign(z)*(6+offset-2*u*s))))));
      }
    }
    return {body,zones};
  }
  return {X,Y,Z,add,sub,mul,dot,len,unit,cross,mix,clamp,frame,standing,armPose,radii,shape,trunk,bandCenter,bandShape,figure,surface,normals,palette};
})();
if(typeof module!=='undefined')module.exports=rigModel;
