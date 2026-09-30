"""Four bounded power-state diagnostics, paired tolerances, one fresh prefix."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from scripts import run_n10_service_compiled as service,n10_power_loss_probe as probe,compare_n10_power_loss as compare


CASES=('combined_loss','control','pilot_loss','inverter_loss')


def sources():
    files=map(Path,(__file__,probe.__file__,compare.__file__,compare.common.__file__,service.__file__))
    return {**service.service.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}


def outcomes(report):
    start=report['fault_join']['before']['drive']['q'][7] if report['injected'] else None
    rows=[r for r in (*report['frames'],*report['samples']) if r['time_s']>=.8-1e-12]
    if start is None or not rows:return dict(injected=False)
    return dict(injected=True,final_time_s=rows[-1]['time_s'],
        maximum_downward_displacement_after_fault_m=max(0.,max(r['payload_down_m']-start for r in rows)),
        maximum_payload_speed_after_fault_m_s=max(abs(r['payload_speed_m_s']) for r in rows),
        final_payload_speed_m_s=report['final']['drive']['v'][7],
        final_motor_current_A=report['final']['drive']['circuit'][0],
        brake_heat_added_J=report['final']['drive']['brake_heat']-report['fault_join']['before']['drive']['brake_heat'],
        final_brake_mode=report['final']['modes'][1],hardware_safe=False)


def run(output):
    if output.exists():raise ValueError('Fresh campaign output required')
    output.mkdir(parents=True);before=sources();began=time.perf_counter();rows=[];pairs=[];failure=None
    prefix=service.run(output/'prefix',duration=.41,budget=600.)
    prefix_ok=prefix['failure'] is None and prefix['checks']['complete_samples'] and prefix['checks']['sources_unchanged'] and abs(prefix['duration_s']-.41)<1e-12
    if not prefix_ok:failure='Fresh prefix incomplete'
    else:
        for case in CASES:
            valid=True
            for suffix,tol in (('',1e-7),('-refined',1e-8)):
                name=case+suffix;print(dict(starting=name),flush=True)
                report=probe.run(output/'prefix/motion-start.json',output/name,case=case,tolerance=tol,budget_s=600.)
                rows.append(dict(case=name,completed=report['completed'],elapsed_s=report['elapsed_s'],outcome=outcomes(report)))
                if not report['completed'] or not report['sources_unchanged']:valid=False;failure='Incomplete diagnostic: '+name;break
            if not valid:break
            result=compare.run(output/case/'summary.json',output/(case+'-refined')/'summary.json',output/(case+'-comparison'))
            pairs.append(dict(case=case,passed=result['passed']))
            if not result['passed']:failure='Temporal comparison failed: '+case;break
    result=dict(passed=prefix_ok and len(rows)==8 and len(pairs)==4 and all(r['passed'] for r in pairs) and before==sources(),
        failure=failure,cases=rows,pairs=pairs,source_manifest=before,sources_unchanged=before==sources(),elapsed_s=time.perf_counter()-began,
        scope='Numerical verification of four 0.4-to-1.3 s power-state probes. Fault at 0.8 s; no physical safe-stop, complete-duty or N10 completion claim.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='source_manifest'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
