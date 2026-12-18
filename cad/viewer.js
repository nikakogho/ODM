'use strict';
// Minimal reader for the two local, uncompressed GLB files emitted by build.py.
const $=id=>document.getElementById(id);
const canvas=document.querySelector('canvas'), gl=canvas.getContext('webgl2',{antialias:true});
const previous=[
 ['garment','Full-body harness'],['drive','Drive pair'],['power','Battery'],
 ['brake limiter','Brakes and limiters'],['controller other','Electronics'],
 ['storage','Line storage'],['frame contact','Frame and contacts'],['body','Body reference'],
 ['lines','External lines']
];
const compact=[
 ['garment','Full-body harness'],['carrier wing','Hip carrier'],['drive','Drive pair'],
 ['storage','Side storage'],['exit turn corridor','Line exit space'],['power','Battery'],
 ['brake limiter','Brakes and limiters'],['controller other','Electronics'],['body','Body reference']
];
const hidden=new Set(['lines']);
let hips=true, detail=true, request=0;
function resetView(){
  scale=1;pitch=-.2;angle=.53;
  $('focus').textContent=detail?'Full body':'Hip detail';
}
let angle=.55, pitch=.23, scale=1, meshes=[], program, active='short';
function setup(){
  if(!gl)throw Error('This viewer requires WebGL 2. Download the 3D model below.');
  program=gl.createProgram();
  for(const [type,source] of [
    [gl.VERTEX_SHADER,`#version 300 es
      layout(location=0) in vec3 pos;
      layout(location=1) in vec3 normal;
      uniform mat3 view;
      uniform vec3 factor;
      uniform vec2 pan;
      out vec3 n;
      void main(){n=view*normal;gl_Position=vec4((view*pos)*factor+vec3(pan,0.),1.);}`],
    [gl.FRAGMENT_SHADER,`#version 300 es
      precision highp float;
      in vec3 n;
      uniform vec3 tint;
      out vec4 color;
      void main(){
        vec3 face=normalize(n);
        if(face.z>0.)face=-face;
        float key=max(0.,dot(face,normalize(vec3(-.5,.85,-.66))));
        float rim=pow(1.-abs(face.z),3.);
        color=vec4(tint*(.71+.40*key+.06*face.y)+.09*rim,1.);
      }`]
  ]){
    const s=gl.createShader(type);
    gl.shaderSource(s,source);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);gl.enable(gl.DEPTH_TEST);
}
function unpack(bytes){
  const header=new DataView(bytes), length=header.getUint32(12,true);
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,20,length)));
  function array(i){
    const a=doc.accessors[i], v=doc.bufferViews[a.bufferView];
    const T=a.componentType===5125?Uint32Array:Float32Array;
    return new T(bytes,28+length+v.byteOffset,v.byteLength/4);
  }
  return doc.nodes.map(node=>{
    const p=doc.meshes[node.mesh].primitives[0], attr=p.attributes;
    const rgb=doc.materials[p.material].pbrMetallicRoughness.baseColorFactor.slice(0,3).map(v=>v**(1/2.2));
    const xyz=array(attr.POSITION), normals=array(attr.NORMAL), indices=array(p.indices);
    const vao=gl.createVertexArray(),buffers=[];
    gl.bindVertexArray(vao);
    for(const [i,a] of [xyz,normals,indices].entries()){
      const type=i===2?gl.ELEMENT_ARRAY_BUFFER:gl.ARRAY_BUFFER, buf=gl.createBuffer();
      buffers.push(buf);gl.bindBuffer(type,buf);gl.bufferData(type,a,gl.STATIC_DRAW);
      if(i<2){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,0,0)}
    }
    return {vao,buffers,xyz,rgb,layer:node.extras.layer,n:indices.length};
  });
}
function draw(){
  if(!meshes.length)return;
  const ratio=Math.min(2,devicePixelRatio),w=canvas.clientWidth,h=canvas.clientHeight;
  canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
  gl.viewport(0,0,canvas.width,canvas.height);
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  const c=Math.cos(angle),s=Math.sin(angle),u=Math.cos(pitch),v=Math.sin(pitch);
  const uniform=k=>gl.getUniformLocation(program,k);
  gl.uniformMatrix3fv(uniform('view'),false,[c,-v*s,u*s,0,u,v,-s,-v*c,u*c]);
  let left=Infinity,right=-Infinity,top=-Infinity,bottom=Infinity;
  for(const {xyz,layer} of meshes){
    if(layer==='lines'&&hidden.has(layer))continue;
    if(detail && ['body','garment','lines','contact','frame'].includes(layer))continue;
    for(let i=0;i<xyz.length;i+=3){
      let x=c*xyz[i]-s*xyz[i+2],y=u*xyz[i+1]-v*(s*xyz[i]+c*xyz[i+2]);
      left=Math.min(left,x);right=Math.max(right,x);top=Math.max(top,y);bottom=Math.min(bottom,y);
    }
  }
  if(detail){
    left=Math.min(left,-.4);right=Math.max(right,.4);top=Math.max(top,.23);bottom=Math.min(bottom,-.39);
  }
  const k=Math.min((w-38)/(right-left),(h-154)/(top-bottom))*scale;
  gl.uniform3f(uniform('factor'),2*k/w,2*k/h,.16);
  gl.uniform2f(uniform('pan'),-(right+left)*k/w,-(top+bottom)*k/h);
  for(const m of meshes){
    if(hidden.has(m.layer))continue;
    gl.uniform3fv(uniform('tint'),m.rgb);gl.bindVertexArray(m.vao);
    gl.drawElements(gl.TRIANGLES,m.n,gl.UNSIGNED_INT,0);
  }
}
async function load(id){
  active=id;
  const ticket=++request, dir=hips?'':'r1/';
  $('old').setAttribute('aria-pressed',!hips);$('hip').setAttribute('aria-pressed',hips);
  for(const key of ['short','tall'])$(key).setAttribute('aria-pressed',id===key);
  const [r,meta]=await Promise.all([fetch(dir+id+'.glb'),fetch(dir+'report.json')]);
  if(!r.ok||!meta.ok)throw Error('Model unavailable');
  const bytes=await r.arrayBuffer(), report=await meta.json();
  if(ticket!==request)return;
  $('step').hidden=!hips;$('step').href=id+'.step';
  $('glb').href=dir+id+'.glb';$('data').href=dir+'report.json';
  $('revision').textContent=hips?'R2   /   HIP LAYOUT':'R1   /   ARCHIVE';
  $('heading').textContent=hips?'Compact hip assembly':'Wall frame assembly';
  for(const m of meshes){gl.deleteVertexArray(m.vao);m.buffers.forEach(b=>gl.deleteBuffer(b))}
  meshes=unpack(bytes);
  const info=report[id];
  $('size').textContent=info.equipmentBoundsMm.map(Math.round).join(' × ')+' mm · width, height, depth';
  const flags=Object.values(info.poseHits||{}).filter(h=>h.length).length;
  $('dims').textContent=hips?Object.keys(info.poseHits).length+' poses checked · '+flags+' flagged at '+info.marginMm+' mm':'Earlier geometry · standing view only';
  $('notice').textContent=hips?'Balance and wall support unresolved. No fabrication or human use.':'Previous concept only. No fabrication or human use.';
  layers();
  $('error').hidden=true;draw();
}
function fail(e){$('error').hidden=false;$('error').textContent=e.message}
async function init(){
  if(location.protocol==='file:'){
    location.replace('http://127.0.0.1:8765/cad/index.html');return;
  }
  setup();resetView();await load('short');
  for(const id of ['hip','old'])$(id).onclick=()=>{
    hips=id==='hip';detail=hips;resetView();
    hidden.clear();hidden.add('lines');load(active).catch(fail);
  };
  $('focus').onclick=()=>{detail=!detail;resetView();draw()};
  controls();
}
function layers(){
  $('layers').replaceChildren();
  for(const [keys,title] of (hips?compact:previous)){
    const layers=keys.split(' '),label=document.createElement('label');
    const box=document.createElement('input'), dot=document.createElement('i');
    dot.style.backgroundColor='rgb('+meshes.find(m=>m.layer===layers[0]).rgb.map(v=>Math.round(255*v)).join(',')+')';
    box.type='checkbox';box.checked=!hidden.has(layers[0]);
    box.onchange=()=>{for(const l of layers)box.checked?hidden.delete(l):hidden.add(l);draw()};
    label.append(dot,title,box);$('layers').append(label);
  }
}
function controls(){
  for(const id of ['short','tall'])$(id).onclick=()=>load(id).catch(fail);
  document.querySelectorAll('[data-angle]').forEach(btn=>btn.onclick=()=>{
    resetView();if(btn.dataset.angle!=='0.6'){angle=Number(btn.dataset.angle);pitch=0}draw();
  });
  const zoom=d=>{scale=Math.min(4,Math.max(.6,scale*d));draw()};
  $('zoom').onclick=()=>zoom(1.2);$('out').onclick=()=>zoom(1/1.2);
  canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-.001*e.deltaY))};
  canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);
  canvas.onpointermove=e=>{
    if(!canvas.hasPointerCapture(e.pointerId))return;
    angle-=e.movementX*.008;pitch=Math.max(-1.55,Math.min(1.55,pitch+e.movementY*.008));draw();
  };
  new ResizeObserver(draw).observe(canvas);
}
init().catch(fail);
