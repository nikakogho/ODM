'use strict';
// The span from the first bend to the wall is unchanged for this screen.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {profiles}=require('../project/rig-profiles'),m=require('../desk/rig-model');
const {shape}=require('./guided_fit'),{occupied}=require('./nine_bends'),{drawing}=require('./nine_lower');
const {dot,mix,sub,mul,add,len}=m;
const axis=(v,M)=>M.map(a=>dot(a,v));

function route({f,via,segments},option,upper){
  const links=[];
  let length=0;
  for(let j=0;j<2;j++){
    const sign=j?1:-1,low=segments[5*j+3],high=segments[5*j+4];
    for(const project of upper?[false,true]:[false]){
      const a=upper?mix(via[j],project?f.contacts[j]:low[1],option[0]):low[0];
      const b=upper?(project?f.contacts[j+2]:high[1]):via[j];
      const shift=upper?[sign*option[1],0,0]:[sign*option[0],0,option[1]];
      const mid=add(mix(a,b,upper ? .4 : .2),shift);
      const points=len(shift)>0?[a,mid,b]:[a,b];
      for(let k=1;k<points.length;k++){
        const start=axis(points[k-1],f.upper),end=axis(points[k],f.upper),v=sub(end,start);
        assert.ok(len(v)>1);
        if(!project)length+=len(v);
        links.push({a:start,b:end,v,sq:dot(v,v),bit:upper?4:8});
      }
    }
  }
  return {links,length};
}

function run({payload,baseline,upper,lower}){
  const {id,kg,trial,groups}=payload;
  const profile=profiles.find(p=>p.id===id),model=shape(profile,64);
  const options=[lower.map(v=>route(trial,v,false)),upper.map(v=>route(trial,v,true))];
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.radiusSq=(Math.max(...p.points.map(x=>len(sub(x,p.centre))))+1e-5)**2;
  }
  const results=groups.map(({label,rows})=>{
    const ref=baseline.results.find(g=>g.label===label).records;
    const codes=new Map(ref.map(x=>[x.index*4+x.mode,x.code]));
    const residual=[];
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const code=codes.get(row.index*4+mode)||0;
      if(code<0){residual.push({mode,wall:true});continue;}
      assert.equal(code&48,0);
      const items=drawing({...row,mode},profile,model);
      for(const part of items)part.centre=part.axes.reduce((q,u,i)=>add(q,mul(u,part.p.centre[i])),part.o);
      const hits=options.map(list=>list.map(x=>+!!occupied(items,x.links)));
      assert.equal(hits[0][0]*8+hits[1][0]*4,code&12);
      if(hits.some(v=>v.includes(1)))residual.push({mode,hits});
    }
    return {label,n:rows.length,residual};
  });
  return {kg,shape:id,results,delta:options.map(list=>list.map(x=>x.length-list[0].length))};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,route};
