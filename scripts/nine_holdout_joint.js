const hip=find(s.panels,'R hip');
   const {next,minCos,maxEdge,areaChange}=compare(hip,.5);
   out.minCos=Math.min(out.minCos,minCos);
   out.maxEdge=Math.max(out.maxEdge,maxEdge);
   out.maxAreaChange=Math.max(out.maxAreaChange,areaChange);
   const fixed={...s,panels:s.panels.map(v=>v===hip?next:v)};
   const checked=together.measure(p,q,fixed,kits);
   const state={labels:checked.harness,hits:checked.equipment,L:[],R:[]};
   for(const h of [112,224]){
    const body=m.figure(g,h,.5,true).body;
    for(const side of ['L','R']){
     const panel=find(fixed.panels,side+' hip');
     state[side].push(crossingFaces(panel,[find(body,side+' thigh')]).length>0);
    }
   }
   return state;
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
