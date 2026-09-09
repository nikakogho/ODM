// Independent minimal native front end for the experimental engine.
#include <mujoco/mujoco.h>
#include <chrono>
#include <cmath>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <vector>

void read(std::istream& input, mjtNum* values, int count) {
  for (int i=0;i<count;++i) {
    if (!(input>>values[i]) || !std::isfinite(values[i])) throw std::runtime_error("invalid initial state");
  }
}
void array(std::ostream& output,const mjtNum* values,int n) {
  output<<'[';
  for(int i=0;i<n;++i) { if(i) output<<','; if(!std::isfinite(values[i])) throw std::runtime_error("nonfinite result"); output<<values[i]; }
  output<<']';
}
int main(int argc,char** argv) {
  if(argc!=5) { std::cerr<<"model.xml initial.txt even_steps result.json\n"; return 2; }
  try {
    char error[2048]={}; auto* m=mj_loadXML(argv[1],nullptr,error,sizeof(error));
    if(!m) throw std::runtime_error(error);
    auto* d=mj_makeData(m); std::ifstream initial(argv[2]);
    read(initial,d->qpos,m->nq); read(initial,d->qvel,m->nv); read(initial,d->qfrc_applied,m->nv);
    std::string trailing; if(initial>>trailing) throw std::runtime_error("trailing state data");
    auto steps=std::stoll(argv[3]); if(steps<=0 || steps%2) throw std::runtime_error("positive even step count required");
    mj_forward(m,d); double energy0=d->energy[0]+d->energy[1];
    auto start=std::chrono::steady_clock::now();
    for(long long i=0;i<steps/2;++i) mj_step(m,d);
    unsigned spec=mjSTATE_INTEGRATION; std::vector<mjtNum> snapshot(mj_stateSize(m,spec)); mj_getState(m,d,snapshot.data(),spec);
    for(long long i=0;i<steps/2;++i) mj_step(m,d);
    double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    mj_forward(m,d); auto* resumed=mj_makeData(m); mj_setState(m,resumed,snapshot.data(),spec); mj_forward(m,resumed);
    for(long long i=0;i<steps/2;++i) mj_step(m,resumed);
    bool exact=!std::memcmp(d->qpos,resumed->qpos,m->nq*sizeof(mjtNum)) && !std::memcmp(d->qvel,resumed->qvel,m->nv*sizeof(mjtNum));
    std::ofstream out(argv[4]); if(!out) throw std::runtime_error("cannot open output"); out<<std::setprecision(17);
    out<<"{\"version\":\""<<mj_versionString()<<"\",\"steps\":"<<steps<<",\"time\":"<<d->time<<",\"elapsed_s\":"<<elapsed
       <<",\"restart_exact\":"<<(exact?"true":"false")<<",\"initial_energy\":"<<energy0<<",\"final_energy\":"<<d->energy[0]+d->energy[1]
       <<",\"contacts\":"<<d->ncon<<",\"qpos\":"; array(out,d->qpos,m->nq); out<<",\"qvel\":"; array(out,d->qvel,m->nv);
    out<<",\"warnings\":["; for(int i=0;i<mjNWARNING;++i){if(i)out<<',';out<<d->warning[i].number;} out<<"]}\n";
    mj_deleteData(resumed); mj_deleteData(d); mj_deleteModel(m); return 0;
  } catch(const std::exception& e) { std::cerr<<e.what()<<'\n'; return 1; }
}
