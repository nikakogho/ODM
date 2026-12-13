// Static triangle meshes only. Source and destination are right-handed, Y up.
// Container layout: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#glb-file-format-specification
const fitGLB=(()=>{
  const notice='Unoccupied visual fit study only. Not for fabrication or lifting.';
  const align=n=>Math.ceil(n/4)*4;
  const sequence=a=>Array.isArray(a) || (ArrayBuffer.isView(a) && Number.isInteger(a.length));
  function linear(hex){
    const c=parseInt(hex,16)/255;
    return c<=.04045 ? c/12.92 : ((c+.055)/1.055)**2.4;
  }

  function encode(meshes){
    if(!Array.isArray(meshes) || !meshes.length) throw new Error('Expected at least one part');
    const doc={
      asset:{version:'2.0',generator:'ODM fit study',extras:{notice}},
      scene:0,scenes:[{name:'Visual fit study',nodes:[]}],
      nodes:[],meshes:[],materials:[],accessors:[],bufferViews:[],buffers:[{byteLength:0}]
    };
    const groups=new Map(),materials=new Map(),chunks=[];
    function material(color){
      const key=color.toLowerCase();
      if(!materials.has(key)){
        const baseColorFactor=[...key.slice(1).match(/../g).map(linear),1];
        const pbrMetallicRoughness={baseColorFactor,metallicFactor:0,roughnessFactor:.8};
        materials.set(key,doc.materials.push({name:key,doubleSided:true,pbrMetallicRoughness})-1);
      }
      return materials.get(key);
    }

    // Each accessor owns a tightly packed view. Padding belongs to the buffer only.
    function accessor(values,kind,vertices){
      const indices=kind==='indices',width=indices?1:3;
      // 65535 is a reserved restart index for UNSIGNED_SHORT.
      const short=indices && vertices<=65535;
      const componentType=indices ? (short?5123:5125) : 5126;
      const bytes=short?2:4;
      const data=new DataView(new ArrayBuffer(values.length*bytes));
      const min=Array(width).fill(Infinity),max=Array(width).fill(-Infinity);
      for(let i=0;i<values.length;i+=width){
        const scale=kind==='NORMAL'?Math.hypot(values[i],values[i+1],values[i+2]):1000;
        if(!Number.isFinite(scale) || scale<=0) throw new Error('Invalid normal');
        for(let j=0;j<width;j++){
          const raw=values[i+j],offset=(i+j)*bytes;
          if(!Number.isFinite(raw)) throw new Error('Non-finite '+kind);
          const value=indices?raw:Math.fround(raw/scale);
          if(indices){
            if(!Number.isInteger(value) || value<0 || value>=vertices) throw new Error('Invalid vertex index');
            if(short) data.setUint16(offset,value,true);
            else data.setUint32(offset,value,true);
          } else {
            if(!Number.isFinite(value)) throw new Error('Float32 overflow');
            data.setFloat32(offset,value,true);
          }
          min[j]=Math.min(min[j],value);
          max[j]=Math.max(max[j],value);
        }
      }
      const buffer=doc.buffers[0],byteOffset=buffer.byteLength;
      const bufferView=doc.bufferViews.push({buffer:0,byteOffset,byteLength:data.byteLength,
                                             target:indices?34963:34962})-1;
      chunks.push(new Uint8Array(data.buffer));
      buffer.byteLength+=align(data.byteLength);
      return doc.accessors.push({bufferView,componentType,count:values.length/width,
                                 type:indices?'SCALAR':'VEC3',min,max})-1;
    }
    for(const {name,group,color,positions,normals,indices} of meshes){
      if(typeof name!=='string' || typeof group!=='string' ||
         typeof color!=='string' || !/^#[\da-f]{6}$/i.test(color)) throw new Error('Invalid part metadata');
      if(![positions,normals,indices].every(sequence) || !positions.length || positions.length%3 ||
         normals.length!==positions.length || !indices.length || indices.length%3)
        throw new Error('Invalid triangle data for '+name);
      const attributes={POSITION:accessor(positions,'POSITION'),NORMAL:accessor(normals,'NORMAL')};
      const primitive={attributes,indices:accessor(indices,'indices',positions.length/3),
                       material:material(color),mode:4};
      const mesh=doc.meshes.push({name,primitives:[primitive]})-1;
      if(!groups.has(group)){
        const node={name:group,children:[]};
        doc.scenes[0].nodes.push(doc.nodes.push(node)-1);
        groups.set(group,node);
      }
      groups.get(group).children.push(doc.nodes.push({name,mesh})-1);
    }

    const json=new TextEncoder().encode(JSON.stringify(doc));
    const jsonSize=align(json.length),binSize=doc.buffers[0].byteLength;
    const size=12+8+jsonSize+8+binSize;
    if(size>0xffffffff) throw new Error('GLB too large');
    const out=new Uint8Array(size),view=new DataView(out.buffer);
    const word=(offset,value)=>view.setUint32(offset,value,true);
    word(0,0x46546c67); // glTF
    word(4,2);
    word(8,size);
    word(12,jsonSize);
    word(16,0x4e4f534a); // JSON
    out.set(json,20);
    out.fill(0x20,20+json.length,20+jsonSize);
    word(20+jsonSize,binSize);
    word(24+jsonSize,0x004e4942); // BIN
    chunks.forEach((chunk,i)=>out.set(chunk,28+jsonSize+doc.bufferViews[i].byteOffset));
    return out;
  }
  return {encode};
})();
if(typeof module!=='undefined') module.exports=fitGLB;
