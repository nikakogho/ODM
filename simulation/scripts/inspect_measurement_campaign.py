"""Cross-configuration evidence/partition audit; no fitting or physical validation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.measurement_record import parse_record,audit_partitions,exact_keys,unique_object
from simulation.scripts.run_regression import manifest


def relative_file(root,value):
    if not isinstance(value,str) or not value.strip() or ':' in value: raise ValueError('Portable relative evidence path required')
    parts=value.replace('\\','/').split('/')
    if any(part in ('','..','.') for part in parts): raise ValueError('Evidence path must stay inside the catalogue folder')
    path=root.joinpath(*parts).resolve(strict=True)
    if not path.is_relative_to(root.resolve()) or not path.is_file(): raise ValueError('Evidence path escapes the catalogue folder or is not a file')
    return path


def inspect(catalogue):
    catalogue=Path(catalogue).resolve(strict=True); raw=catalogue.read_bytes()
    data=json.loads(raw,object_pairs_hook=unique_object)
    exact_keys(data,('schema_version','entries'),'campaign')
    if type(data['schema_version']) is not int or data['schema_version']!=1: raise ValueError('Unsupported campaign schema')
    if not isinstance(data['entries'],list) or not data['entries']: raise ValueError('Nonempty campaign entries required')
    snapshots={catalogue:raw}; records=[]; bindings=[]; configurations={}
    def read(path):
        if path not in snapshots: snapshots[path]=path.read_bytes()
        return snapshots[path]
    for entry in data['entries']:
        exact_keys(entry,('record','configuration'),'entry')
        record_path=relative_file(catalogue.parent,entry['record']); config_path=relative_file(catalogue.parent,entry['configuration'])
        config=read(config_path); digest=hashlib.sha256(config).hexdigest(); record=parse_record(read(record_path))
        if record.document()['configuration_sha256']!=digest: raise ValueError('Record configuration binding mismatch')
        records.append(record); configurations.setdefault(digest,config)
        bindings.append(dict(record_id=record.record_id,sha256=record.sha256,configuration_sha256=digest,
                             experiment_group=record.experiment_group,partition=record.partition,origin=record.origin))
    result=audit_partitions(records)
    result.update(configurations=len(configurations),bindings=bindings,catalogue_sha256=hashlib.sha256(raw).hexdigest(),
                  inputs={str(p.relative_to(catalogue.parent)):hashlib.sha256(b).hexdigest() for p,b in snapshots.items()})
    if not all(path.read_bytes()==b for path,b in snapshots.items()): raise ValueError('Campaign inputs changed during inspection')
    return result,records,configurations,snapshots,raw


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--catalogue',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest()
    try: result,records,configs,snapshots,raw=inspect(a.catalogue)
    except (ValueError,OSError) as exc: p.error(str(exc))
    if before!=manifest(): p.error('Source changed during inspection')
    a.output.mkdir(parents=True); (a.output/'catalogue.json').write_bytes(raw)
    for index,record in enumerate(records): (a.output/f'record-{index:04d}.json').write_bytes(record.raw_bytes)
    for digest,config in configs.items(): (a.output/f'configuration-{digest}.json').write_bytes(config)
    result.update(source_manifest=before,sources_unchanged=before==manifest(),inputs_unchanged=all(p.read_bytes()==b for p,b in snapshots.items()))
    (a.output/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='source_manifest'},indent=2))
    return 0 if result['sources_unchanged'] and result['inputs_unchanged'] else 1


if __name__=='__main__': raise SystemExit(main())
