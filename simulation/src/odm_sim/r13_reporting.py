"""Strict JSON export of numerical evidence, including NumPy scalar gates."""
import json
import numpy as np


def plain(value):
    if isinstance(value,np.ndarray): return plain(value.tolist())
    if isinstance(value,np.generic):
        converted=value.item()
        if isinstance(converted,np.generic): raise TypeError('unsupported extended NumPy scalar in report')
        return plain(converted)
    if isinstance(value,dict):
        if any(type(key) is not str for key in value): raise TypeError('report keys must be strings')
        return {key:plain(item) for key,item in value.items()}
    if isinstance(value,(list,tuple)): return [plain(item) for item in value]
    if value is None or type(value) in (str,int,float,bool): return value
    raise TypeError(f'unsupported report value: {type(value).__name__}')


def dumps(value): return json.dumps(plain(value),indent=2,allow_nan=False)+'\n'
