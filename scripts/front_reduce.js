'use strict';
const fs=require('node:fs'),path=require('node:path');
const {make,mark}=require('./front_scan');
function reduce(rows,hits){
  const groups=make(rows),witnesses=[];
  for(const hit of hits){
    const v=hit.vertices;
    const count=mark(groups,v.slice(0,3),v.slice(3,6),v.slice(6));
    if(count)witnesses.push({...hit,count});
  }
  return {witnesses,counts:groups.map(g=>g.all.reduce((a,v)=>a+Number(!v.dead),0))};
}
function compress(rows,hits){
  const baseline=reduce(rows,hits);
  // Delete redundant witnesses without changing the union of excluded cells.
  let best=baseline.witnesses;
  for(const order of [best.slice().reverse(),hits.slice().reverse()]){
    const r=reduce(rows,order);
    if(JSON.stringify(r.counts)!==JSON.stringify(baseline.counts))throw Error('Mismatch');
    if(r.witnesses.length<best.length)best=r.witnesses;
  }
  const final=reduce(rows,best.sort((a,b)=>b.count-a.count));
  if(JSON.stringify(final.counts)!==JSON.stringify(baseline.counts))throw Error('Changed exclusion');
  return final;
}
if(require.main===module){
  const {folder,files}=JSON.parse(fs.readFileSync(0,'utf8'));
  const read=name=>JSON.parse(fs.readFileSync(path.join(folder,name)));
  const hits=files.flatMap(({file,profile,n})=>read(file).map(h=>({...h,profile,n})));
  process.stdout.write(JSON.stringify(compress(read('cells.json'),hits)));
}
module.exports={compress};
