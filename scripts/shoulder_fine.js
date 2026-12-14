'use strict';
// Refine the mannequin and band rings. The shoulder mesh and control points are unchanged.
const study=require('./shoulder_shape'),motion=require('./panel_motion'),fine=require('../project/width-check');
const replay=(p,frames)=>study.replay(p,frames,56);
function verify(current,saved){
  if(current.n!==saved.n)throw Error('Sample size mismatch');
  for(const side of ['L','R']){
    // A side can cross several surfaces in one drawing, so use unique case counts.
    const n=current.sides[side];
    if(n!==(saved[36].issues.names[side+' yoke']||0))throw Error('Finer shoulder control mismatch');
  }
}
function summary(rows){
  const out=study.summary(rows);
  out.sides=Object.fromEntries(['L','R'].map(s=>[s,
    rows.filter(r=>r.base['original-original'].some(pair=>pair.startsWith(s+' yoke / '))).length]));
  return out;
}
function combine(parts){return motion.combine(parts,summary,verify,fine)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(study.viewer(56)));
  else motion.main(replay,combine);
}
module.exports={replay,verify,summary,combine};
