'use strict';
// Hold the near-wall torso pose fixed. Move the bend and both upper link starts together.
const assert=require('node:assert/strict'),fs=require('node:fs');
const m=require('../desk/rig-model'),{profiles}=require('../project/rig-profiles');
const {shape}=require('./guided_fit'),{paths}=require('./nine_elbow'),{drawing}=require('./nine_lower');
const {hit}=require('./waist_route'),{inside}=require('./pull_occupancy');
const {dot,sub,len,mix,add,mul,clamp}=m;

function links(trial,via){
  const moved={...trial,via:[[-via[0],via[1],via[2]],via]};
  const parts=paths(moved,0).filter(x=>['bend','lower','lowerProjected','upper','upperProjected'].includes(x.name));
  return parts.map(({a,b,name})=>{
    const v=sub(b,a),length=len(v);
    assert.ok(length>1);
    return {a,b,v,sq:dot(v,v),length,bit:name.startsWith('upper')?4:8,
            projected:name.endsWith('Projected')};
  });
}

function occupied(items,parts){
  let mask=0;
  for(const {o,axes,p,centre} of items){
    const local=q=>axes.map(u=>dot(u,sub(q,o)));
    for(const link of parts){
      if(mask&link.bit)continue;
      const {a,b,v,sq}=link;
      const t=clamp(dot(v,sub(centre,a))/sq);
      const delta=sub(centre,add(a,mul(v,t)));
      if(dot(delta,delta)>p.radiusSq)continue;
      const start=local(a);
      if(hit(p.solid,start,local(b))||inside(p,start))mask|=link.bit;
    }
  }
  return mask;
}

function run({kg,id,trial,options,groups}){
  assert.equal(trial.branch,1.9);
  assert.deepEqual(options[0],trial.via[1]);
  const profile=profiles.find(x=>x.id===id),model=shape(profile,64);
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.radiusSq=(Math.max(...p.points.map(x=>len(sub(x,p.centre))))+1e-5)**2;
  }
  const choices=options.map(via=>links(trial,via));
  const lengths=choices.map(set=>set.reduce((a,x)=>a+(x.projected?0:x.length),0));
  const results=groups.map(({label,rows})=>{
    const counts=options.map(()=>Array.from({length:4},()=>({blocked:0,low:0,high:0,added:0,removed:0,clean:0})));
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const items=drawing({...row,mode},profile,model);
      for(const part of items)part.centre=part.axes.reduce((q,u,i)=>add(q,mul(u,part.p.centre[i])),part.o);
      const ref=row.control[mode];
      for(const [j,set] of choices.entries()){
        const mask=occupied(items,set);
        if(j===0)assert.equal(mask,ref&12);
        const after=!!(mask|(ref&48)),before=ref>0;
        const d=counts[j][mode];
        if(mask&4)d.high++;
        if(mask&8)d.low++;
        if(after)d.blocked++;
        if(after&&!row.flag)d.clean++;
        if(after&&!before)d.added++;
        if(!after&&before)d.removed++;
      }
    }
    return {label,n:rows.length,counts};
  });
  return {kg,shape:id,lengths,results};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,links,occupied};
