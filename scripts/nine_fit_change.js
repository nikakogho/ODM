const priorEdge=change(s,g,n,2.625).next;
   // The retained storage cells are pelvis-fixed. This bound applies to every triangle.
   const top=g.spine.o[1]+topMm/(p.stature/640);
   for(const part of [original,priorEdge,next]){
    for(let r=1;r<part.positions.length;r+=3){
     const gap=(part.positions[r]-top)*p.stature/640;
     if(!Number.isFinite(gap))throw Error('Invalid storage separation');
     out.verticalGapMm=Math.min(out.verticalGapMm,gap);
    }
   }
   return [measure(original),measure(priorEdge),measure(next)];
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
