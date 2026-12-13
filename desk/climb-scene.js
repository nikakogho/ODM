/* Orthographic 3D illustration. Only the recorded positions and rotations carry data.
   The two shells, joint marker, wall tiles and stroke widths are display symbols. */
const climbScene=(()=>{
  const add=(p,v)=>p.map((x,i)=>x+v[i]);
  const sub=(p,v)=>p.map((x,i)=>x-v[i]);
  const mul=(v,k)=>v.map(x=>x*k);
  const dot=(u,v)=>u[0]*v[0]+u[1]*v[1]+u[2]*v[2];
  const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
  const unit=v=>mul(v,1/(Math.hypot(...v)||1));
  function rotate([w,x,y,z],v){
    const a=[x,y,z],t=mul(cross(a,v),2);
    return add(v,add(mul(t,w),cross(a,t)));
  }
  function camera(width,height,angle,detail,f,wallZ){
    const c=Math.cos(angle),s=Math.sin(angle),u=Math.sin(.145),v=Math.cos(.145);
    const right=[c,0,s],up=[-u*s,v,u*c],near=[s*v,u,-v*c];
    const detailWidth=1.39+.89*c;
    const scale=Math.min(width/(detail?detailWidth:3.1),height/(detail?2.08:4.92));
    const focus=detail?[0,f.com[1]+.08,wallZ-.28]:[0,2.49,wallZ-.24];
    const project=p=>{
      const d=sub(p,focus);
      return [width*.49+scale*dot(right,d),height*.5-scale*dot(up,d),dot(near,d)];
    };
    return {scale,near,project};
  }

  // A tapered shell uses horizontal rings with bevelled corners.
  function panels(rings,colour,centre=[0,0,0]){
    const cuts=rings.map(([y,x,z])=>{
      const r=Math.min(x,z)*.33;
      return [[-x+r,y,-z],[x-r,y,-z],[x,y,-z+r],[x,y,z-r],
        [x-r,y,z],[-x+r,y,z],[-x,y,z-r],[-x,y,-z+r]].map(p=>add(p,centre));
    });
    const faces=[cuts[0],[...cuts.at(-1)].reverse()];
    for(let i=1;i<cuts.length;i++)for(let j=0;j<8;j++){
      const k=(j+1)%8;
      faces.push([cuts[i-1][j],cuts[i][j],cuts[i][k],cuts[i-1][k]]);
    }
    return faces.map(points=>({points,colour}));
  }
  const cold=[196,214,222],steel=[88,119,147],dark=[40,61,83],amber=[255,123,54];
  const upper=[
    ...panels([[-.234,.133,.092],[-.20,.154,.111],[.114,.212,.127],[.194,.184,.111],[.235,.111,.092]],cold),
    ...panels([[-.132,.169,.121],[-.064,.181,.124]],dark),
    ...panels([[.10,.214,.13],[.132,.211,.13]],steel),
    ...panels([[-.021,.052,.016],[.066,.052,.016]],dark,[0,0,-.124]),
    ...panels([[-.009,.031,.018],[.011,.031,.018]],amber,[0,.024,-.126])
  ];
  const lower=[
    ...panels([[-.253,.113,.091],[-.216,.158,.115],[.103,.18,.134],[.21,.159,.113]],steel),
    ...panels([[-.193,.166,.12],[-.143,.169,.126]],dark),
    ...panels([[-.112,.085,.025],[.080,.088,.025]],cold,[0,0,-.125]),
    ...panels([[.112,.181,.138],[.15,.175,.129]],dark),
    ...panels([[.156,.175,.13],[.181,.17,.129]],amber)
  ];
  const keyLight=unit([.48,.75,-.67]);
  function draw(canvas,f,view){
    const g=canvas.getContext('2d');
    const {width:w,height:h}=canvas.getBoundingClientRect();
    if(w<1||h<1)return;
    const dpi=Math.min(window.devicePixelRatio||1,2);
    if(canvas.width!==Math.round(w*dpi)||canvas.height!==Math.round(h*dpi)){
      canvas.width=Math.round(w*dpi);canvas.height=Math.round(h*dpi);
    }
    g.setTransform(dpi,0,0,dpi,0,0);
    const {angle,detail,wallZ}=view;
    const {scale,near,project:P}=camera(w,h,angle,detail,f,wallZ);
    const small=w<480,accent='#ff975c',aqua='#5ce4cf';
    function poly(points,fill,stroke,width=1){
      g.beginPath();
      points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));
      if(fill){g.closePath();g.fillStyle=fill;g.fill()}
      if(stroke){g.strokeStyle=stroke;g.lineWidth=width;g.stroke()}
    }
    function edge(a,b,colour,width=1,dash=[]){
      g.setLineDash(dash);poly([P(a),P(b)],null,colour,width);g.setLineDash([]);
    }
    function disc(p,size,fill,stroke,lw=1){
      const [x,y]=P(p);
      g.beginPath();g.arc(x,y,size,0,2*Math.PI);
      if(fill){g.fillStyle=fill;g.fill()}
      if(stroke){g.lineWidth=lw;g.strokeStyle=stroke;g.stroke()}
    }
    function arrow(a,b,colour){
      const p=P(a),q=P(b),theta=Math.atan2(q[1]-p[1],q[0]-p[0]);
      const tip=t=>[q[0]-9*Math.cos(theta+t),q[1]-9*Math.sin(theta+t)];
      poly([p,q],null,colour,2.4);poly([tip(.5),q,tip(-.5)],null,colour,2.4);
    }
    function label(p,side,dy,text,colour){
      const [x,y]=P(p);
      g.font=`600 ${small?11:13}px "Segoe UI",sans-serif`;
      const tw=g.measureText(text).width;
      const tx=side>0?w-tw-16:16,ty=Math.max(24,Math.min(h-19,y+dy));
      const end=side>0?tx-8:tx+tw+8;
      const knee=side>0?Math.min(x+26,end):Math.max(x-26,end);
      if((end-x)*side>=5)poly([[x,y],[knee,ty-4],[end,ty-4]],null,colour,1);
      g.textAlign='left';g.fillStyle=colour;g.fillText(text,tx,ty);
    }
    function shell(faces,position,q){
      const visible=[];
      for(const face of faces){
        const vertices=face.points.map(v=>add(position,rotate(q,v)));
        const [a,b,c]=vertices;
        const n=unit(cross(sub(b,a),sub(c,a)));
        if(dot(n,near)<=0)continue;
        const pts=vertices.map(P);
        const lighting=.62+.48*Math.max(0,dot(n,keyLight));
        const rgb=face.colour.map(x=>Math.min(255,Math.round(x*lighting)));
        visible.push({pts,depth:pts.reduce((s,p)=>s+p[2],0)/pts.length,fill:`rgb(${rgb.join(',')})`});
      }
      visible.sort((a,b)=>a.depth-b.depth);
      visible.forEach(v=>poly(v.pts,v.fill,v.fill,.55));
    }
    const bg=g.createLinearGradient(0,0,w,h);
    bg.addColorStop(0,'#102133');bg.addColorStop(1,'#192f45');
    g.fillStyle=bg;g.fillRect(0,0,w,h);g.lineCap='round';g.lineJoin='round';
    // Floor and a tiled vertical plane establish depth. The wall is at the logged Z.
    const wall=(x,y)=>[x,y,wallZ];
    const left=small?-1.06:-1.52,right=-left;
    for(let i=-9;i<=9;i++)edge(wall(i*.5,0),[i*.5,0,wallZ-5],'#34536a',.75);
    for(let i=0;i<12;i++)edge([-5,0,wallZ-i*.5],[5,0,wallZ-i*.5],'#34536a',.75);
    const surface=g.createLinearGradient(0,0,w,0);
    surface.addColorStop(0,'#385772');surface.addColorStop(1,'#1b394f');
    poly([wall(left,0),wall(right,0),wall(right,4.92),wall(left,4.92)].map(P),surface,'#4e6b7e');
    for(let i=1;i<8;i++)edge(wall(left+i*(right-left)/8,0),wall(left+i*(right-left)/8,4.92),'#446279',.65);
    for(let i=1;i<=12;i++)edge(wall(left,i*.4),wall(right,i*.4),'#446279',.65);
    const shadow=P([0,f.com[1],wallZ]);
    const shade=g.createRadialGradient(shadow[0],shadow[1],1,shadow[0],shadow[1],scale*.66);
    shade.addColorStop(0,'#06192586');shade.addColorStop(1,'#06192500');
    g.fillStyle=shade;g.fillRect(0,0,w,h);
    const anchor=(p)=>{
      const [x,y,z]=p;
      poly([[-.085,-.09],[.085,-.09],[.085,.09],[-.085,.09]].map(([dx,dy])=>P([x+dx,y+dy,z])), '#102536','#98b1c3');
      disc(p,4,accent,'#1c2433',1.4);
    };
    // The shared-spacing replay has two measured model reactions. The older
    // comparison has only one resultant. Never invent a split for that data.
    const split=f.high_contact && f.low_contact;
    const contact=split?null:f.cop;
    if(split){
      for(const row of ['low','high']){
        const p=f[row+'_contact'];
        const share=f[row+'_n']/f.wall_n;
        const r=(detail?8:5)+7*share;
        edge(p,[p[0],p[1],f.com[2]],aqua,1.6,[4,4]);
        disc(p,r+3,'#53e3d029');
        disc(p,r,'#114552',aqua,2);
        disc(p,r*.39,aqua);
      }
    }
    if(contact&&f.wall_n>0){
      const [x,y,z]=contact;
      poly([[-.14,-.125],[.14,-.125],[.14,.125],[-.14,.125]].map(([a,b])=>P([x+a,y+b,z])),
        '#31dac134',aqua,1);
      disc(contact,8,'#114552',aqua,2);
      disc(contact,2.5,aqua);
      edge(contact,[contact[0],contact[1],f.com[2]],aqua,1.6,[4,4]);
    }
    function line(side){
      const eye=f[side+'_eye'],top=f[side+'_anchor'];
      edge(eye,top,'#371d17',4.1);edge(eye,top,accent,2.6);
      anchor(top);
      const along=t=>add(eye,mul(sub(top,eye),t));
      const t=detail?.235:.49;
      arrow(along(t-.08),along(t),accent);
      edge(eye,add(f.lower,rotate(f.lower_q,[0,.16,0])),steelColour,Math.max(4,scale*.061));
      disc(eye,Math.max(4,scale*.033),'#193448',accent,2);
    }
    const steelColour='#b6c8d4';
    line('left');
    edge(f.lower,f.joint,'#8396a3',scale*.13);
    edge(f.joint,f.upper,'#9fb9cb',scale*.12);
    shell(upper,f.upper,f.upper_q);shell(lower,f.lower,f.lower_q);
    disc(f.joint,scale*.056,'#819caf','#172937',1.5);disc(f.joint,scale*.023,'#1a3348');
    line('right');
    // Force symbols are directional only. Show actual magnitudes outside the canvas.
    if(contact&&f.wall_n>0){
      const tip=[contact[0],contact[1],f.com[2]-.35];
      if(angle>.32)arrow([contact[0],contact[1],f.com[2]-.08],tip,aqua);
    }
    if(view.labels&&w>=250){
      const side=f.left_eye,along=detail?.243:.62;
      label(add(side,mul(sub(f.left_anchor,side),along)),-1,-12,small?'Line pull':'Lines pull up',accent);
      if(contact&&f.wall_n>0)label(contact,1,-29,small?'Wall push':'Wall pushes back',aqua);
      if(split){
        const top=Math.round(100*f.high_n/f.wall_n);
        label(f.high_contact,1,-20,'Upper '+top+'%',aqua);
        label(f.low_contact,1,14,'Lower '+(100-top)+'%',aqua);
      }
      label(f.lower,-1,27,small?'Load':'Test load','#e4eef7');
      if(!detail)label(f.right_anchor,1,8,small?'Fixed':'Fixed points','#d0e0eb');
    }
  }
  return {draw,rotate,camera};
})();
if(typeof module!=='undefined')module.exports=climbScene;
