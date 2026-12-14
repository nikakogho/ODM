'use strict';
// Postprocess the same Lower bands geometry for every menu. No material model.
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const model=require('../desk/rig-model'),bands=require('../desk/rig-bands'),gear=require('../desk/fixed');
const {score}=require('./rig_bands'),{distribution}=require('./rig_adjust');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const root=path.resolve(__dirname,'..');
const rules=['fixed','linked3','linked9','split3','continuous','individual'];
const options={levels:[.9,1,1.1],fine:Array.from({length:9},(_,i)=>(900+i*25)/1000),
  reference:'middle',ratio:1.2,normalizedHeight:640,epsilon:1e-8,layout:bands.combined};
const inputs=['scripts/band_settings.js','scripts/rig_adjust.js','scripts/rig_bands.js','scripts/rig_audit.js',
  'desk/rig-model.js','desk/rig-panels.js','desk/rig-bands.js','desk/fixed.js','desk/carried.js',
  'project/rig-profiles.json','project/rig-poses.json','project/combined.json'];
function hashes(){
  return Object.fromEntries(inputs.map(f=>[f,createHash('sha256').update(fs.readFileSync(path.join(root,f))).digest('hex')]));
}

function paths(panels){
  return panels.flatMap(({name,family,positions:v})=>{
    if(v.length!==135)throw Error('Unexpected mesh dimensions');
    return Array.from({length:5},(_,column)=>{
      const points=Array.from({length:9},(_,row)=>v.slice(15*row+3*column,15*row+3*column+3));
      const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
      const chord=distance(points[0],points[8]);
      const segments=points.slice(1).map((point,i)=>distance(points[i],point));
      const path=segments.reduce((a,b)=>a+b,0);
      if(!(chord>0&&path+options.epsilon>=chord))throw Error('Invalid column');
      return {panel:name,family,column,chord,path,segments};
    });
  });
}

function measure(p,q,ref,boxes){
  const scene=bands.shoulders(bands.simulate(p,q,options.layout,ref),model.shape(p,q),-1);
  const {flags}=score(scene);
  const hits=gear.inspect(scene,model.shape(p,q),boxes,gear.sample(scene),'pivot',gear.scale(p));
  const edges=scene.panels.flatMap(({name,family,positions:v},n)=>ref[n].map(({i,j,distance})=>{
    const length=Math.hypot(v[i]-v[j],v[i+1]-v[j+1],v[i+2]-v[j+2]);
    if(!Number.isFinite(length)||length<=0)throw Error('Invalid edge');
    if(q.id==='stand'&&Math.abs(length-distance)>options.epsilon)throw Error('Unexpected standing reference');
    return {panel:name,family,i:i/3,j:j/3,d:length*p.stature/options.normalizedHeight};
  }));
  if(edges.length!==840)throw Error('Incomplete panel grid');
  return {profile:p.id,pose:q.id,edges,paths:paths(scene.panels),
    harness:flags.any,gear:hits.some(h=>h.body.length||h.harness.length),
    viewerPeak:Math.max(...scene.scores.flatMap(s=>[s.elongation,s.shortening]))};
}

function scaleFor(ratios,levels){
  const low=Math.min(...ratios),high=Math.max(...ratios);
  if(!(low>0&&Number.isFinite(high)))throw Error('Invalid scale range');
  if(!levels)return (low+high)/2;
  const loss=s=>Math.max(1-low/s,high/s-1);
  return levels.reduce((a,b)=>loss(b)<loss(a)-options.epsilon?b:a);
}

function menu(neutral,base){
  const ratios=neutral.map((edge,i)=>{
    const other=base[i];
    if(['panel','family','i','j'].some(k=>edge[k]!==other[k]))throw Error('Edge order changed');
    return edge.d/other.d;
  });
  const linked=s=>({upper:s,lower:s});
  const split=levels=>Object.fromEntries(['upper','lower'].map(k=>
    [k,scaleFor(ratios.filter((_,i)=>base[i].family===k),levels)]));
  return {fixed:linked(1),linked3:linked(scaleFor(ratios,options.levels)),
    linked9:linked(scaleFor(ratios,options.fine)),split3:split(options.levels),
    continuous:split(),individual:null};
}

function evaluate(edges,targets){
  let peak=-1,absolute=0,index=-1;
  for(let i=0;i<edges.length;i++){
    const delta=Math.abs(edges[i].d-targets[i]);
    const percent=100*delta/targets[i];
    if(!Number.isFinite(percent))throw Error('Invalid discrepancy');
    if(percent>peak){peak=percent;index=i}
    absolute=Math.max(absolute,delta);
  }
  return {peak,absolute,index};
}

// Even with access to all poses and one free target per edge, the two extreme
// observations force a relative error of at least (high-low)/(high+low).
function bound(frames){
  let worst={percent:-1};
  for(const [k,{panel,i,j}] of frames[0].edges.entries()){
    const sizes=frames.map(row=>row.edges[k].d);
    const lo=Math.min(...sizes),hi=Math.max(...sizes),percent=100*(hi-lo)/(hi+lo);
    if(percent>worst.percent)worst={percent,panel,i,j,shortest:frames[sizes.indexOf(lo)].pose,
      longest:frames[sizes.indexOf(hi)].pose,ratio:hi/lo};
  }
  return worst;
}

function pathCheck(frames,floor){
  const columns=frames[0].paths.map(({panel,family,column},k)=>{
    const result={panel,family,column};
    for(const key of ['path','chord']){
      const values=frames.map(row=>row.paths[k][key]);
      const low=Math.min(...values),high=Math.max(...values);
      result[key]={percent:100*(high-low)/(high+low),ratio:high/low,
        shortest:frames[values.indexOf(low)].pose,longest:frames[values.indexOf(high)].pose};
    }
    return result;
  });
  const worst={};
  for(const family of ['upper','lower']){
    const candidates=columns.filter(c=>c.family===family);
    worst[family]=candidates.reduce((a,b)=>a.path.percent>b.path.percent?a:b);
  }
  if(floor.j-floor.i!==5)throw Error('Critical edge is not longitudinal');
  const idx=columns.findIndex(c=>c.panel===floor.panel&&c.column===floor.i%5);
  const row=Math.floor(floor.i/5),series={};
  const baseline=frames[0].paths[idx];
  for(const frame of frames){
    const p=frame.paths[idx];
    series[frame.pose]={segment:p.segments[row]/baseline.segments[row],
      path:p.path/baseline.path,chord:p.chord/baseline.chord};
  }
  const extremes=series[floor.longest].segment/series[floor.shortest].segment;
  if(Math.abs(extremes-floor.ratio)>options.epsilon)throw Error('Path and edge disagree');
  return {worst,critical:columns[idx],series};
}

function paired(rows,before,after,key='peak'){
  const diff=rows.map(row=>row[after][key]-row[before][key]);
  const better=diff.filter(x=>x < -options.epsilon).length,worse=diff.filter(x=>x>options.epsilon).length;
  return {better,worse,same:rows.length-better-worse};
}

function summarize(rows){
  const results={};
  for(const rule of rules){
    const worst=rows.reduce((a,b)=>b[rule].peak>a[rule].peak?b:a);
    const {panel,i,j}=worst.edges[worst[rule].index];
    results[rule]={percent:distribution(rows.map(r=>r[rule].peak)),
      absolute:distribution(rows.map(r=>r[rule].absolute)),
      worst:{profile:worst.profile,pose:worst.pose,panel,i,j},
      vsFixed:paired(rows,'fixed',rule)};
  }
  return {n:rows.length,harness:rows.filter(r=>r.harness).length,gear:rows.filter(r=>r.gear).length,results,
    threeToSplit:paired(rows,'linked3','split3'),
    nineToSplit:paired(rows,'linked9','split3'),nineToSplitAbsolute:paired(rows,'linked9','split3','absolute')};
}

function standing(p){
  const {drop,matchGap}=options.layout;
  const ref=bands.reference(p,options.ratio,drop,matchGap),boxes=gear.reference(p);
  return {ref,boxes,start:measure(p,model.standing(),ref,boxes)};
}
function report(){
  const sources=hashes();
  if(new Set(profiles.map(p=>p.id)).size!==13||profiles.length!==13||
    poses.length!==16||new Set(['stand',...poses.map(q=>q.id)]).size!==17)throw Error('Grid changed');
  const base=standing(profiles.find(p=>p.id===options.reference)).start.edges;
  const byBuild={},starts=[],moving=[];
  for(const p of profiles){
    const {ref,boxes,start}=standing(p);
    const settings=menu(start.edges,base);
    const targets=Object.fromEntries(rules.map(k=>[k,base.map(({d,family},i)=>
      settings[k]?d*settings[k][family]:start.edges[i].d)]));
    const frames=[start,...poses.map(q=>measure(p,q,ref,boxes))];
    for(const row of frames){
      for(const k of rules)row[k]=evaluate(row.edges,targets[k]);
      if(Math.abs(row.individual.peak-row.viewerPeak)>options.epsilon)throw Error('Viewer mismatch');
    }
    starts.push(start);
    moving.push(...frames.slice(1));
    const floor=bound(frames);
    for(const k of rules)if(Math.max(...frames.map(r=>r[k].peak))+options.epsilon<floor.percent)
      throw Error('Lower bound violated');
    byBuild[p.id]={settings,floor,columns:pathCheck(frames,floor),peaks:Object.fromEntries(frames.map(row=>
      [row.pose,rules.map(k=>row[k].peak)]))};
  }
  const viewer=require('../project/combined').viewer.original.combined,summary=summarize(moving);
  if(['gear','harness'].some(k=>summary[k]!==viewer[k].total))throw Error('Viewer controls changed');
  if(JSON.stringify(sources)!==JSON.stringify(hashes()))throw Error('Source changed');
  return {scope:'Fixed drawings. Peak panel edge mismatch in percent. Absolute differences in common drawing units only.',
    rules,options,sources,standing:summarize(starts),moving:summary,byBuild};
}
function serialize(result){
  return JSON.stringify(result,(_,v)=>typeof v==='number'?Number(v.toFixed(8)):v,2)+'\n';
}
if(require.main===module){
  if(!process.argv[2])throw Error('Specify a fresh output path');
  fs.writeFileSync(process.argv[2],serialize(report()),{flag:'wx'});
}
module.exports={options,rules,measure,scaleFor,menu,evaluate,bound,paired,standing,paths,pathCheck,report,serialize};
