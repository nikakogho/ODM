"""Recover strict report from completed raw runs; preserve original run hash."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_articulated_hybrid as m
from simulation.src.odm_sim import r13_reporting as reporting
from simulation.scripts.run_r13d_articulated_hybrid import fixture
out=ROOT/'results/r13d-articulated-hybrid'
raw=json.loads((out/'partial.json').read_text(encoding='utf-8')); rows=raw['rows']
complete=len(rows)==2 and all(r['failure'] is None for r in rows)
difference=float(np.max(abs(np.array(rows[0]['final'])-rows[1]['final'])))
baseline=json.loads((ROOT/'results/r13d-contracted-inertia/full-verification/regression.json').read_text(encoding='utf-8'))['source_manifest']
fixture_files=('tests/test_r13_articulated_material.py','tests/test_r13_storage_chain.py','scenarios/stage_08a_multibody_3d.json')
fixture_hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in fixture_files}
unchanged_fixtures=all(baseline[name.replace('/','\\')]==value for name,value in fixture_hashes.items())
gates={'complete':complete,'restart_exact':all(r['restart_exact'] for r in rows),'rotor_stopped':complete and all(abs(r['trace'][-1]['rotor_speed'])<1e-9 for r in rows),
       'events_present':complete and all(r['events'] for r in rows),'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
       'momentum_under_1e_8':max(max(t['momentum_error']) for r in rows for t in r['trace'])<1e-8,
       'joint_gap_under_1e_8_m':max(t['joint_gap'] for r in rows for t in r['trace'])<1e-8,
       'refinement_under_1e_7':complete and difference<1e-7,'sources_unchanged':raw['sources']==m.sources(),
       'fixture_files_match_prior_full_regression':unchanged_fixtures,
       'event_sequence_stable':[[e['after'] for e in r['events']] for r in rows][0]==[[e['after'] for e in r['events']] for r in rows][1],
       'event_brackets_under_1_01e_12_s':all(e['bracket_end']-e['time']<=1.01e-12 for r in rows for e in r['events'])}
report={**raw,'checkpoint':'R13.d evolving common articulated hybrid','R13_complete':False,'passed':all(gates.values()),'gates':gates,'maximum_final_state_difference':difference,
        'configuration_recovered_from_unchanged_fixture':m.configuration(fixture()[0]),'fixture_hashes':fixture_hashes,
        'report_recovery':'Original summary failed on a NumPy Boolean after raw runs completed. Finalized from saved trajectories without rerunning; original script hash retained.',
        'analysis_script_hash':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'reporting_source_hash':hashlib.sha256(Path(reporting.__file__).read_bytes()).hexdigest(),
        'raw_sha256':hashlib.sha256((out/'partial.json').read_bytes()).hexdigest(),
        'scope':'Zero-gravity soft-material coupled reference, not actual supported ascent or physical validation.'}
(out/'summary.json').write_text(reporting.dumps(report),encoding='utf-8')
print(reporting.dumps({'passed':report['passed'],'gates':gates,'maximum_final_state_difference':difference}),flush=True)
raise SystemExit(0 if report['passed'] else 1)
