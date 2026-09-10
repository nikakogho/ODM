"""Frozen final-state and event comparison for matched lifecycle horizons."""
import argparse,json
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser();p.add_argument('coarse',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
rows=[json.loads(path.read_text()) for path in (a.coarse,a.fine)];states=[row['final_state']['hybrid']['drive'] for row in rows]
if abs(states[0]['time']-states[1]['time'])>1e-10:raise ValueError('Matching horizons required')
q=float(np.max(abs(np.array(states[0]['q'])-states[1]['q'])));v=float(np.max(abs(np.array(states[0]['v'])-states[1]['v'])))
events=[[event for event in row['events'] if event['kind']=='capture'] for row in rows]
event_error=abs(events[0][0]['time']-events[1][0]['time']) if all(len(events_)==1 for events_ in events) else None
energy=max(row['max_energy_error'] for row in rows)
passed=q<.001 and v<.05 and energy<.05 and event_error is not None and event_error<.0001
report=dict(passed=passed,max_coordinate_difference=q,max_rate_difference=v,capture_time_difference=event_error,max_energy_error=energy,limits=dict(coordinates=.001,rates=.05,capture_time_s=.0001,energy_j=.05),scope='Final generalized state and capture event only; not quiet hold, full duty, or mesh qualification',input_files=[str(a.coarse),str(a.fine)])
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2));print(report)
raise SystemExit(0 if passed else 1)
