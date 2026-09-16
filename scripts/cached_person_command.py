"""Explicit candidate command adapter; original module globals remain untouched."""
from types import SimpleNamespace
from scripts import cached_tracking_reference as cache,person_tracking_policy as person
from scripts.compiled_interval_backend import injected

original=person.drive_control.tracking
stop=injected(original.stopping_reference,reference=cache.reference)
tracking=SimpleNamespace(**{**vars(original),'reference':cache.reference,'stopping_reference':stop,
    'command':injected(original.command,reference=cache.reference,stopping_reference=stop)})
drive=SimpleNamespace(**{**vars(person.drive_control),'command':injected(person.drive_control.command,tracking=tracking)})
command=injected(person.command,drive_control=drive)
