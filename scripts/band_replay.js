'use strict';
// Only aggregate results leave this worker. Per-frame marker directions stay in memory.
const study=require('./band_settings'),fs=require('node:fs');
const {profiles}=require('../project/rig-profiles'),settings=require('../project/band-settings');
const original=require('../project/combined'),{distribution}=require('./rig_adjust');

function summarize(rows){
  const out={n:rows.length};
  for(const rule of ['linked3','linked9','split3','individual']){
    const values=rows.map(row=>row[rule].peak);
    const worst=rows[values.indexOf(Math.max(...values))];
    out[rule]={...distribution(values),aboveViewer:rows.filter(r=>r[rule].peak>r[rule].limit+1e-7).length,
      worstCase:{build:worst.build,clip:worst.clip,group:worst.group,panel:worst[rule].panel}};
  }
  for(const key of ['harness','gear'])out[key]=rows.filter(row=>row[key]).length;
  out.threeToSplit=study.paired(rows,'linked3','split3');
  out.nineToSplit=study.paired(rows,'linked9','split3');
  return out;
}

function verify(actual,expected){
  if(actual.n!==expected.n||['gear','harness'].some(k=>actual[k]!==expected.original.combined[k].total))
    throw Error('Changed motion controls');
}

function replay(p,frames){
  const {ref,boxes,start}=study.standing(p);
  const base=study.standing(profiles.find(a=>a.id===study.options.reference)).start.edges;
  const scales=study.menu(start.edges,base),saved=settings.byBuild[p.id];
  const rules=['linked3','linked9','split3','individual'],targets={},limits={};
  for(const k of rules){
    if(JSON.stringify(saved.settings[k])!==JSON.stringify(scales[k]))throw Error('Setting changed');
    targets[k]=base.map(({d,family},i)=>scales[k]?d*scales[k][family]:start.edges[i].d);
    limits[k]=Math.max(...Object.entries(saved.peaks).filter(([key])=>key!=='stand')
      .map(([,values])=>values[settings.rules.indexOf(k)]));
  }
  const data=frames.map(([clip,group,pose])=>{
    const obs=study.measure(p,pose,ref,boxes);
    const row={clip,group,build:p.id,harness:obs.harness,gear:obs.gear};
    for(const rule of rules){
      const {peak,index}=study.evaluate(obs.edges,targets[rule]);
      row[rule]={peak,limit:limits[rule],panel:obs.edges[index].panel};
    }
    return {paths:obs.paths,row};
  });
  const rows=data.map(d=>d.row);
  const stats=summarize(rows);
  verify(stats,original.byBuild[p.id]);
  const candidates=start.paths.map(({family,panel,column},i)=>{
    const lengths=data.map(d=>d.paths[i].path);
    const low=Math.min(...lengths),high=Math.max(...lengths);
    const label=v=>{const {clip,group}=rows[lengths.indexOf(v)];return {clip,group}};
    return {family,panel,column,percent:100*(high-low)/(high+low),ratio:high/low,
      shortest:label(low),longest:label(high)};
  });
  const peak=family=>candidates.filter(c=>c.family===family).reduce((a,b)=>a.percent>b.percent?a:b);
  const tracked=candidates.find(c=>c.panel==='L front'&&c.column===4);
  return {rows,summary:{...stats,upper:peak('upper'),lower:peak('lower'),tracked}};
}

function combine(parts){
  const rows=parts.flatMap(p=>p.rows);
  const sampled=summarize(rows),byClip={},byBuild={};
  verify(sampled,original.sampled);
  for(const key of Object.keys(original.byClip)){
    byClip[key]=summarize(rows.filter(r=>r.clip===key));
    verify(byClip[key],original.byClip[key]);
  }
  for(const p of parts){
    const key=p.rows[0].build;
    if(byBuild[key]||p.rows.some(r=>r.build!==key))throw Error('Repeated or mixed profiles');
    byBuild[key]=p.summary;
  }
  if(Object.keys(byBuild).length!==profiles.length)throw Error('Incomplete replay');
  return {sampled,byClip,byBuild};
}

if(require.main===module){
  const input=JSON.parse(fs.readFileSync(0,'utf8'));
  const result=input.parts?combine(input.parts):replay(profiles[input.index],input.frames);
  process.stdout.write(input.parts?study.serialize(result):JSON.stringify(result));
}
module.exports={verify,summarize,combine};
