// Schematic mannequin in illustration coordinates. Regions denote project scope.
// No sizing, connection geometry, hardware or load paths are represented.
const bodyMap=(()=>{
  const navy='#203750',blue='#345875',warm='#fa7939',cool='#13b6a6';
  const chalk='#d4dfe2',slate='#aabfc9',shadow='#899fae';
  const regions=['Shoulders and chest','Waist and pelvis','Thighs'];
  function scene(){
    const parts=[];
    // Contours run from the bottom upwards. The view renderer shares the vest camera.
    function shape(name,group,color,rings){
      const n=40,positions=[],indices=[];
      for(const [y,w,d,z=0,x=0] of rings){
        for(let i=0;i<n;i++){
          const a=i*2*Math.PI/n;
          positions.push(x+w*Math.sin(a),y+162,d*Math.cos(a)+z);
        }
      }
      for(let j=0;j<rings.length-1;j++)for(let i=0;i<n;i++){
        const a=j*n+i,b=j*n+(i+1)%n;
        indices.push(a,b,a+n,a+n,b,b+n);
      }
      for(const j of [0,rings.length-1]){
        const [y,,,z=0,x=0]=rings[j],k=positions.length/3;
        positions.push(x,y+162,z);
        for(let i=0;i<n;i++){
          const a=j*n+i,b=j*n+(i+1)%n;
          if(j)indices.push(k,a,b);
          else indices.push(k,b,a);
        }
      }
      const normals=positions.map(()=>0);
      for(let i=0;i<indices.length;i+=3){
        const [a,b,c]=indices.slice(i,i+3).map(k=>k*3);
        const diff=k=>[0,1,2].map(j=>positions[k+j]-positions[a+j]);
        const [x,y,z]=diff(b),[u,v,w]=diff(c);
        const m=[y*w-z*v,z*u-x*w,x*v-y*u],l=Math.hypot(...m);
        for(const k of [a,b,c])for(let j=0;j<3;j++)normals[k+j]+=m[j]/l;
      }
      for(let i=0;i<normals.length;i+=3){
        const l=Math.hypot(normals[i],normals[i+1],normals[i+2]);
        for(let j=0;j<3;j++)normals[i+j]/=l;
      }
      parts.push({name,group,color,positions,normals,indices});
    }
    const figure=(name,color,rings)=>shape(name,'Mannequin',color,rings);
    figure('Head',chalk,[[233,12,14,11],[237,19,22,9],[254,27,31,5],
      [271,32,36,2],[293,33,36],[306,29,32],[315,21,24],[321,10,12],[322,4,6]]);
    figure('Neck',slate,[[191,24,24],[209,22,21],[228,19,19],[251,22,21]]);
    figure('Body',chalk,[[-28,36,30,-4],[-20,57,38,-5],[1,64,43,-4],
      [31,62,40],[59,54,35],[87,55,37],[113,65,42],[146,77,48,3],
      [170,83,47,2],[184,85,40],[195,75,33,-1],[203,51,29],[211,24,22]]);
    const band=(name,group,color,y,w,d,h,x=0,z=0)=>shape(name,group,color,[
      [y-h/2,w-2,d-2,z,x],[y-h/2+1,w,d,z,x],[y+h/2-1,w,d,z,x],[y+h/2,w-2,d-2,z,x]]);
    for(const s of [-1,1]){
      const side=s<0?'L ':'R ';
      const mirror=rows=>rows.map(([y,w,d,z,x])=>[y,w,d,z,s*x]);
      figure(side+'upper arm',slate,mirror([[52,16,15,-4,119],[70,20,20,-6,115],
        [126,24,25,-1,100],[162,29,30,0,88],[181,24,24,0,86],[192,12,12,0,82]]));
      figure(side+'forearm',chalk,mirror([[-39,12,12,17,138],[-15,15,14,12,134],
        [31,20,20,0,125],[54,18,18,-3,120],[64,15,15,-4,118]]));
      figure(side+'hand',slate,mirror([[-93,5,8,27,145],[-85,10,14,24,144],
        [-63,13,19,20,142],[-48,12,17,18,140],[-34,11,11,17,138]]));
      figure(side+'thumb',slate,mirror([[-71,4,5,38,131],[-60,6,7,35,130],[-47,6,9,28,136]]));
      figure(side+'upper leg',chalk,mirror([[-151,23,26,4,48],[-141,25,29,4,48],
        [-111,27,32,2,46],[-74,32,39,0,41],[-36,35,42,-2,36],[-3,34,40,-4,31],[15,28,33,-5,29]]));
      figure(side+'knee',slate,mirror([[-175,19,21,0,49],[-153,23,25,4,48],[-136,22,25,5,48]]));
      figure(side+'lower leg',chalk,mirror([[-298,14,16,-4,57],[-266,15,18,-6,56],
        [-212,23,28,-9,53],[-190,24,27,-7,51],[-165,20,22,0,49],[-157,19,22,1,49]]));
      figure(side+'foot',shadow,mirror([[-322,18,42,19,59],[-319,20,46,19,59],
        [-309,20,45,19,59],[-303,18,32,8,58],[-291,15,19,-4,57],[-285,14,16,-4,57]]));
      shape(side+'shoulder zone',regions[0],navy,mirror([[49,11,36,0,31],[86,12,41,0,34],
        [124,13,48,1,40],[154,14,51,1,46],[181,14,45,-1,51],[200,13,34,-1,49],
        [209,11,23,0,47],[212,8,14,0,46]]));
      shape(side+'upper colour panel',regions[0],warm,mirror([[87,6,4,40,34],[122,7,5,49,40],
        [153,8,5,53,46],[180,8,6,44,51],[201,7,6,31,49],[210,6,5,15,46]]));
      shape(side+'back colour panel',regions[0],warm,mirror([[88,6,4,-40,34],
        [123,7,5,-47,40],[155,8,5,-50,46],[180,8,5,-45,51],[201,7,5,-31,49],[210,6,5,-15,46]]));
      shape(side+'pelvis zone',regions[1],blue,mirror([[-52,14,39,-1,57],[-22,14,40,-2,56],
        [6,14,39,-2,55],[33,12,35,0,52],[55,11,32,0,48]]));
      band(side+'thigh zone',regions[2],navy,-51,39,47,30,s*38,-1);
      band(side+'lower accent',regions[2],cool,-50,40,48,13,s*38,-1);
    }
    band('Chest zone',regions[0],blue,131,80,54,18,0,2);
    band('Chest accent',regions[0],warm,131,81,55,7,0,2);
    band('Pelvic band',regions[1],navy,44,73,49,45);
    band('Pelvic stripe',regions[1],blue,44,75,51,24);
    band('Waist accent',regions[1],cool,44,76,52,8);
    return parts;
  }
  return {scene,regions};
})();
if(typeof module!=='undefined')module.exports=bodyMap;
