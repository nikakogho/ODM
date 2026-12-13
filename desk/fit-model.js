/* Concept surfaces for an unoccupied fit study. Units are mm. +Y up, +Z front.
   Silhouette, trim and visual spacing are illustrative. No load-bearing parts. */
const fitModel=(()=>{
  const pi=Math.PI, TAU=2*pi;
  const ink='#1d3044', shell='#334e64', edge='#526f81', rubber='#142337';
  const coral='#ff7636', mint='#48cebd', stone='#c4ced1';
  const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i/n,i));
  const mix=(a,b,t)=>a+(b-a)*t;
  const sub=(a,b)=>a.map((x,i)=>x-b[i]);
  const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a];
  function unit(v){
    const r=Math.hypot(...v);
    if(!Number.isFinite(r)||r<1e-12)throw Error('Degenerate surface normal');
    return v.map(x=>x/r);
  }
  const power=(v,p)=>Math.sign(v)*Math.abs(v)**p;
  function select(form,mode,ratio){
    const w=form.waistWidth,d=form.waistDepth;
    const fixed=(w+d)/(1+ratio);
    return {width:mode==='linked'?fixed:w,depth:mode==='linked'?fixed*ratio:d,height:form.shoulderHeight};
  }
  function build(form,setting){
    const parts=[];
    let group='Torso';
    const {width,depth,height:H}=setting;
    const W=width/2,D=depth/2;
    const {waistWidth,waistDepth,chestWidth,chestDepth,hipWidth,shoulderWidth,
           chestHeight:C,shoulderHeight:S}=form;
    if(![W,D,H,waistWidth,waistDepth,chestWidth,chestDepth,hipWidth,shoulderWidth,C,S]
       .every(x=>Number.isFinite(x)&&x>0))throw Error('Expected positive dimensions');
    // Each connected surface uses ordered rings. The last two vertices close the caps.
    function skin(name,color,rings,loop=false){
      const n=rings[0].length,points=rings.flat(),indices=[];
      const rows=rings.length;
      for(let i=0;i<(loop?rows:rows-1);i++){
        const a=i*n,b=((i+1)%rows)*n;
        for(let j=0;j<n;j++){
          const k=(j+1)%n;
          indices.push(a+j,a+k,b+j,b+j,a+k,b+k);
        }
      }
      if(!loop){
        for(const i of [0,rows-1]){
          const center=points.push([0,1,2].map(axis=>rings[i].reduce((s,v)=>s+v[axis],0)/n))-1;
          for(let j=0;j<n;j++){
            const a=i*n+j,b=i*n+(j+1)%n;
            if(i===0)indices.push(center,b,a);
            else indices.push(center,a,b);
          }
        }
      }
      const normals=points.map(()=>[0,0,0]);
      for(let k=0;k<indices.length;k+=3){
        const a=indices[k],b=indices[k+1],c=indices[k+2];
        const normal=unit(cross(sub(points[b],points[a]),sub(points[c],points[a])));
        for(const i of [a,b,c])for(let j=0;j<3;j++)normals[i][j]+=normal[j];
      }
      parts.push({name,group,color,positions:points.flat(),indices,normals:normals.flatMap(unit)});
    }
    function ellipse(name,color,rows){
      skin(name,color,rows.map(([y,w,d,z=0])=>seq(52,t=>[w*Math.sin(t*TAU),y,d*Math.cos(t*TAU)+z])));
    }
    // Aggregate landmark cross-sections interleaved with synthetic guide rings.
    ellipse('Tailor form',stone,[
      [-148,hipWidth*.47,waistDepth*.54],[-143,hipWidth*.50,waistDepth*.57],
      [-100,hipWidth*.505,waistDepth*.565],[-50,(waistWidth+hipWidth)*.25,waistDepth*.522],
      [0,waistWidth/2,waistDepth/2],[55,waistWidth*.489,waistDepth*.493],
      [C*.64,chestWidth*.49,chestDepth*.48],[C,chestWidth/2,chestDepth/2],
      [mix(C,S,.50),shoulderWidth*.438,chestDepth*.46],[S-24,shoulderWidth*.495,chestDepth*.37],
      [S,shoulderWidth*.5,chestDepth*.297],[S+18,shoulderWidth*.445,chestDepth*.255],
      [S+33,shoulderWidth*.29,55],[S+44,62,51],[S+55,58,50],[S+94,57,49],[S+98,55,46]]);
    ellipse('Neck cap','#94a6ab',[[S+98,55,46],[S+100,54,45],[S+101,51,42]]);
    ellipse('Form base','#82939d',[[-154,hipWidth*.464,waistDepth*.53],[-148,hipWidth*.47,waistDepth*.54]]);
    // Rounded, tapered graphic panels. Their proportions only define the drawing.
    function panel(name,color,x,y,z,w,h,t,r,face=-1,taper=0,skew=0){
      const bevel=Math.min(t*.24,r*.42,3);
      const levels=[[0,bevel],[bevel,0],[t-bevel,0],[t,bevel]];
      skin(name,color,levels.map(([a,b])=>seq(24,(_,i)=>{
        const k=Math.floor(i/6),angle=k*pi/2+i%6*pi/10;
        const u=(k===0||k===3?1:-1)*(w/2-r)+(r-b)*Math.cos(angle);
        const v=(k<2?1:-1)*(h/2-r)+(r-b)*Math.sin(angle);
        return [x+face*u*(1+taper*v/h)+v*skew,y+v,z+face*a];
      })));
    }
    // A closed, rounded annular section around the waist.
    function wrap(name,color,offset,y,h,t){
      const r=Math.min(2,h*.2,t*.24),a=h/2;
      skin(name,color,[[0,-a+r],[r,-a],[t-r,-a],[t,-a+r],[t,a-r],
        [t-r,a],[r,a],[0,a-r]].map(([dr,dy])=>seq(80,s=>{
          const angle=TAU*s;
          return [(W+dr+offset)*Math.sin(angle),y+dy,(D+dr+offset)*Math.cos(angle)];
        })),true);
    }
    group='Waist surround';
    wrap('Inner liner',rubber,10,0,92,6);
    wrap('Outer band',shell,15,0,84,9);
    wrap('Upper binding',ink,21,37,9,5);
    wrap('Lower binding',ink,21,-37,9,5);
    wrap('Centre stripe',ink,24,0,27,3);
    wrap('Waist accent',mint,26,-9,3,2);
    panel('Front tab',rubber,0,0,D+19,110,68,16,11,1);
    panel('Front bevel',edge,0,0,D+34,93,52,8,8,1);
    panel('Front inset',ink,0,0,D+42,79,39,4,5,1);
    panel('Front indicator',mint,0,0,D+46,31,10,3,3,1);
    // Rounded textile strips follow a spline along the shoulder. The cross-section
    // is perpendicular to the tangent in the YZ plane, with eased lateral drift.
    function strip(name,color,path,width,thickness,lift){
      const p=[];
      for(let i=0;i<path.length-1;i++){
        const a=path[Math.max(0,i-1)],b=path[i],c=path[i+1],d=path[Math.min(path.length-1,i+2)];
        for(let j=0;j<5;j++){
          const t=j/5;
          p.push(b.map((v,k)=>.5*(2*v+(c[k]-a[k])*t+(2*a[k]-5*v+4*c[k]-d[k])*t*t+
            (3*v-3*c[k]+d[k]-a[k])*t*t*t)));
        }
      }
      p.push(path.at(-1));
      skin(name,color,p.map(([x,y,z],i)=>{
        const [,dy,dz]=sub(p[Math.min(i+1,p.length-1)],p[Math.max(0,i-1)]);
        const n=Math.hypot(dy,dz);
        return seq(16,t=>{
          const u=-power(Math.sin(TAU*t),.43)*width/2;
          const h=power(Math.cos(TAU*t),.43)*thickness/2+lift;
          return [x+u,y+dz*h/n,z-dy*h/n];
        });
      }));
    }
    group='Shoulder yoke';
    const B=Math.max(D,chestDepth/2)+21;
    for(const sign of [-1,1]){
      const side=sign<0?'Left ':'Right ';
      const at=shoulderWidth*.285;
      const path=[[77,34,-D-17],[90,H*.43,-B+4],[at,H*.79,-B+9],[at,H-4,-103],
        [at,H+34,-65],[at,H+48,-5],[at,H+35,63],[at,H-15,101],
        [92,H*.59,B-2],[75,H*.30,D+23],[80,26,D+10]].map(([x,y,z])=>[sign*x,y,z]);
      strip(side+'shoulder',ink,path,60,14,0);
      strip(side+'shoulder face',shell,path,48,6,8);
      strip(side+'edge detail',edge,path.map(([x,y,z])=>[x+sign*19,y,z]),3,3,11);
      panel(side+'front pad',rubber,sign*84,H*.46,B+6,55,75,12,7,1,.09,sign*.12);
      panel(side+'front pad inset',shell,sign*84,H*.46,B+17,43,57,5,5,1,0,sign*.12);
      panel(side+'front marker',coral,sign*84,H*.46,B+22,25,7,2,2,1);
    }
    group='Back panel';
    const Y=H*.40;
    panel('Lower pad',rubber,0,16,-D-14,224,126,21,27,-1,-.18);
    panel('Lower pad face',shell,0,16,-D-34,212,110,12,20,-1,-.18);
    panel('Upper yoke',ink,0,H*.69,-B-4,242,H*.43,22,26,-1,.30);
    panel('Upper yoke face',shell,0,H*.69,-B-25,222,H*.375,10,21,-1,.30);
    panel('Sliding centre',rubber,0,Y,-B-11,109,H*.68,27,15);
    panel('Centre cover',edge,0,Y,-B-37,94,H*.65,11,12);
    panel('Vertical recess',ink,0,Y,-B-47,62,H*.61,5,10);
    for(let i=0;i<8;i++)panel('Index '+(i+1),i===5?coral:edge,0,H*(.19+.058*i),-B-52,i===5?39:25,5,3,2);
    panel('Upper bridge',ink,0,H*.755,-B-32,168,68,28,15);
    panel('Bridge inset',shell,0,H*.755,-B-60,146,54,6,10);
    panel('Centre tab',coral,0,H*.755,-B-66,47,37,8,7);
    panel('Tab slot',ink,0,H*.755,-B-74,26,7,2,2);
    for(const sign of [-1,1]){
      const side=sign<0?'Left ':'Right ';
      panel(side+'lower wing',ink,sign*80,16,-D-44,36,74,9,8,-1,0,-sign*.17);
      panel(side+'wing marker',mint,sign*80,16,-D-53,23,7,3,2);
      panel(side+'yoke inset',edge,sign*94,H*.60,-B-35,18,59,4,6,-1,0,sign*.12);
      panel(side+'shoulder marker',coral,sign*97,H*.82,-B-35,37,8,4,2);
    }
    return parts;
  }
  return {build,select};
})();
if(typeof module!=='undefined')module.exports=fitModel;
