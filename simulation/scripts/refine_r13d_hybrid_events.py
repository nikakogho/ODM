"""Refine event brackets independently of the mechanical timestep."""
import hashlib
import json
from pathlib import Path
import numpy as np
from run_r13d_hybrid import trial,restart,ROOT

out=ROOT/'results/r13d-hybrid-event-refinement'; out.mkdir(parents=True,exist_ok=True)
paths=(Path(__file__),Path(__file__).with_name('run_r13d_hybrid.py'))
script_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}; sources=restart.sources(); rows=[]
for tolerance in (1e-10,1e-11,1e-12):
    row=trial(5e-6,event_tolerance=tolerance); rows.append(row)
    print(json.dumps({'tolerance':tolerance,'failure':row['failure'],'elapsed_s':row['elapsed_s'],'restart_exact':row['restart_exact']}),flush=True)
    (out/'partial.json').write_text(json.dumps({'rows':rows,'sources':sources,'scripts':script_hashes},indent=2)+'\n',encoding='utf-8')
complete=all(r['failure'] is None for r in rows)
changes=[float(np.max(abs(np.array(a['trace'][-1]['v'])-np.array(b['trace'][-1]['v'])))) for a,b in zip(rows,rows[1:])]
sequences=[[(e['reason'],e['before'],e['after']) for e in r['events']] for r in rows]
gates={'complete':complete,'restart_exact':all(r['restart_exact'] for r in rows),
       'event_sequence_stable':sequences[0]==sequences[1]==sequences[2],
       'brackets_meet_requested_tolerance':complete and all(all(e['bracket_end']-e['time']<=r['event_tolerance']*1.01 for e in r['events']) for r in rows),
       'velocity_refinement':complete and changes[-1]<max(1e-10,changes[0]*.6),
       'fine_velocity_difference_under_1e_8':complete and changes[-1]<1e-8,
       'energy_under_1e_9_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-9,
       'sources_unchanged':sources==restart.sources() and script_hashes=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
report={'checkpoint':'R13.d independent event-tolerance refinement','R13_complete':False,'gates':gates,'passed':all(gates.values()),'rows':rows,'velocity_changes':changes,'sources':sources,'scripts':script_hashes}
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'gates':gates,'velocity_changes':changes}),flush=True)
raise SystemExit(0 if report['passed'] else 1)
