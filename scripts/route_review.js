'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {bend}=require('./bent_support'),s=require('./pull_occupancy');
const {near}=require('./arm_gaps'),{nodes}=require('./end_routes');

function verify({rows,standing,points,options,resolution,ids}){
  const pool=nodes(),out={};
  for(const profile of profiles){
    const t=w.template(profile,resolution);
    const sealed={...t,parts:t.parts.filter(p=>p.arm).map(p=>s.seal(p,resolution))};
    const control={wall:Infinity,normal:[0,0,0]};
    const grid=out[profile.id]={};
    for(const [kg,start] of Object.entries(standing)){
      const original=[start.high,points[kg]].flatMap(high=>options.map(q=>bend(t,{...start,high},q)));
      const make=c=>ids.map(k=>w.paths(t,{...c,low:pool[k],high:points[kg]},0,{depth:0}));
      const local=make(start).map(p=>({segments:p.segments.filter(v=>v[2]!==4),past:0}));
      function wall(row,g,c){
        const paths=make(c);
        // Same original wall filter over both heights and all twelve bends.
        const past=original.some(p=>p.segments.some(([a])=>m.dot(a,c.normal)>=c.wall))||
          c.anchors.some(v=>m.dot(v,c.normal)>=c.wall);
        paths.unshift({segments:[],past:past?w.WALL:0});
        const base=w.screen(t,g,row,c,paths,null,null);
        const all=[null,...row.changes].map(q=>w.screen(t,g,row,c,paths,q,base));
        return base.map((_,j)=>all.reduce((v,x)=>v|x[j],0));
      }
      const still=[m.standing(),...poses].map(pose=>wall({pose,changes:[],hands:null},m.shape(profile,pose),start));
      const registered=[],body=[],arms=[];
      for(const row of rows){
        const g=m.shape(profile,row.pose);
        const f=w.screen(t,g,row,control,local,null,null);
        body.push(f);
        const gaps=ids.map(()=>[31,31]);
        for(const change of [null,...row.changes]){
          const parts=s.parts(sealed,g,row,change);
          for(const {p,local:into} of parts)for(const [i,path] of local.entries()){
            for(const [a,b,bit] of path.segments)
              gaps[i][bit-1]=near(p.solid,into(a),into(b),gaps[i][bit-1]);
          }
        }
        arms.push(gaps);
        if(row.cases[kg])registered.push(wall(row,g,row.cases[kg]));
      }
      grid[kg]={still,registered,body,arms};
    }
  }
  return out;
}
if(require.main===module)process.stdout.write(JSON.stringify(verify(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={verify};
