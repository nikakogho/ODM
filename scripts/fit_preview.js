// Render a static, three-angle preview from the dashboard geometry. Node 22+.
const {crc32,deflateSync}=require('node:zlib');
const {writeFileSync}=require('node:fs');
const {draw}=require('../desk/fit-render');
const revised=process.argv.includes('--hip');
const motion=process.argv.includes('--motion');
const fixed=process.argv.includes('--fixed');
const pack=fixed||process.argv.includes('--carried');
const hands=process.argv.includes('--hands');
const rig=hands||pack||process.argv.includes('--rig');
const whole=rig||motion||process.argv.includes('--whole');
const meshes=whole?require('../desk/body-map').scene():require('./export_fit').reference(revised);
const width=hands?360:whole?340:480,height=hands?360:whole?530:552,stride=9*width+1;
const rgb=Buffer.alloc(height*stride);

for(const [k,yaw] of (whole?[Math.PI,2.02,.23]:[.54,Math.PI/2,Math.PI+.32]).entries()){
  let scene=k===2?meshes.filter(m=>m.group!=='Torso'):meshes;
  if(motion){
    const m=require('../desk/body-motion'),data=require('../project/body-motion.json');
    const reference=require('../project/body-sizes.json').profiles[0];
    const size=m.proportions(reference,reference),pose=m.pose(data.plan,[0,40,60][k]);
    scene=m.scene(pose,size,m.evaluate(pose,size,'free',data.ratios),'straight');
  }
  if(rig){
    const model=require('../desk/rig-model'),panels=require('../desk/rig-panels');
    const profile=require('../project/rig-profiles.json').profiles[0],poses=require('../project/rig-poses.json').poses;
    const pose=fixed?poses.find(q=>q.id==='right-step'):[model.standing(),poses[2],poses[10]][k];
    const bands=require('../desk/rig-bands');
    const g=model.shape(profile,pose),drawing=bands.shoulders(bands.simulate(profile,pose),g,-1);
    if(pack){
      const carried=require('../desk/carried');
      const f=require('../desk/fixed');
      const boxes=fixed?f.inspect(drawing,g,f.reference(profile),f.sample(drawing),
        ['trunk','fit','pivot'][k],f.scale(profile)):carried.inspect(drawing,g,['pelvis','trunk','sides'][k]);
      for(const {box,body,harness} of boxes)
        drawing.zones.push(...carried.meshes(box,body.length||harness.length));
    }
    if(hands){
      const q=poses.find(v=>v.id==='left-bent');
      scene=require('../desk/hand-view').compare(profile,q,require('../project/hand-replay').directions[q.id],
        require('../project/wrist-replay').arms[q.id],k).parts;
    }else scene=panels.view(drawing);
  }
  const pixels=draw(scene,width*2,height*2,hands?4.43:fixed?1.36:pack?[.45,1.32,3.34][k]:rig?[2.86,2.29,.04][k]:motion?[2.9,2.17,1.26][k]:yaw,whole?.04:.14);
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const dx=x/width-.5,dy=y/height-.5;
    const shadow=Math.exp(-((dx/.29)**2)-((dy-(whole ? .37 : k===2 ? .34 : .43))/.041)**2);
    const fill=17*Math.exp(-3*dx*dx-4*dy*dy)-(hands?0:39*shadow);
    const at=4*(4*y*width+2*(rig?width-1-x:x));
    for(const [channel,base] of [226,235,239].entries()){
      let total=0;
      for(const j of [at,at+4,at+8*width,at+8*width+4]){
        total+=pixels[j+3]?pixels[j+channel]:base+fill;
      }
      rgb[stride*y+1+3*(x+k*width)+channel]=Math.min(255,Math.round(total/4));
    }
  }
}
function number(value){const b=Buffer.alloc(4);b.writeUInt32BE(value);return b}
function chunk(name,data){
  const content=Buffer.concat([Buffer.from(name),data]);
  return Buffer.concat([number(data.length),content,number(crc32(content))]);
}
const header=Buffer.concat([number(width*3),number(height),Buffer.from([8,2,0,0,0])]);
const name=hands?'hand-motion':fixed?'fixed-motion':pack?'carried':rig?'rig-comparison':motion?'full-body-motion':whole?'full-body-map':'fit-shell-'+(revised?'v2':'v1');
writeFileSync(__dirname+'/../concepts/'+name+'.png',Buffer.concat([
  Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',header),chunk('IDAT',deflateSync(rgb)),chunk('IEND',Buffer.alloc(0))
]));
