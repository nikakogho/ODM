# Contact potential in the reduced ALE carrier model

This is an experimentally implemented discrete potential coupling, not a repair that relabels
the existing ALE energy residual as heat.

The additional power identity now passes independent directional derivatives
for positive/negative/zero payout and for zero/nonzero normal damping. This
does not remove the independently measured baseline transport discrepancy.

At fixed active closest features/reference-neighborhood topology, the contact
potential U is linear in reference cell length h=L/N. Its explicit partial
derivative with respect to L at fixed spatial nodes is U/L. Nodal forces are
F_i=-partial U/partial p_i. The existing ALE geometry obeys

    material_velocity_i - node_position_rate_i = u beta_i g_upwind_i
    beta_i = 1-i/N

including the constrained outlet i=0 and the material endpoint beta_N=0.
Consequently the extra generalized reel force must be

    Q_contact = -sum_i F_i dot (beta_i g_upwind_i) - U/L

so nodal mechanical power + Q_contact*u + Udot cancels, apart from actual
normal damping. This is obtained from the represented potential's chain rule,
not from subtracting the measured energy residual of a simulation.

For damping, use the force law's material relative velocities and its recorded
passive heat, but distinguish the elastic forces in the transport correction:
the elastic potential derivative uses elastic F only. A physically meaningful
distributed material contact law may require the damping configuration forces
to be derived consistently as well; test the full power identity, not just
the zero-damping limit.

The outlet force changes the coupled carrier/reel matrix right-hand side.
Interior/contact endpoint forces change their own actual masses. The same
response must preserve total linear momentum. No mass/inertia is duplicated.

Required tests: independent finite-difference power identity in payout,
retrieval and zero speed; arbitrary spatial rotations; physical damping power;
no-contact exact parity; reference/compiled agreement; complete trajectories.
Subtract the baseline ALE residual when testing the *additional* potential
coupling, and separately retain the whole-world residual as a failing gate.

The current local-neighborhood cutoff changes with h. Its topology may only
change where affected contact energy is zero, or it needs a separate smooth/
event-consistent formulation. Never ignore a nonzero potential jump there.
The experiment currently rejects active contact when h <= two diameters,
keeping accepted active-contact cases on the constant exclusion topology.
This restriction is a model domain, not a final mesh-resolution strategy.
