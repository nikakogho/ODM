'use strict';
// Compare one waist-fixed shape against the line geometry reset between windows.
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {bend}=require('./bent_support'),{metrics}=require('./arm_gaps');
const {profiles}=require('../project/rig-profiles');
function run({rows,standing,setting,resolution}){
  const result={};
  for(const profile of profiles){
    const t=w.template(profile,resolution);
    const shapes={};
    for(const [kg,c] of Object.entries(standing)){
      const path=bend(t,c,setting);
      shapes[kg]={segments:path.segments.filter(s=>s[2]!==4),past:0};
    }
    const grid=result[profile.id]={'60':[],'120':[]};
    for(const row of rows){
      const g=m.shape(profile,row.pose);
      const modes=[null,...row.changes];
      for(const [kg,shape] of Object.entries(shapes)){
        // Only the body-local support and arms, independent of the wall and free line.
        const proximity=modes.map(q=>metrics(t,g,row,shape,q).closest.slice(0,2));
        const minimum=Math.min(...proximity.flat());
        const record=[...proximity.map(values=>values.reduce((b,v,i)=>v<=1e-7?b|(1<<i):b,0)),
          Math.round(minimum*10000)];
        const c=row.cases[kg];
        if(c){
          const fixed={...c,low:standing[kg].low,high:standing[kg].high};
          const path=bend(t,fixed,setting);
          const base=w.screen(t,g,row,fixed,[path],null,null);
          for(const [i,q] of modes.entries()){
            const flag=w.screen(t,g,row,fixed,[path],q,base)[0];
            if(!(flag&w.WALL)&&record[i]&&((flag&record[i])!==record[i]))throw Error('Missing contact');
            record.push(flag);
          }
        }
        grid[kg].push(record);
      }
    }
  }
  return result;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
