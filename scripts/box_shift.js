'use strict';
// Translate the two abstract boxes as a unit. Rotate about their shared midpoint.
const m=typeof module==='undefined'?rigModel:require('../desk/rig-model');
function change(pair,scale,axis,deg,rear,extra=0){
  const pivot=m.mix(pair[0].center,pair[1].center,.5);
  const direction=pair[0].axes[axis],angle=deg*Math.PI/180;
  const s=Math.sin(angle),c=Math.cos(angle);
  const rotate=v=>m.add(m.add(m.mul(v,c),m.mul(m.cross(direction,v),s)),
                         m.mul(direction,(1-c)*m.dot(direction,v)));
  const center=m.sub(pivot,m.mul(pair[0].axes[2],rear/scale));
  return pair.map(b=>({...b,center:m.add(center,rotate(m.sub(b.center,pivot))),
    half:b.half.map(x=>x+extra/scale),axes:b.axes.map(rotate)}));
}
function radius(pair,scale){
  const [x,y,z]=pair[0].half;
  const span=m.len(m.sub(pair[1].center,pair[0].center))/2;
  return Math.hypot(span+x,y,z)*scale;
}
const pad=(r,deg,shift)=>shift+2*r*Math.sin(deg*Math.PI/360);
module.exports={change,radius,pad};
