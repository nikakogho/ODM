"""Independent output gates and axial-wave relevance, not hardware validation."""
import argparse
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.stage10b_guides_terminations_capstan_storage import distributed_dynamic_stiffness
from simulation.scripts.run_regression import manifest


def accept(row):
    s=row.get('summary',{}); faults=row.get('fault_requested','none')!='none'
    operation={'reached_terminal':row.get('execution_completed') is True,'receivers_retained':s.get('receiver_seated_throughout') is True,
        'wall_retained':s.get('wall_support_lost_during_ascent') is False,'no_support_release':s.get('support_release_occurred') is False,
        'brakes_applied':s.get('holding_brakes_applied_at_terminal') is True}
    if faults:
        operation['fault_held']=s.get('terminal_state')=='I2_2C_FAULT_BRAKE_HELD'
        operation['no_ground_used']=s.get('ground_used_during_ascent') is False
        # Inherited supported-ascent scenario bound, not a new safety claim.
        descent=s.get('fault_descent_m')
        operation['fault_descent_within_015m']=type(descent) in (float,int) and math.isfinite(descent) and 0<=descent<=.15
        speed=s.get('final_com_speed_m_per_s')
        operation['terminal_speed_within_005m_s']=type(speed) in (float,int) and math.isfinite(speed) and 0<=speed<=.05
    else:
        operation['command_completed']=s.get('completed') is True
        for key,limit in [('final_rise_error_m',.004),('maximum_height_overshoot_m',.061)]:
            v=s.get(key); operation[key]=type(v) in (int,float) and math.isfinite(v) and 0<=v<=limit
    return dict(name=row['name'],operation_gates=operation,numerical_gates=row.get('numerical_gates',{}),
        accepted=all(operation.values()) and bool(row.get('numerical_gates')) and all(row['numerical_gates'].values()))


def wave_screen():
    rows=[]
    for length in (3.4,16.,25.):
        for density in (.015,.05):
            for ea in (1.25e6,2.5e6):
                for f in (.1,1.,10.,50.,100.):
                    a=distributed_dynamic_stiffness(length,ea,density,1e6,f,16)
                    b=distributed_dynamic_stiffness(length,ea,density,1e6,f,64)
                    static=1/(length/ea+1/1e6)
                    discrepancy=abs(b['continuum_stiffness_n_per_m']/static-1)
                    rows.append(dict(length_m=length,density_kg_m=density,ea_n=ea,frequency_hz=f,
                        static_stiffness_n_m=static,continuum_stiffness_n_m=b['continuum_stiffness_n_per_m'],
                        static_relative_discrepancy=discrepancy,implied_800n_discrepancy_n=800*discrepancy,
                        mesh16_error=a['discrete_vs_continuum_relative_error'],mesh64_error=b['discrete_vs_continuum_relative_error'],
                        detail_screen_triggered=discrepancy>.01))
    return rows


def compare(a,b):
    if not a.get('execution_completed') or not b.get('execution_completed'): return dict(comparable=False,passed=False)
    sa,sb=a['summary'],b['summary']; position=math.dist(sa['final_com_m'],sb['final_com_m']); tension=abs(sa['maximum_tension_n']-sb['maximum_tension_n'])
    same=sa['terminal_state']==sb['terminal_state'] and sa['fault_code']==sb['fault_code']
    return dict(comparable=True,final_position_difference_m=position,peak_tension_difference_n=tension,same_terminal_outcome=same,passed=position<=.002 and tension<=2 and same)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--campaign',type=Path);p.add_argument('--reference',type=Path);p.add_argument('--waves',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    before=manifest(); report=dict(hardware_predictive=False)
    if a.waves: report['wave_screen']=wave_screen()
    if a.campaign:
        raw=(a.campaign/'summary.json').read_bytes(); report['campaign']=str(a.campaign); report['assessment']=[accept(r) for r in json.loads(raw)['rows']]
        if a.reference:
            report['refinement']={r['name']:compare(json.loads((a.reference/(r['name']+'.json')).read_text()),json.loads((a.campaign/(r['name']+'.json')).read_text())) for r in json.loads(raw)['rows'] if (a.reference/(r['name']+'.json')).exists()}
        report['input_unchanged']=raw==(a.campaign/'summary.json').read_bytes()
    report.update(source_manifest=before,sources_unchanged=before==manifest())
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)); print(json.dumps({k:v for k,v in report.items() if k not in ('source_manifest','wave_screen')},indent=2))

if __name__=='__main__': main()
