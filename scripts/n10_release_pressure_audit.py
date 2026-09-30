"""Compare declared catalogue release pressure with actual supported histories.

Below the catalogue release value is insufficient evidence of full release,
not proof the ideal numerical pad must remain in contact. No history relabel.
"""
import argparse,hashlib,json
from pathlib import Path

PSI_PA=6894.757293
CATALOGUE_RELEASE_GAUGE_PA=85.*PSI_PA


def assess(doc):
    if not doc['passed'] or not all(doc['checks'].values()):raise ValueError('Accepted numerical cycle required')
    ambient=doc['model']['pneumatic']['plant']['ambient_pressure'];profile=doc['profile']
    # Derive actual motion-authorized state from the saved absolute schedule.
    from scripts.n10_absolute_schedule import Schedule
    p=Schedule(**profile);rows=[r for r in doc['samples'] if p.motion_start-1e-12<=r['time_s']<=p.motor_stop+1e-12]
    if not rows:raise ValueError('Actual movement/settling observations required')
    gauges=[r['gas']['chamber_pressure_Pa']-ambient for r in rows]
    return dict(start_s=doc['start_s'],end_s=doc['end_s'],sample_count=len(rows),minimum_chamber_gauge_Pa=min(gauges),maximum_chamber_gauge_Pa=max(gauges),
        catalogue_release_gauge_Pa=CATALOGUE_RELEASE_GAUGE_PA,below_catalogue_samples=sum(p<CATALOGUE_RELEASE_GAUGE_PA for p in gauges),
        pressure_envelope_supported=min(gauges)>=CATALOGUE_RELEASE_GAUGE_PA,minimum_sampled_clearance_m=min(r['pneumatic_state'][4] for r in rows),
        initial_charge_gauge_Pa=doc['model']['pneumatic']['initial_charge_Pa'],scope=__doc__)


def run(paths,output):
    if output.exists():raise ValueError('Fresh pressure-boundary audit required')
    rows=[dict(input=str(p),**assess(json.loads(p.read_bytes()))) for p in paths]
    sources=[Path(__file__),Path('docs/n10-pneumatic-brake-audit.md')]
    result=dict(completed=True,all_pressure_envelopes_supported=all(r['pressure_envelope_supported'] for r in rows),cases=rows,
        inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*paths,*sources]},scope='Catalogue-pressure evidence audit only; numerical cycle gates are unchanged. Required supply sizing/calibration remains open.')
    output.mkdir();(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.inputs,a.output)
