'use strict';
const anchor=require('./waist_anchor'),motion=require('./panel_motion'),check=require('./width_check');
const grid=require('../project/rim-grid');
const replay=(p,frames)=>anchor.replay(p,frames,56);
function combine(parts){
  return motion.combine(parts,check.summarize,(current,expected)=>{
    if(current.n!==expected.n||(current[36].issues.names.Waist||0)!==expected.comparison[56].next)
      throw Error('Fine control mismatch');
  },grid);
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(anchor.viewer(56)));
  else motion.main(replay,combine);
}
module.exports={replay,combine};
