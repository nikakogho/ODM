The first adaptive attempt exhausted its depth budget before producing a row.
Its local energy tolerance was proportional only to the interval, with no
allowance for floating-point cancellation of stored energies. At sufficiently
small substeps that target falls below floating-point resolution. The next
version reports a separately accumulated roundoff allowance; it does not alter
state or energy to enforce a pass.
