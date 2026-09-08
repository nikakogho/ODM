"""Recover report from intact raw trajectories after NumPy-bool JSON failure.

This does not rerun or claim a new solver-source baseline. The original run
script hash stays in the raw artifact; this analysis script is hashed separately.
"""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_world_hybrid as m
out=ROOT/'results/r13d-world-orientation'
raw=json.loads((out/'partial.json').read_text(encoding='utf-8')); rows=raw['rows']
complete=len(rows)==2 and all(r['failure'] is None for r in rows)
change=float(np.max(abs(np.array(rows[0]['trace'][-1]['v'])-rows[1]['trace'][-1]['v'])))
gates={'complete':complete,'restart_exact':all(r['restart_exact'] for r in rows),
       'pi_crossed':complete and all(r['trace'][0]['q'][9]>0>r['trace'][-1]['q'][9] for r in rows),
       'rotor_stopped':complete and all(abs(r['trace'][-1]['v'][14])<1e-9 for r in rows),
       'events_resolved':complete and all(r['events'] for r in rows),
       'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
       'momentum_under_1e_7':max(max(t['momentum_error']) for r in rows for t in r['trace'])<1e-7,
       'constraint_under_1e_9_m':max(t['constraint_gap'] for r in rows for t in r['trace'])<1e-9,
       'velocity_refinement_under_1e_7':complete and change<1e-7,
       'sources_unchanged':raw['sources']==m.sources()}
report={**raw,'checkpoint':'R13.d unrestricted world orientation','R13_complete':False,
        'passed':all(gates.values()),'gates':gates,'velocity_change':change,
        'report_recovery':'Original summary serialization failed on NumPy bool; raw runs retained and evaluated without rerunning.',
        'analysis_script_hash':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'raw_sha256':hashlib.sha256((out/'partial.json').read_bytes()).hexdigest()}
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'gates':gates,'velocity_change':change}),flush=True)
raise SystemExit(0 if report['passed'] else 1)
