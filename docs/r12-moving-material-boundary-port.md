# R12 moving material-cut interface

This is a tested interface identity, not a completed spool/body join.
`scripts/material_boundary_port.py` states explicitly what must pass between
stored and free material. The free domain is [a,b] in reference-material length,
the left material cut has speed a_dot, density rho, gradient g, material
velocity v, traction P and elastic energy per reference length W.

All rates below are **into the free domain at its left boundary**:

- mass: m_dot = -rho a_dot;
- momentum: -P + m_dot v;
- energy: -P dot v + m_dot (|v|^2/2 + W/rho);
- physical outlet velocity: V = v + a_dot g;
- angular momentum about the chosen world origin: x cross momentum_rate.

The traction power -P dot V is only part of the energy rate. The remainder is
transported energy, not heat and not an adjustable energy correction. For a
stationary outlet carrying stretched moving cable it is generally nonzero.
Omitting it would recreate a missing material-energy handoff even if endpoint
forces appeared correct. A storage/body assembly must receive the opposite
mass, momentum, angular momentum and energy rates, with explicit storage
kinematics and constitutive assumptions.

Five tests check 100 seeded payout/retrieval/slack/taut equal-state comparisons
against the existing ALE face flux, Galilean mass/momentum/energy covariance,
origin-shift angular momentum, stationary stretched-outlet work and invalid
inputs. No incoming tangent, guide contact, rotor torque or constitutive
boundary condition has been guessed by these identities. Those remain the
next integration work, together with geometric reconstruction and contact.
