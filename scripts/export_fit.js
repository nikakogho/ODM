// Rebuild the same default view that the desk offers as a GLB download.
const fs=require('node:fs');
const path=require('node:path');
const {forms}=require('../project/fit-forms.json');
const {minimax}=require('../work/waist-shape-v1/summary.json');
const model=require('../desk/fit-model');
const writer=require('../desk/fit-glb');
const flare=require('../desk/fit-flare');
const {budget}=require('../work/fit-profile-v1/summary.json');

function reference(hip=false){
  const form=forms.find(f=>f.id==='D5');
  const parts=model.build(form,model.select(form,'independent',minimax.ratio));
  return hip?flare.apply(parts,budget.k*Math.max(0,form.hipWidth-form.waistWidth)):parts;
}
function baseline(){return writer.encode(reference())}
if(require.main===module){
  const folder=path.resolve(__dirname,'../concepts');
  fs.mkdirSync(folder,{recursive:true});
  fs.writeFileSync(path.join(folder,'fit-shell-v1.glb'),baseline());
  fs.writeFileSync(path.join(folder,'fit-shell-v2.glb'),writer.encode(reference(true)));
}
module.exports={baseline,reference};
