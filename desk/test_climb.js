const test=require('node:test');
const assert=require('node:assert/strict');
const scene=require('./climb-scene.js');
const {nearest,peak,graph}=require('./climb.js');
const data=require('../project/motion-replay.json');
const tilt=require('../project/tilt-replay.json');
const shared=require('../project/span-replay.json');

test('the primary replay shows two distinct contacts with complementary shares',()=>{
  assert.deepEqual(shared.runs.map(r=>r.person_kg),[60,70,80,90,100,110,120]);
  for(const r of shared.runs){
    assert.equal(r.frames.at(-1).phase,'BRAKE_HOLD');
    for(const f of r.frames){
      const upper=Math.round(100*f.high_n/f.wall_n);
      assert.equal(100-upper,Math.round(100*f.low_n/f.wall_n));
      assert.ok(Math.abs(f.wall_n-f.high_n-f.low_n)<.000002);
      for(const detail of [true,false]){
        const {project}=scene.camera(320,310,.87,detail,f,shared.wall_z_m);
        const [x,y]=project(f.high_contact),[u,v]=project(f.low_contact);
        assert.ok(0<x && x<320 && 0<u && u<320 && 0<y && y<v && v<310);
      }
    }
  }
});

test('playback selects real samples, including the final partial interval',()=>{
  for(const run of [...data.runs,tilt.fixed]){
    const {frames}=run;
    frames.forEach((f,i)=>assert.equal(nearest(frames,f.t),i));
    assert.equal(nearest(frames,-1),0);
    assert.equal(nearest(frames,run.duration_s+1),frames.length-1);
    assert.equal(nearest(frames,.019),1);
    const chart=graph(run,run===tilt.fixed,run.target_m??tilt.limit_rad);
    assert.equal(chart.x(0),5);
    assert.ok(Math.abs(chart.x(run.duration_s)-295)<1e-8);
    assert.doesNotMatch(chart.html,/NaN|undefined|Infinity/);
  }
});

test('the highest point is sampled and the displayed hold matches each receipt',()=>{
  for(const r of data.runs){
    assert.ok(Math.abs(peak(r.frames).rise-r.target_m-r.overshoot_m)<.0001);
    assert.equal(r.frames.at(-1).phase,'BRAKE_HOLD');
    assert.ok(Math.abs(r.frames.at(-1).rise-r.final_rise_m)<1e-8);
  }
});

test('the paired clock stops at the first recorded fault while both loads are rising',()=>{
  const active=data.runs.find(r=>r.person_kg===tilt.person_kg);
  const frames=tilt.fixed.frames;
  frames.forEach((f,i)=>assert.equal(active.frames[i].t,f.t));
  const f=frames.at(-1),other=active.frames[frames.length-1];
  assert.equal(f.t,tilt.fault_sample_s);
  assert.ok(f.tilt_rad>tilt.limit_rad && f.active_tilt_rad<tilt.limit_rad);
  assert.ok(f.vy>0 && other.vy>0 && Math.abs(f.rise-other.rise)<.003);
});

test('3D camera uses local-to-world Hamilton rotation and contains all wide shots',()=>{
  const [x,y,z]=scene.rotate([Math.SQRT1_2,Math.SQRT1_2,0,0],[0,1,0]);
  assert.ok(Math.hypot(x,y,z-1)<1e-12);
  for(const run of [...data.runs,tilt.fixed]){
    for(const f of run.frames){
      for(const [width,height] of [[160,310],[750,455]]){
        const {project}=scene.camera(width,height,.87,false,f,data.wall_z_m);
        for(const p of [f.left_eye,f.right_eye,f.lower,f.upper,f.left_anchor,f.right_anchor,f.cop]){
          const [a,b]=project(p);
          assert.ok(0<a&&a<width&&0<b&&b<height);
        }
      }
    }
  }
});
