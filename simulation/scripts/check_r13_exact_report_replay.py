"""Compare declared physical fields of fresh campaign rows with retained rows."""
import argparse
import hashlib
import json
from pathlib import Path


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--old',type=Path,required=True); p.add_argument('--new',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--keys',nargs='+',default=['mesh','dt','amplitude_Nm'])
    p.add_argument('--fields',nargs='+',default=['angle','omega','trace','final_positions','final_velocity']); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite replay evidence')
    old=json.loads(a.old.read_text())['rows']; new=json.loads(a.new.read_text())['rows']
    def identity(row): return json.dumps({key:row[key] for key in a.keys},sort_keys=True)
    lookup={identity(row):row for row in old}
    if len(lookup)!=len(old): raise SystemExit('Ambiguous reference row identity')
    rows=[]
    for row in new:
        key=identity(row)
        if key not in lookup: raise SystemExit('No exact input-matched reference row')
        fields={field:row[field]==lookup[key][field] for field in a.fields}
        rows.append({'identity':json.loads(key),'exact_fields':fields,'passed':all(fields.values())})
    report={'rows':rows,'passed':bool(rows) and all(row['passed'] for row in rows),'old_sha256':hashlib.sha256(a.old.read_bytes()).hexdigest(),
            'new_sha256':hashlib.sha256(a.new.read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    a.output.mkdir(parents=True); (a.output/'summary.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
