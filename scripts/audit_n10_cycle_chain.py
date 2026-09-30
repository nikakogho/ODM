"""Audit actual saved cycle lineage and accumulated stores, without simulation."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts import n10_thermal as thermal


def stores(state):
    s=state['drive'];p=s['pneumatic_state']
    generated=thermal.allocate([*s['circuit'][3:],s['clutch_heat'],s['brake_heat'],s['environment_heat'],*s['drive_loss_heat']])
    partition=np.array(s['thermal_energy'])+np.array(s['thermal_export'])-generated
    return dict(gas_mass_with_export_kg=p[0]+p[2]+p[6],reservoir_mass_kg=p[0],air_export_kg=p[6],
        thermal_partition_J=partition.tolist(),thermal_stored_J=s['thermal_energy'],thermal_export_J=s['thermal_export'],
        pilot_heat_J=s['valve_state'][2],ocv_V=s['circuit'][2])


def audit(docs,parent_hashes):
    if not docs or len(parent_hashes)!=len(docs):raise ValueError('Nonempty explicit actual cycle chain required')
    baseline=stores(docs[0]['initial']);rows=[];checks=[]
    for i,d in enumerate(docs):
        if d['passed'] is not True or not all(d['checks'].values()) or d['failure'] is not None or d['terminal'] is not None:
            raise ValueError('Every cycle must actually complete its mission')
        if i:
            previous=docs[i-1]
            if d['parent_checkpoint_sha256']!=parent_hashes[i-1] or d['prior']!=previous['final'] or d['model']!=previous['model']:
                raise ValueError('Exact parent checkpoint, physical state and model lineage required')
            allowed=copy.deepcopy(d['prior']);allowed['drive']['isolated']=False
            if d['initial']!=allowed:raise ValueError('Only ideal clutch isolation flag may change at re-engagement')
            previous_energy=previous['physical_energy_reference_J'] if 'physical_energy_reference_J' in previous else previous['initial_accounted_energy_J']
            if d['physical_energy_reference_J']!=previous_energy or d['initial_thermal_offset_J']!=previous['initial_thermal_offset_J']:
                raise ValueError('No cross-cycle energy reset permitted')
        start,end=d['initial']['drive'],d['final']['drive'];s=stores(d['final'])
        gas_error=abs(s['gas_mass_with_export_kg']-baseline['gas_mass_with_export_kg'])
        thermal_error=float(np.max(abs(np.array(s['thermal_partition_J'])-baseline['thermal_partition_J'])))
        temperatures=np.array(d['model']['thermal']['capacity_J_K']);temperatures=d['model']['thermal']['ambient_K']+np.array(s['thermal_stored_J'])/temperatures
        circuit=d['model']['electrical']['gear']['circuit']
        c=circuit['battery_capacity_ah']*3600/(circuit['full_voltage']-circuit['empty_voltage'])
        rows.append(dict(index=i,start_s=start['time'],end_s=end['time'],travel_m=end['q'][6]-start['q'][6],
            cumulative_travel_m=end['q'][6]-docs[0]['initial']['drive']['q'][6],
            chemical_used_this_cycle_J=.5*c*(start['circuit'][2]**2-end['circuit'][2]**2),
            gas_conservation_error_kg=gas_error,thermal_partition_error_J=thermal_error,temperature_K=temperatures.tolist(),**s))
        checks.append(gas_error<=1e-10 and thermal_error<=1e-5 and end['time']>start['time'])
    return dict(passed=all(checks),cycles=rows,thermal_owner_names=thermal.NAMES,hardware_safe=False,
        scope='Actual saved sequential missions and store continuity. No extrapolated endurance, refill, thermal equilibrium or real component rating.')


def run(directories,output):
    if output.exists():raise ValueError('Fresh chain audit receipt required')
    docs=[json.loads((p/'summary.json').read_bytes()) for p in directories]
    hashes=[]
    for p,d in zip(directories,docs):
        raw=(p/'final.json').read_bytes();cp=json.loads(raw);runtime=cp['runtime']
        canonical=json.dumps(runtime['payload'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        if hashlib.sha256(canonical).hexdigest()!=runtime['sha256'] or runtime['payload']['state']!=d['final'] or cp['source_manifest']!=d['source_manifest']:
            raise ValueError('Actual integrity-checked final checkpoint required')
        hashes.append(hashlib.sha256(raw).hexdigest())
    result=audit(docs,hashes);current={}
    for d in docs:
        for name,digest in d['source_manifest'].items():current[name]=current.get(name,True) and Path(name).is_file() and hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
    result.update(source_files_current=current,inputs={str(p/name):hashlib.sha256((p/name).read_bytes()).hexdigest() for p in directories for name in ('summary.json','final.json')},
        audit_sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(thermal.__file__))})
    result['passed'] &= all(current.values());output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('source_files_current','inputs','audit_sources')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directories',nargs='+',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raise SystemExit(0 if run(a.directories,a.output)['passed'] else 1)
