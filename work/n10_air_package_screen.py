"""Replace invalid air-supply lump with explicit known bare-part/gas candidates.

Equipment AABB screening only; still excludes valves/relief/fittings/mounts
not specified here, tube pressure dynamics and full person/motion clearance.
"""
import argparse,copy,hashlib,json
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import n03_package as package,n10_caliper_bank as bank,artifact_json


def part(name,mass,center,dims,source,group='release'):
    return dict(name=name,group=group,mass_kg=float(mass),center_m=list(center),dimensions_m=list(dims),owner='equipment',mass_basis='published_comparator' if group!='pneumatic_gas' else 'ideal_gas_initial_state',source=source,shape='uniform_box_proxy',price=None,price_status='unquoted',dimensions_status='drawing envelope or explicitly provisional; uniform mass/tensor proxy',rotation=np.eye(3).tolist())


def candidate(original,center,*,parameters=None,gravity=(0.,-9.81,0.)):
    package.audit(original)
    doc=copy.deepcopy(original);old=[r for r in doc['components'] if r['name']=='brake_release_supply']
    if len(old)!=1:raise ValueError('Exactly one old supply allocation required')
    if old[0]['owner']!='equipment' or old[0]['group']!='release':raise ValueError('Old supply must have the declared equipment owner')
    if any(r['group']=='pneumatic_gas' or r['name'].startswith(('air_tank_','air_buffer_','air_regulator_')) for r in doc['components']):raise ValueError('Existing air inventory cannot be added twice')
    center=package.mp.array(center,(3,));gravity=package.mp.array(gravity,(3,))
    doc['components']=[r for r in doc['components'] if r['name']!='brake_release_supply']
    center=np.asarray(center);buffer=center+[0.,.16,0.];regulator=center+[.25,0.,0.]
    parts=[part('air_tank_5L_dry',3.581,center,[.333,.198,.164],'Festo CRVZS-5 192159 current mass; archived 2017/05 drawing checked; conservative dimensional envelope; no fitting clearance'),
           part('air_buffer_04L_dry',.543,buffer,[.242,.088,.056],'Festo CRVZS-0.4; body plus clips envelope H+H1; conservative tolerance allowance'),
           part('air_regulator_dry',.350,regulator,[.10,.12,.08],'Festo LR 159625 mass; envelope is an UNVERIFIED allowance, not drawing fit')]
    # New candidate uses 5 L/0.4 L geometry, with the existing conservative
    # 4 L tank state and a 0.4 L manifold. No old passing trace is changed.
    p=bank.Parameters(friction_coefficient=.35);p=replace(p,supply=replace(p.supply,caliper=replace(p.supply.caliper,reservoir_volume=.0004)),relief=bank.relief_port.Parameters()) if parameters is None else parameters
    if not isinstance(p,bank.Parameters) or p.supply.count!=4:raise ValueError('Four physical calipers required')
    # This candidate binds a particular pressure-vessel size, not arbitrary
    # volumes hidden inside the same dry mass/envelope. A changed vessel needs
    # a new package candidate, while pressure/temperature/valve inputs may vary.
    if p.supply.tank_volume!=.004 or p.supply.caliper.reservoir_volume!=.0004:raise ValueError('Gas volume must match this conservative vessel candidate')
    calipers=[r for r in doc['components'] if r['group']=='caliper']
    if len(calipers)!=4:raise ValueError('Four named calipers required')
    axes=tuple(tuple(np.asarray(r['rotation'])@np.array([0.,1.,0.])) for r in calipers)
    p=replace(p,piston_axes_local=axes)
    g=p.supply.caliper;y=bank.initial(p,np.asarray(axes)@gravity)
    parts.extend([part('air_tank_initial_gas',y[0],center+[0.,.018,0.],[.28,.14,.14],f'Initial 4 L / {p.supply.initial_gauge:g} Pa gauge / {g.ambient_temperature:g} K ideal gas; spatial proxy',group='pneumatic_gas'),
                  part('air_buffer_initial_gas',y[2],buffer+[0.,.008,0.],[.20,.04,.04],'Initial 0.4 L manifold at ambient; spatial proxy',group='pneumatic_gas')])
    for i,row in enumerate(calipers):
        parts.append(part(row['name']+'_initial_gas',y[5+8*i],row['center_m'],[.118,.014,.118],'Ambient chamber gas at initial piston equilibrium; gas location/box tensor PROVISIONAL',group='pneumatic_gas'))
    doc['components'].extend(parts)
    # This mass snapshot must not masquerade as a variable-mass runtime.
    doc['air_inventory']=dict(schema='n10-initial-gas-inventory-v1',
        parameters=artifact_json.normalize(asdict(p)),gravity_assembly_m_s2=gravity.tolist(),
        caliper_order=[r['name'] for r in calipers],initial_bank_state=y.tolist(),
        gas_rows=[r['name'] for r in parts if r['group']=='pneumatic_gas'],
        use='Initial package mass snapshot only; regenerate on changed inputs; not flowing mechanics',
        mass_locations='Explicit provisional centers and uniform-box tensors, not measured gas distribution')
    package.audit(doc)
    return doc,p,old[0]['mass_kg'],parts


def run(out):
    if out.exists():raise ValueError('Fresh package candidate required')
    out.mkdir();parent=Path('work/n10-caliper-geometry-screen-v1/candidate.json');original=json.loads(parent.read_bytes());before=package.audit(original)
    files=[parent,Path(__file__),Path(package.__file__),Path(package.mp.__file__),Path(bank.__file__),Path(bank.supply.__file__),Path(bank.supply.gas.__file__),Path('work/n10-air-package-sources-v2/crvzs-family-archive.pdf'),Path('work/n10-air-package-sources-v2/crvzs-5.pdf')]
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};cases=[];candidates=[]
    for height in (.1,.3,.5):
        for depth in (.25,.4,.55,.7):
            doc,p,removed,parts=candidate(original,[0.,height,depth]);audit=package.audit(doc);dry_names={r['name'] for r in parts if r['group']!='pneumatic_gas'}
            hits=[pair for pair in audit['proxy_overlaps'] if any(n in dry_names for n in pair) and not any('initial_gas' in n for n in pair)]
            delta=sum(r['mass_kg'] for r in parts)-removed
            if abs(audit['total_installed_kg']-before['total_installed_kg']-delta)>1e-10:raise ValueError('Exact-once added inventory required')
            cases.append(dict(center=[0.,height,depth],unwanted_dry_proxy_hits=hits,total_installed_kg=audit['total_installed_kg'],added_kg=delta,envelope_m=audit['envelope_dimensions_m'],gas_kg=sum(r['mass_kg'] for r in parts if r['group']=='pneumatic_gas')));candidates.append((doc,p))
    best=min(range(len(cases)),key=lambda i:(len(cases[i]['unwanted_dry_proxy_hits']),np.prod(cases[i]['envelope_m'])))
    doc,p=candidates[best];result=dict(scope=__doc__,sources=sources,cases=cases,best_index=best,best=cases[best],package_qualified=False,hardware_qualified=False,missing=['valves','relief body','shutoff/sensors','fittings/hoses','mounts','gas spatial tensor qualification','finite clutch inventory','temperature resolution','full person and moving route clearance'],sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');(out/'candidate.json').write_text(artifact_json.dumps(doc),encoding='utf-8');(out/'bank-parameters.json').write_text(artifact_json.dumps(asdict(p)),encoding='utf-8');print(result['best'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
