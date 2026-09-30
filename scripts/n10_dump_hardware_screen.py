"""Catalogue resistor comparator, not a selected chopper or cooling design."""
import argparse
import hashlib
import json
from pathlib import Path
import math


def screen(*,bus_V=59.,resistance_ohm=2.,series=2,parallel=2,ambient_C=25.,average_power_W=859.4270038):
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in (bus_V,resistance_ohm,ambient_C,average_power_W)) or min(bus_V,resistance_ohm,average_power_W)<=0 or ambient_C>=155:
        raise ValueError('Positive finite electrical demand and usable ambient required')
    if any(type(x) is not int or x<1 for x in (series,parallel)):raise ValueError('Positive integer resistor network required')
    count=series*parallel;equivalent=resistance_ohm*series/parallel
    switched=bus_V**2/equivalent;per_unit=switched/count;mean_unit=average_power_W/count
    # Best-case common heatsink; excludes interface/spreading resistance.
    sink_bound=(155.-ambient_C-.112*mean_unit)/average_power_W
    return dict(series=series,parallel=parallel,count=count,equivalent_ohm=equivalent,
        switched_power_W=switched,switched_current_A=bus_V/equivalent,per_unit_switched_power_W=per_unit,
        below_600W_per_unit=per_unit<=600.,bare_resistor_mass_kg=.083*count,
        nominal_case_limit_C=85.,maximum_element_C=155.,average_power_W=average_power_W,
        best_case_shared_sink_thermal_resistance_K_W=sink_bound,
        steady_cooling_possible_in_ideal_interface_limit=sink_bound>0.,
        hardware_selected=False,scope='LPS600 resistor-only static/power bound. No pulse accumulation, tolerance, chopper, sensor, cooling mass/cost or human-use qualification.')


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    source=Path('work/n10-dump-source/lps600.pdf')
    rows=[screen(series=s,parallel=p) for s,p in ((1,1),(2,2))]
    report=dict(cases=rows,sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,Path(__file__))},
        source_url='https://www.vishay.com/docs/50053/lps600.pdf',
        average_power_basis='175.2144758 kg times 9.81 m/s2 times 0.5 m/s; whole-package lossless descent bound, not this 120 kg service trace.',
        current_thermal_example_compatible=False,
        incompatibility='Current generic dump shutdown 300 C exceeds this comparator element maximum 155 C. Generic one-node example is not a model of this part.')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print(report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output)
