"""Validate and seal the approved prospective N-programme contract."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'simulation/configs/n-programme-v1.json'
PLAN=ROOT/'docs/big-picture-roadmap-2026-09-24.md'


def validate(c):
    if c['schema_version']!=1 or c['fixed']['maximum_person_mass_kg']!=120 or c['fixed']['motor_count']!=2 or c['fixed']['motor_kv_rpm_per_V']!=140:raise ValueError('Fixed user constraints changed')
    if set(c['provisional']['person_masses_kg'])!={60,90,120}:raise ValueError('Required mass probes')
    if any(c['external_claims'].values()):raise ValueError('Unsupported external/system claim')
    for rows in (c['scenarios'],c['capabilities']):
        if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate identifier')
    if len(c['scenarios'])!=14 or len(c['capabilities'])<7:raise ValueError('Missing declared coverage')
    for row in c['scenarios']:
        if not row.get('support') or not row.get('expected') or row['lines'] not in (1,2):raise ValueError('Incomplete scenario boundary')
    for row in c['capabilities']:
        for name in ('report','entry'):
            p=(ROOT/row[name]).resolve()
            if not p.is_relative_to(ROOT) or not p.is_file():raise ValueError('Missing or escaped evidence path')
        if not row.get('command') or 'python' not in row['command']:raise ValueError('Reproduction command required')
    if not c['acceptance']['historical_failures_must_remain'] or not c['acceptance']['independent_reference_required']:raise ValueError('Qualification contract weakened')
    for key,value in c['acceptance'].items():
        if key.endswith(('_m','_m_s','_rad','_N','_A','_K','_s','_J','_relative')) and (type(value) not in (int,float) or not 0<value<float('inf')):raise ValueError('Finite positive budget')
    return c


def mapping():
    text=PLAN.read_text(encoding='utf-8');sections=re.split(r'^### (N\d{2}) — ',text,flags=re.M);result={}
    for i in range(1,len(sections),2):
        name=sections[i];body=sections[i+1];ids=set()
        match=re.search(r'\*\*R mapping:\*\*(.*)',body)
        if not match:raise ValueError('Missing R mapping')
        for m in re.finditer(r'R(\d{2})(?:–R(\d{2}))?',match[1]):ids.update(range(int(m[1]),int(m[2] or m[1])+1))
        result[name]=dict(name=body.splitlines()[0],r_ids=[f'R{j:02}' for j in sorted(ids)],status='open')
    if list(result)!=[f'N{i:02}' for i in range(1,23)] or {r for x in result.values() for r in x['r_ids']}!={f'R{i:02}' for i in range(1,41)}:raise ValueError('Incomplete roadmap coverage')
    return result


def seal(output):
    if output.exists():raise ValueError('Fresh output required')
    c=validate(json.loads(CONFIG.read_text()));milestones=mapping()
    files={CONFIG,PLAN,Path(__file__)}|{ROOT/r[k] for r in c['capabilities'] for k in ('entry','report')}
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    report=dict(contract=c,milestones=milestones,manifest=hashes,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),passed=True,scope='Prospective contract audit, not simulation or parent R completion')
    output.mkdir(parents=True);(output/'contract.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=seal(a.output)
    print(dict(passed=r['passed'],milestones=len(r['milestones']),scenarios=len(r['contract']['scenarios']),capabilities=len(r['contract']['capabilities'])))
