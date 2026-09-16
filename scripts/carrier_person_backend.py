"""Explicit candidate adapter using two previously verified compiled kernels."""
from types import SimpleNamespace
from scripts import carrier_person_join as join,run_inventory_kernel as inventory,articulated_compiled as person


def evaluator():
    drive,_=inventory.adapters()
    body=SimpleNamespace(**{**vars(join.legacy.b),'evaluate':person.evaluate})
    legacy=SimpleNamespace(**{**vars(join.legacy),'b':body})
    return join.injected(join.evaluate,current=drive,legacy=legacy)
