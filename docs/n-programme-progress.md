# N-programme execution ledger

Approved 29 September 2026. Stable scope and gates are in
[the roadmap](big-picture-roadmap-2026-09-24.md). No external action is authorized.

## N01 — mission and acceptance contract

The machine-readable contract is `simulation/configs/n-programme-v1.json`.
It declares 14 scenario families, the fixed motor/120 kg constraints, provisional
design ranges, 60/90/120 kg probes, prospective output-error budgets, engineering
limits, runtime review budgets, seven explicitly scoped reusable capabilities
and commands, and unsupported external claims. The R/N mapping is extracted
from the approved plan and checked for all R01–R40 obligations.

The new `N-output-v1` protocol does not replace older stricter cable-node or
scenario limits. Force error has a 2 N absolute plus 0.5% relative budget;
position 2 mm, velocity 5 mm/s, attitude 0.005 rad, current 0.2 A, temperature
0.5 K, event time 0.1 ms. Energy uses 1e-6 J absolute plus 1e-5 of a declared
physical energy/work scale (not numerical defect compensation). These are
prospective computational engineering criteria, not physical safety margins.
The long-duty case means 16 m initially deployed and 8 m retrieval, not an
undeclared 16 m vertical ascent. Free-suspended and wall-supported cases differ.

N01 evidence is recorded under `work/n01-contract-v1` and `work/n01-tests-v1`.
No physical trajectory is newly qualified by a contract audit.

N02–N18 remain open; N19–N22 retain their external-evidence dependencies.
