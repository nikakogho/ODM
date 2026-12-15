'use strict';
// Virtual surface screen. Rows run from the knee side to the pelvis side.
const fs=require('node:fs'),m=require('../desk/rig-model'), {poses}=require('../project/rig-poses');
const {crossingFaces,audit}=require('./rig_audit');
const chest=require('./nine_chest_dip'), boxes=require('./nine_boxes');
const bands=require('../desk/rig-bands'), {reference}=require('../desk/belt-curve');
const {vertex}=require('../desk/waist-rims'), {check}=require('../desk/chest-rim');
const frames=turns=>[m.standing(),poses.find(q=>q.id==='right-step'),...turns];
const band=(scene,s)=>scene.zones.find(z=>z.name===s+' thigh band');
const part=(scene,name)=>scene.body.find(z=>z.name===name);
const sign=s=>s==='R'?1:-1;
const outside=(s,i,n)=>sign(s)*Math.sin(2*Math.PI*i/n);

function trace(scene){
  const thighs=!!crossingFaces(part(scene,'L thigh'),[part(scene,'R thigh')]).length;
  const hits=[];
  for(const s of ['L','R']){
    const b=band(scene,s), n=b.positions.length/12;
    const faces=crossingFaces(b,[part(scene,'Pelvis')]);
    if(!faces.length)continue;
    const strips=new Set(), columns=new Set();
    for(const f of faces){
      const ids=b.indices.slice(f*3,f*3+3);
      strips.add(Math.floor(Math.min(...ids)/n));
      for(const i of ids)columns.add(i%n);
    }
    hits.push({s,lower:strips.has(0),middle:strips.has(1),upper:strips.has(2),
               maxOuter:Math.max(...[...columns].map(i=>outside(s,i,n)))});
  }
  return {thighs,hits};
}
function area(b){
  let total=0;
  for(let i=0;i<b.indices.length;i+=3){
    const [a,c,d]=b.indices.slice(i,i+3).map(j=>vertex(b,j));
    total+=m.len(m.cross(m.sub(c,a),m.sub(d,a)))/2;
  }
  return total;
}
// Change both upper rows by the same amount on the inner side only.
// Keep the outer half, the centre-plane outline and both lower rows.
function dip(scene,g){
  const zones=scene.zones.slice(), loss=[];
  let maxShift=0;
  for(const {side:s,thigh:t} of g.sides){
    const b=band(scene,s), n=b.positions.length/12, positions=b.positions.slice();
    const mid=m.bandCenter(.5);
    if(![28,56].includes(n))throw Error('Unexpected grid');
    const hip=scene.panels.find(v=>v.name===s+' hip');
    for(let j=0;j<5;j++){
      if(!(sign(s)*m.dot(m.sub(vertex(hip,j),t.o),t.x)>0))throw Error('Hip end on changed side');
    }
    for(let i=0;i<n;i++){
      const w=m.clamp((-outside(s,i,n)-.5)/.3);
      const delta=6.5*w*w*(3-2*w);
      maxShift=Math.max(maxShift,delta);
      for(const j of [2,3]){
        const k=j*n+i, before=vertex(b,k), after=m.sub(before,m.mul(t.y,delta));
        if(!(m.dot(m.sub(after,t.o),t.y)>mid))throw Error('Lost centre section');
        if(delta)for(let c=0;c<3;c++)positions[3*k+c]=after[c];
      }
    }
    const next={...b,positions};
    zones[zones.indexOf(b)]=next;
    loss.push(100*(1-area(next)/area(b)));
  }
  const changed={...scene,zones};
  return {changed,loss,maxShift,joinError:check(changed)};
}

function measure(p,q,scene,items){
  const result=chest.measure(p,q,scene,items), extra=[];
  const other=scene.zones.filter(v=>bands.primary(v)&&!v.name.endsWith('thigh band')&&v.name!=='Chest');
  for(const s of ['L','R']){
    const b=band(scene,s), a=audit([b],[]);
    if(a.degenerate.length)throw Error('Degenerate thigh band');
    if(a.self.length){
      const label=b.name+' / fold';
      result.fold.push(label);
      extra.push(label);
    }
    for(const v of [...scene.panels,...other]){
      if(crossingFaces(b,[v]).length)extra.push(b.name+' / '+v.name);
    }
  }
  // Existing panel-to-band overlaps, if any, belong to a separate screen.
  return {...result,extra};
}
function screen(p,turns){
  const flat=boxes.layout('flat'),depth=boxes.setting(p)+10,items=boxes.place(flat,depth);
  const out={depth};
  for(const n of [28,56]){
    const w=reference(p,n);
    out[n]=frames(turns).map(q=>{
      const base=boxes.drawing(p,q,n,w,.5), g=m.shape(p,q);
      const scene=chest.change(base,g,10.5).scene;
      const {thighs,hits}=trace(scene);
      if(hits.some(v=>v.lower||v.maxOuter>=0||!v.upper))throw Error('Trace outside candidate arc');
      const {changed,loss,maxShift,joinError}=dip(scene,g);
      const before=measure(p,q,scene,items), after=measure(p,q,changed,items);
      for(const s of ['L','R']){
        if(hits.some(v=>v.s===s)!==before.harness.includes(s+' thigh band / Pelvis'))
          throw Error('Changed trace count');
      }
      return {thighs,hits,loss,maxShift,joinError,before,after};
    });
  }
  return out;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>screen(p,turns))));
}
module.exports={trace,dip,measure,screen};
