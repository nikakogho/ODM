"""Local format/provenance inspection; no fitting and no physical certification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.measurement_record import import_record,audit_partitions
from simulation.scripts.run_regression import manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configuration',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('records',nargs='+',type=Path)
    args=parser.parse_args()
    if args.output.exists(): parser.error('Refusing to overwrite output')
    before=manifest(); config_bytes=args.configuration.read_bytes()
    try:
        records=[import_record(path,args.configuration) for path in args.records]
        result=audit_partitions(records)
        if args.configuration.read_bytes()!=config_bytes: raise ValueError('Configuration changed during import')
        for path,record in zip(args.records,records):
            if path.read_bytes()!=record.raw_bytes: raise ValueError('Evidence file changed during import')
    except (ValueError,OSError) as exc: parser.error(str(exc))
    result['configuration_sha256']=hashlib.sha256(config_bytes).hexdigest()
    result['inputs']=[{'record_id':r.record_id,'sha256':r.sha256,'origin':r.origin,
                       'partition':r.partition,'sample_count':r.sample_count} for r in records]
    result['source_manifest']=before; result['sources_unchanged']=before==manifest()
    if not result['sources_unchanged']: parser.error('Inspection source changed during run')
    args.output.mkdir(parents=True)
    (args.output/'configuration.json').write_bytes(config_bytes)
    for index,record in enumerate(records):
        (args.output/f'input-{index:04d}.json').write_bytes(record.raw_bytes)
    (args.output/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='source_manifest'},indent=2))


if __name__=='__main__': main()
