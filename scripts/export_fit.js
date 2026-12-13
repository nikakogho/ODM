// Rebuild the same default view that the desk offers as a GLB download.
const fs=require('node:fs');
const path=require('node:path');
const {forms}=require('../project/fit-forms.json');
const {minimax}=require('../work/waist-shape-v1/summary.json');
const model=require('../desk/fit-model');
const writer=require('../desk/fit-glb');

function baseline(){
  const form=forms.find(f=>f.id==='D5');
  return writer.encode(model.build(form,model.select(form,'independent',minimax.ratio)));
}
if(require.main===module){
  const folder=path.resolve(__dirname,'../concepts');
  fs.mkdirSync(folder,{recursive:true});
  fs.writeFileSync(path.join(folder,'fit-shell-v1.glb'),baseline());
}
module.exports={baseline};
