// Extract the unscaled standing surfaces before the old viewer recentres them.
const m=require('../desk/rig-model'), boxes=require('../scripts/nine_boxes'),
  curve=require('../desk/belt-curve'), belt=require('../scripts/nine_waist_arm'),
  together=require('../scripts/nine_bands_together'), chest=require('../scripts/nine_chest_dip'),
  bands=require('../desk/rig-bands');
const p=require('../project/rig-profiles.json').profiles.find(p=>p.id===process.argv[2]);
const n=28, q=m.standing(), g=m.shape(p,q), mm=p.stature/640;
const scene=chest.change(boxes.drawing(p,q,n,curve.reference(p,n),.5),g,10.5).scene;
const {after:s,error}=together.variants(scene,g,belt.reference(p,n));
if(error>1e-8)throw Error('Unmatched joins');
function mesh({positions,indices,name}){
  const pts=Array.from(positions);
  // Same right hip deformation as the paired survey. Do not duplicate back faces.
  if(name==='R hip')for(const [r,w] of [[3,.25],[4,.75],[5,1],[6,.5]]){
    pts[3*(5*r+3)]+=.25*w;
    pts[3*(5*r+4)]+=.5*w;
  }
  return {name,indices:Array.from(indices),xyz:pts.map((v,i)=>(v-g.spine.o[i%3])*mm)};
}
const panels=[...s.zones.filter(bands.primary),...s.panels];
process.stdout.write(JSON.stringify({stature:p.stature,plane:boxes.setting(p)+10,
  origin:g.spine.o.map(v=>v*mm),body:s.body.map(mesh),panels:panels.map(mesh)}));
