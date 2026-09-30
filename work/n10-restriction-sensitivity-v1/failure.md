# Unsealed sensitivity attempt

All 27 case status lines reported the prospective component timing/mass/energy
checks as passing. The final JSON serialization then failed on a NumPy boolean
in the mass check. No summary or per-case state artifacts were written by this
version, so this is **not** a sealed sensitivity receipt. Do not reconstruct
or invent missing states from printed pass flags.

Observed stdout range: release-clearance times 0.05630495473036727 to
0.05636452318440726 s; return/holding threshold times 0.10470917401693008 to
0.10496599343579338 s. These printed diagnostics are not substituted for a
successful saved/refined campaign.

Correction: convert scalar diagnostics to native floats before creating
checks, save each case immediately, and represent absent refinement times as
null rather than non-JSON infinity. Rerun with fresh output after the
closing-area arithmetic correction; preserve this failed attempt.
