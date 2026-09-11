"""Strict JSON normalization for numerical reports, not checkpoint migration."""
import json,math
import numpy as np


def normalize(value):
    if value is None or type(value) in (str,bool,int):return value
    if type(value) is float:
        if not math.isfinite(value):raise ValueError('Nonfinite report number')
        return value
    if isinstance(value,np.ndarray):return normalize(value.tolist())
    if isinstance(value,np.generic):
        item=value.item()
        if type(item) is type(value):raise TypeError('Unsupported extended precision report scalar')
        return normalize(item)
    if isinstance(value,(list,tuple)):return [normalize(item) for item in value]
    if isinstance(value,dict):
        if any(type(key) is not str for key in value):raise TypeError('Report object keys must be strings')
        return {key:normalize(item) for key,item in value.items()}
    raise TypeError(f'Unsupported report type: {type(value).__name__}')


def dumps(value):return json.dumps(normalize(value),indent=2,allow_nan=False)
