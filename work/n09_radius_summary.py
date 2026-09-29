"""Recover only the summary after V1's strict historical-type restore failed.

No trajectory is rerun/relabelled. Each original case retains its own hashes.
"""
import hashlib,json,re
from pathlib import Path
from scripts import n04_model as a,artifact_json
from work.n09_route_development import route_clearance


def main():
    folder=Path('work/n09-radius-correction-v1');output=folder/'summary.json'
    if output.exists():raise ValueError('Do not overwrite a receipt')
    cases=[json.loads((folder/name).read_text()) for name in ('hold16-1e-06.json','hold16-1e-07.json','hold32-1e-06.json')]
    state=json.loads((folder/'state.json').read_text());c=state['input'];m,_,_,_=a.build(c)
    if artifact_json.normalize(__import__('dataclasses').asdict(m))!=state['model']:raise ValueError('Model changed after run')
    log=(folder/'tests.log').read_text();count=re.search(r'Ran (\d+) tests',log)
    if not count or not log.rstrip().endswith('OK'):raise ValueError('Successful test receipt required')
    physical=a.source_manifest()
    matched=all(all(x['sources'].get(k)==v for k,v in physical.items()) for x in cases)
    old=json.loads(Path('work/n09-open-frame-join-v1/state.json').read_text())['model']['mechanical']
    oldr=(old['core_radius']**2+old['diameter']**2*(old['total_length']-8.)/(4*old['width']*old['packing']))**.5
    nowr=float(a.d.ports.radius(m.mechanical,8.));load=cases[0]['package']['total_mass_kg']*9.81
    result=dict(tests=int(count.group(1)),cases=[{k:x[k] for k in ('passed','completed','sources_unchanged','failure','peaks','wall_s','local_cells','tolerance')} for x in cases],
        passed=matched and all(x['passed'] and x['sources_unchanged'] for x in cases),current_physical_sources_match_case_sources=matched,
        physical_sources=physical,summary_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        report=cases[0]['package'],clearance=route_clearance.inspect(folder/'state.json'),
        radius_at_8m_m=dict(historical=oldr,corrected=nowr),
        static_zero_fleet_torque_at_8m_Nm=dict(historical=load*oldr,corrected=load*nowr),
        recovery='Original run completed 19 tests and three holds, then reporting failed while restoring historical int/float types. This summary uses saved scalar geometry directly, without modifying or rerunning the original cases.',
        limits='Radius/initialization checks only. Affected old mission receipts remain historical, not requalified.')
    output.write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('physical_sources','report','clearance','cases')},flush=True)


if __name__=='__main__':main()
