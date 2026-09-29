"""Decision-output comparison of complete source-frozen supported stress runs."""
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np


def common_frames(r):
    rows={round(f['time_s']/.01):f for f in r['frames'] if abs(f['time_s']/.01-round(f['time_s']/.01))<1e-8}
    expected=range(int(np.floor((r['duration_s']+1e-10)/.01))+1)
    if set(rows)!=set(expected):raise ValueError('Complete common 10 ms output clock required')
    return [rows[i] for i in expected]


def compare(a,b):
    for r in (a,b):
        if not all(r[k] for k in ('completed','conservation_pass','sources_unchanged')):raise ValueError('Complete conservative source-frozen runs required')
        if abs(r['accepted_end_s']-r['duration_s'])>1e-10:raise ValueError('Full duration required')
    for key in ('kind','ea_N','viscosity_N_s','duration_s','sources'):
        if a[key]!=b[key]:raise ValueError('Matching physical scenario and source required: '+key)
    def inputs(r):
        c=copy.deepcopy(r['input']);c['input']['cable'].pop('cells');return c
    if inputs(a)!=inputs(b):raise ValueError('Same physical input apart from cable mesh required')
    fa,fb=common_frames(a),common_frames(b);metrics={}
    def metric(name,x,y,absolute,relative=0.,vector=False):
        x=np.asarray(x);y=np.asarray(y);error=np.abs(x-y);limit=absolute+relative*np.maximum(abs(x),abs(y))
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):raise ValueError('Finite comparison outputs required')
        if vector:
            if x.ndim!=2 or x.shape[-1]!=3 or x.shape!=y.shape:raise ValueError('Matching three-component vector outputs required')
            error=np.linalg.norm(x-y,axis=-1);limit=absolute+relative*np.maximum(np.linalg.norm(x,axis=-1),np.linalg.norm(y,axis=-1))
        metrics[name]=dict(max_error=float(np.max(error)),pass_=bool(np.all(error<=limit)),absolute_gate=absolute,relative_gate=relative)
    for name,field,slice_,gate in (('carrier_position','q',slice(0,3),.002),('carrier_velocity','v',slice(0,3),.005),
        ('carrier_orientation','q',slice(3,6),.005),('person_position','q',slice(-8,-5),.002),
        ('person_velocity','v',slice(-8,-5),.005),('person_orientation','q',slice(-5,-2),.005),
        ('hook_position','q',slice(-11,-8),.002),('hook_velocity','v',slice(-11,-8),.005)):
        metric(name,[f[field][slice_] for f in fa],[f[field][slice_] for f in fb],gate,vector=True)
    for name,index,gate in (('paid_length',6,.002),):
        metric(name,[f['q'][index] for f in fa],[f['q'][index] for f in fb],gate)
    metric('motor_current',[f['circuit'][0] for f in fa],[f['circuit'][0] for f in fb],.2)
    metric('paid_rate',[f['v'][6] for f in fa],[f['v'][6] for f in fb],.005)
    for name in ('receiver_force_N','strap_0_force_N','strap_1_force_N'):
        metric(name,[f['outputs'][name] for f in fa],[f['outputs'][name] for f in fb],2.,.005)
        metric('peak_'+name,[a['peaks'][name]],[b['peaks'][name]],2.,.005)
        vector_name=name.replace('_N','_vector_N')
        if any(vector_name not in f['outputs'] for f in fa+fb):raise ValueError('Full force vectors required; historical magnitude-only receipts are not directional qualification')
        metric(vector_name,[f['outputs'][vector_name] for f in fa],[f['outputs'][vector_name] for f in fb],2.,.005,vector=True)
    event_names=([e['name'] for e in a['events']]==[e['name'] for e in b['events']])
    event_error=max((abs(x['time_s']-y['time_s']) for x,y in zip(a['events'],b['events'])),default=0.)
    events_pass=event_names and event_error<=.0001
    sampled_energy=all(max(abs(f['energy_error_J']) for f in r['frames'])<=r['energy_gate_J'] for r in (a,b))
    return dict(passed=all(m['pass_'] for m in metrics.values()) and events_pass and sampled_energy,metrics=metrics,
        events_pass=events_pass,event_time_error_s=event_error,sampled_energy_pass=sampled_energy,
        scope='Supported assembly decision outputs including vector loads; not internal cable fields, free suspension, brake engagement or full N09')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('a',type=Path);p.add_argument('b',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    result=compare(json.loads(args.a.read_text()),json.loads(args.b.read_text()))
    result['inputs']={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.a,args.b)}
    result['comparison_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    print(result);raise SystemExit(0 if result['passed'] else 1)
