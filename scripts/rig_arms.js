'use strict';

// Drawing sensitivity only. The yokes, body pose, hands and all joint centres stay fixed.
const fs=require('node:fs');
const path=require('node:path');
const model=require('../desk/rig-model');
const bands=require('../desk/rig-bands');
const {audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles.json');
const {poses}=require('../project/rig-poses.json');
const baseline=require('../project/rig-bands.json');

const factors={narrow:0.85,original:1,wide:1.15};
const options={ratio:1.2,iterations:12,resolution:28};
const left='L yoke',right='R yoke';

function resize(mesh,frame,factor){
  if(!Number.isFinite(factor)||factor<=0)throw Error('Invalid radius factor');
  if(factor===1)return mesh;
  const {o,y}=frame;
  const p=mesh.positions.slice();
  for(let i=0;i<p.length;i+=3){
    const local=model.sub(p.slice(i,i+3),o);
    const radial=model.sub(local,model.mul(y,model.dot(y,local)));
    for(let k=0;k<3;k++)p[i+k]+=(factor-1)*radial[k];
  }
  return {...mesh,positions:p};
}

function bodyAt(body,g,factor){
  const frames=new Map();
  for(const {side,arm,fore} of g.sides){
    frames.set(side+' arm',arm);
    frames.set(side+' forearm',fore);
  }
  if(body.filter(b=>frames.has(b.name)).length!==4)throw Error('Expected four arm meshes');
  return body.map(b=>frames.has(b.name)?resize(b,frames.get(b.name),factor):b);
}

function inspect(zones,body){
  const hits=audit(zones,body);
  if(hits.degenerate.length)throw Error('Degenerate mesh in arm comparison');
  const region=new Set(hits.body);
  const yokes=zones.filter(z=>z.name===left||z.name===right);
  const target=new Set(), pairs=new Set();
  if(region.has(left)||region.has(right)){
    for(const part of body){
      for(const name of audit(yokes,[part]).body){
        target.add(part.name);
        pairs.add(name+' / '+part.name);
      }
    }
  }
  return {region,target,pairs};
}

function cases(p,q,ref){
  const scene=bands.simulate(p,q,options,ref);
  const g=model.shape(p,q,options.ratio),zones=scene.zones.filter(bands.primary);
  const result={profile:p.id,pose:q.id};
  for(const [name,factor] of Object.entries(factors))
    result[name]=inspect(zones,bodyAt(scene.body,g,factor));
  return result;
}

function tally(rows,predicate){
  let narrow=0,original=0,wide=0,persist=0,narrowRemoved=0,narrowAdded=0,wideRemoved=0,wideAdded=0;
  for(const row of rows){
    const a=!!predicate(row.narrow),b=!!predicate(row.original),c=!!predicate(row.wide);
    narrow+=a;original+=b;wide+=c;persist+=a&&b&&c;
    narrowRemoved+=b&&!a;narrowAdded+=a&&!b;
    wideRemoved+=b&&!c;wideAdded+=c&&!b;
  }
  return {narrow,original,wide,persist,sensitive:original-persist,narrowRemoved,narrowAdded,
          wideRemoved,wideAdded};
}

function summarize(rows){
  const check=predicate=>tally(rows,predicate);
  const any=x=>x.region.has(left)||x.region.has(right);
  function perKey(field){
    const keys=new Set(rows.flatMap(row=>Object.keys(factors).flatMap(k=>[...row[k][field]])));
    return Object.fromEntries([...keys].sort().map(name=>[name,check(x=>x[field].has(name))]));
  }
  const poseIds=[...new Set(rows.map(r=>r.pose))];
  const byPose=Object.fromEntries(poseIds.map(id=>[id,tally(rows.filter(r=>r.pose===id),any)]));
  return {n:rows.length,anyYoke:check(any),left:check(x=>x.region.has(left)),
          right:check(x=>x.region.has(right)),both:check(x=>x.region.has(left)&&x.region.has(right)),
          anyBand:check(x=>x.region.size>0),byRegion:perKey('region'),byTarget:perKey('target'),
          byPair:perKey('pairs'),byPose};
}

function report(){
  if(profiles.length!==13||poses.length!==16)throw Error('Unexpected case grid');
  const stationary=[],moving=[];
  for(const p of profiles){
    const ref=bands.reference(p,options.ratio);
    stationary.push(cases(p,model.standing(),ref));
    for(const q of poses)moving.push(cases(p,q,ref));
  }
  const result={scope:'Arm radius sensitivity of shaped primary bands against body surfaces.',
                factors,options,standing:summarize(stationary),pooled:summarize(moving)};
  for(const key of ['standing','pooled']){
    const here=result[key],expected=baseline[key];
    if(here.n!==expected.n||here.anyBand.original!==expected.next.counts.band)
      throw Error('Shaped-band baseline changed');
    for(const name of [left,right,'Chest','Waist','L thigh band','R thigh band']){
      if((here.byRegion[name]?.original??0)!==(expected.next.parts[name]??0))
        throw Error('Shaped-band baseline changed at '+name);
    }
  }
  return result;
}

if(require.main===module)
  fs.writeFileSync(path.resolve(__dirname,'../project/rig-arms.json'),JSON.stringify(report(),null,2)+'\n');
module.exports={resize,bodyAt,tally,report};
