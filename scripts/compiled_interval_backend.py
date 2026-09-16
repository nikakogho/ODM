"""Isolated dependency injection of the verified mechanical kernel.

No module globals are mutated. Original function bodies, mode/event handling,
quadrature and parameters stay unchanged. Existing checkpoint policies do not
describe this backend; it is not silently substituted into saved lifecycles.
"""
from types import FunctionType,SimpleNamespace
from scripts import compiled_reel_kernel as kernel,flux_interval_candidate as reference,flux_event_candidate as events


def injected(function,**overrides):
    clone=FunctionType(function.__code__,{**function.__globals__,**overrides},function.__name__,function.__defaults__,function.__closure__)
    clone.__kwdefaults__=None if function.__kwdefaults__ is None else dict(function.__kwdefaults__)
    return clone


reel=SimpleNamespace(**{**vars(reference.h.drive.rigid.reel),'evaluate':kernel.evaluate})
rigid=SimpleNamespace(**{**vars(reference.h.drive.rigid),'reel':reel})
evaluate=injected(reference.h.drive.evaluate,rigid=rigid)
drive=SimpleNamespace(**{**vars(reference.h.drive),'evaluate':evaluate})
h=SimpleNamespace(**{**vars(reference.h),'drive':drive})
advance=injected(reference.advance,h=h)
implicit=SimpleNamespace(**{**vars(reference),'advance':advance,'h':h})
hybrid_advance=injected(events.advance,implicit=implicit)
