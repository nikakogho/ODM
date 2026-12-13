// Render a static, three-angle preview from the dashboard geometry. Node 22+.
const {crc32,deflateSync}=require('node:zlib');
const {writeFileSync}=require('node:fs');
const {forms}=require('../project/fit-forms.json');
const {minimax}=require('../work/waist-shape-v1/summary.json');
const model=require('../desk/fit-model');
const {draw}=require('../desk/fit-render');
const form=forms.find(f=>f.id==='D5');
const meshes=model.build(form,model.select(form,'independent',minimax.ratio));
const width=480,height=552,stride=9*width+1;
const rgb=Buffer.alloc(height*stride);

for(const [k,yaw] of [.54,Math.PI/2,Math.PI+.32].entries()){
  const scene=k===2?meshes.filter(m=>m.group!=='Torso'):meshes;
  const pixels=draw(scene,width*2,height*2,yaw,.14);
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const dx=x/width-.5,dy=y/height-.5;
    const shadow=Math.exp(-((dx/.29)**2)-((dy-(k===2 ? .34 : .43))/.041)**2);
    const fill=17*Math.exp(-3*dx*dx-4*dy*dy)-39*shadow;
    const at=4*(4*y*width+2*x);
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
writeFileSync(__dirname+'/../concepts/fit-shell-v1.png',Buffer.concat([
  Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',header),chunk('IDAT',deflateSync(rgb)),chunk('IEND',Buffer.alloc(0))
]));
