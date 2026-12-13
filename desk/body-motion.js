// A kinematic comparison in the illustration's sagittal plane. No force model.
const bodyMotion=(()=>{
  const map=typeof module==='undefined'?bodyMap:require('./body-map');
  const base=map.scene(),rad=Math.PI/180;
  const names=['Torso','Left thigh','Right thigh'];
  const layouts={fixed:'One piece',free:'Separate',half:'Half turn',linked:'Linked',fit:'Refit each pose'};
  function pose(plan,frame){
    const steps=plan.samples_per_interval,list=plan.poses_deg;
    if(!Number.isFinite(frame)||frame<0||frame>steps*(list.length-1))throw Error('Frame out of range');
    const i=Math.min(list.length-2,Math.floor(frame/steps)),u=frame/steps-i,t=u*u*(3-2*u);
    const mix=(a,b)=>Array.isArray(a)?a.map((v,j)=>mix(v,b[j])):a+(b-a)*t;
    return Object.fromEntries(Object.keys(list[i]).map(k=>[k,k==='label'?
      list[t<.5?i:i+1].label:mix(list[i][k],list[i+1][k])]));
  }
  function proportions(p,ref){
    const h=p.stature/ref.stature;
    const ratio=k=>p[k]/ref[k]/h;
    const torso=ratio('torso'),waist=ratio('waist'),thigh=ratio('thigh');
    if(![h,torso,waist,thigh].every(v=>v>0&&Number.isFinite(v)))throw Error('Invalid proportions');
    // Normalize all heights to the viewport. Offset the head and arms with the shoulders.
    const y=v=>v<59?59+(v-59)*(1-155*(torso-1)/381):v<=214?59+(v-59)*torso:v+155*(torso-1);
    return {waist,thigh,y,height:y(322)-y(-322)};
  }
  // Planar rigid transforms on [vertical, forward]. Compose parent after child.
  const turn=(a,y=0,z=0)=>{
    const c=Math.cos(a),s=Math.sin(a);
    return {c,s,u:y-c*y+s*z,v:z-s*y-c*z};
  };
  const move=({c,s,u,v},[y,z])=>[c*y-s*z+u,s*y+c*z+v];
  const chain=(a,b)=>{
    const [u,v]=move(a,[b.u,b.v]);
    return {c:a.c*b.c-a.s*b.s,s:a.s*b.c+a.c*b.s,u,v};
  };
  const error=(points,a,b)=>Math.sqrt(points.reduce((sum,p)=>{
    const [y,z]=move(a,p),[Y,Z]=move(b,p);
    return sum+(y-Y)**2+(z-Z)**2;
  },0)/points.length);
  // Group weights do not depend on the number of sampled landmarks.
  function register(groups){
    const rows=groups.flatMap(([points,target,weight])=>points.map(p=>
      [...p,...move(target,p),weight/points.length]));
    const total=rows.reduce((s,r)=>s+r[4],0);
    const [y,z,Y,Z]=[0,1,2,3].map(i=>rows.reduce((s,r)=>s+r[4]*r[i],0)/total);
    let dot=0,cross=0;
    for(const [a,b,A,B,w] of rows){
      dot+=w*((a-y)*(A-Y)+(b-z)*(B-Z));
      cross+=w*((a-y)*(B-Z)-(b-z)*(A-Y));
    }
    const t=turn(Math.atan2(cross,dot)),[u,v]=move(t,[y,z]);
    return {...t,u:Y-u,v:Z-v};
  }
  function panels(pose,size){
    const {y,waist,thigh}=size;
    const pair=(h,d,scale,z=0)=>[-1,1].map(s=>[y(h),(z+s*d)*scale]);
    return [pose.torso,-pose.hip[0],-pose.hip[1]].map((deg,i)=>{
      const angle=deg*rad,axis=i?[y(-3),-4*thigh]:[y(59),0];
      return {name:names[i],angle,axis,target:turn(angle,...axis),
        body:i?pair(-51,47,thigh,-1):pair(131,54,1,2),
        edge:i?pair(-36,39,thigh,-1):pair(49,36,waist),
        checkBody:i?pair(-65,47,thigh,-1):pair(181,45,1,-1),
        checkEdge:i?pair(-36,28,thigh,-1):pair(49,25,waist)};
    });
  }
  const still=turn(0);
  function evaluate(pose,size,layout,ratios,weight=1){
    return panels(pose,size).map((p,i)=>{
      let transform;
      switch(layout){
        case 'fixed':transform=still;break;
        case 'free':transform=p.target;break;
        case 'half':transform=turn(.5*p.angle,...p.axis);break;
        case 'linked':transform=turn(ratios[i]*p.angle,...p.axis);break;
        case 'fit':transform=register([[p.body,p.target,1],[p.edge,still,weight]]);break;
        default:throw Error('Unknown layout');
      }
      return {name:p.name,transform,target:p.target,
        body:100*error(p.checkBody,transform,p.target)/size.height,
        edge:100*error(p.checkEdge,transform,still)/size.height};
    });
  }
  function scene(pose,size,results,revision='original'){
    if(!['original','straight','blend'].includes(revision))throw Error('Unknown revision');
    const {y,waist,thigh}=size,torso=results[0].target;
    const sides=pose.hip.map((_,j)=>{
      const leg=results[j+1].target;
      const shin=chain(leg,turn(rad*pose.knee[j],y(-153),4*thigh));
      const arm=chain(torso,turn(-rad*pose.reach[j],y(165),0));
      const hand=chain(arm,turn(-rad*pose.elbow[j],y(58),-4));
      return {leg,shin,arm,hand,foot:chain(shin,turn(rad*(pose.hip[j]-pose.knee[j]),y(-292),-4))};
    });
    return base.map(part=>{
      const {name,group}=part,j=Number(name.startsWith('R ')),side=sides[j];
      let t=still;
      if(group===map.regions[0])t=results[0].transform;
      else if(group===map.regions[2])t=results[j+1].transform;
      else if(/Head|Neck/.test(name))t=torso;
      else if(/upper arm/.test(name))t=side.arm;
      else if(/forearm|thumb|hand/.test(name))t=side.hand;
      else if(/upper leg/.test(name))t=side.leg;
      else if(/lower leg|knee/.test(name))t=side.shin;
      else if(/foot/.test(name))t=side.foot;
      const pos=part.positions,n=part.normals,positions=[],normals=[];
      const upperLeg=/upper leg/.test(name)||group===map.regions[2];
      for(let k=0;k<pos.length;k+=3){
        const h=pos[k+1]-162;
        const middle=group===map.regions[1]||name==='Body'||group===map.regions[0];
        const scale=upperLeg?thigh:middle?1+(waist-1)*Math.min(1,Math.max(0,(131-h)/72)):1;
        const x0=upperLeg?(j?38:-38):0;
        const transform=name==='Body'&&h>=59?torso:t;
        const {c,s,u,v}=transform;
        // Reuse the neighbouring ring's outline on both end rows of the
        // thigh shell. The original bevel cuts into the resting mannequin.
        let r=k;
        if(revision!=='original'&&name.endsWith('thigh zone')&&k<480){
          if(k<120)r+=120;
          if(k>=360)r-=120;
        }
        const a=y(h),b=pos[r+2]*scale;
        let Y=c*a-s*b+u,Z=s*a+c*b+v;
        const lower=name.endsWith('pelvis zone'),upper=name.endsWith('shoulder zone');
        if(revision==='blend'&&(lower||upper)){
          // A visual interpolation, with no material or force constraint.
          const q=lower?side.leg:torso;
          const mix=Math.max(0,Math.min(1,lower?(33-h)/69:(h-49)/75));
          Y=a+mix*(q.c*a-q.s*b+q.u-a);
          Z=b+mix*(q.s*a+q.c*b+q.v-b);
        }
        positions.push(x0+(pos[r]-x0)*scale,Y+162,Z);
        normals.push(n[k],c*n[k+1]-s*n[k+2],s*n[k+1]+c*n[k+2]);
      }
      return {...part,positions,normals};
    });
  }
  // Extra sensitivity on the separate layout only. Rotate each entire leg
  // in its pitched frame. The pelvis, torso and opposite leg stay independent.
  function step(pose,size,degrees){
    const parts=scene(pose,size,evaluate(pose,size,'free'),'straight');
    if(!degrees)return parts;
    for(const part of parts){
      if(!/^[LR] (upper leg|knee|lower leg|foot|thigh zone|lower accent)$/.test(part.name))continue;
      const j=Number(part.name.startsWith('R')),side=j?1:-1;
      const a=side*degrees*rad*Math.min(1,pose.hip[j]/72);
      if(!a)continue;
      const c=Math.cos(-pose.hip[j]*rad),s=Math.sin(-pose.hip[j]*rad);
      const ca=Math.cos(a),sa=Math.sin(a);
      for(const array of [part.positions,part.normals]){
        const point=array===part.positions;
        const X=point?31*side:0,Y=point?size.y(-3)+162:0,Z=point?-4*size.thigh:0;
        for(let k=0;k<array.length;k+=3){
          const x=array[k]-X,y=array[k+1]-Y,z=array[k+2]-Z;
          const p=c*y+s*z,q=-s*y+c*z,b=sa*x+ca*p;
          array[k]=X+ca*x-sa*p;
          array[k+1]=Y+c*b-s*q;
          array[k+2]=Z+s*b+c*q;
        }
      }
    }
    return parts;
  }
  return {pose,proportions,turn,move,chain,register,error,panels,evaluate,scene,step,layouts};
})();
if(typeof module!=='undefined')module.exports=bodyMotion;
