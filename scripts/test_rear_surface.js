'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {stamp,width,height}=require('./rear_surface');
const {clip}=require('./divided_space');
test('the rear surface encloses independently clipped triangles on both sides',()=>{
  for(const s of [1,-1])for(const triangle of [
    [[32,12,-152],[43,5,-97],[44,17,-111]],
    [[21,14,-83],[21,11,-124],[21,-6,-109]],
    [[-3,10,-53],[10,3,-100],[-5,1,-138]],
    [[298,-161,-145],[312,-148,-85],[307,-133,-95]]
  ]){
    const grid=new Int16Array(width*height).fill(-60);
    const points=triangle.map(([x,y,z])=>[s*x,y,z]);
    stamp(grid,...points);
    for(let x=Math.floor(Math.min(...points.map(v=>v[0]))/2);x<=Math.floor(Math.max(...points.map(v=>v[0]))/2);x++){
      if(x< -width||x>=width)continue;
      const strip=clip(clip(points,0,1,x*2),0,-1,x*2+2);
      for(let j=0;j<height;j++){
        const y=j*2-150;
        const section=clip(clip(strip,1,1,y),1,-1,y+2);
        if(section.length<3||section.every(p=>p[0]===x*2+2)||section.every(p=>p[1]===y+2))continue;
        const index=j*width+(x<0?-x-1:x);
        assert.ok(grid[index]<=Math.min(...section.map(v=>v[2]))+1e-8);
      }
    }
  }
});
